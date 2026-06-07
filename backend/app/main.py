from __future__ import annotations

import asyncio
import logging
import time
from uuid import uuid4

from fastapi import FastAPI, File, HTTPException, Request, Response, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware

from .cards import CardGenerationError, CardService
from .clip_service import ClipImageEmbedder, ImageEmbeddingError
from .config import get_settings
from .database import DatabaseNotConfigured
from .image_repository import image_repository
from .logging_config import configure_logging
from .models import CardRequest, ImageMatch, ImageSearchResponse, LearningCard, OCRBox, SavedImageResponse
from .ocr import OCREngine, OCREngineError, read_image_upload
from .pending_uploads import pending_uploads


settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger(__name__)
logger.info(
    "settings.loaded dotenv_path=%s openai_key=%s openai_model=%s use_paddleocr=%s database_configured=%s clip_model=%s clip_pretrained=%s clip_device=%s",
    settings.dotenv_path,
    settings.openai_key_fingerprint,
    settings.openai_model,
    settings.use_paddleocr,
    bool(settings.database_url),
    settings.clip_model_name,
    settings.clip_pretrained,
    settings.clip_device,
)

app = FastAPI(title="Chinese Photo Tutor API", version="0.1.0")
ocr_engine = OCREngine(use_paddleocr=settings.use_paddleocr)
card_service = CardService(settings)
clip_embedder = ClipImageEmbedder(settings)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    request_id = uuid4().hex[:8]
    started_at = time.perf_counter()
    client = request.client.host if request.client else "-"
    logger.info(
        "request.start id=%s method=%s path=%s client=%s",
        request_id,
        request.method,
        request.url.path,
        client,
    )
    try:
        response = await call_next(request)
    except Exception:
        duration_ms = (time.perf_counter() - started_at) * 1000
        logger.exception(
            "request.error id=%s method=%s path=%s duration_ms=%.1f",
            request_id,
            request.method,
            request.url.path,
            duration_ms,
        )
        raise

    duration_ms = (time.perf_counter() - started_at) * 1000
    logger.info(
        "request.finish id=%s method=%s path=%s status=%s duration_ms=%.1f",
        request_id,
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
    )
    return response


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/images/search", response_model=ImageSearchResponse)
async def search_similar_images(image: UploadFile = File(...)) -> ImageSearchResponse:
    logger.info(
        "image.search.start filename=%s content_type=%s",
        image.filename,
        image.content_type,
    )
    data, width, height = await read_image_upload(
        image,
        max_bytes=settings.max_image_bytes,
        max_pixels=settings.max_image_pixels,
    )
    logger.info(
        "image.search.upload_validated filename=%s bytes=%s image_width=%s image_height=%s",
        image.filename,
        len(data),
        width,
        height,
    )

    try:
        await asyncio.to_thread(image_repository.ensure_ready)
        logger.info("image.search.database_ready filename=%s", image.filename)
        embedding = await asyncio.to_thread(clip_embedder.embed_image, data)
        logger.info("image.search.embedding_finish filename=%s dimensions=%s", image.filename, len(embedding))
        matches = await asyncio.to_thread(image_repository.search_similar, embedding, 5)
        log_image_matches(image.filename, matches)
    except ImageEmbeddingError as exc:
        logger.exception("image.search.embedding_failed filename=%s", image.filename)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except DatabaseNotConfigured as exc:
        logger.exception("image.search.database_not_configured")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("image.search.failed filename=%s", image.filename)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    upload = pending_uploads.create(
        filename=image.filename,
        content_type=image.content_type or "application/octet-stream",
        image_bytes=data,
        image_width=width,
        image_height=height,
        embedding=embedding,
    )
    logger.info(
        "image.search.finish upload_id=%s image_width=%s image_height=%s matches=%s",
        upload.upload_id,
        width,
        height,
        len(matches),
    )
    return ImageSearchResponse(
        upload_id=upload.upload_id,
        image_width=width,
        image_height=height,
        matches=matches,
    )


@app.get("/api/images/{image_id}", response_model=SavedImageResponse)
async def get_saved_image(image_id: str) -> SavedImageResponse:
    try:
        image = await asyncio.to_thread(image_repository.get_image, image_id)
    except DatabaseNotConfigured as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("image.get.failed image_id=%s", image_id)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    if image is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved image was not found.")
    logger.info("image.get.finish image_id=%s boxes=%s", image.image_id, len(image.boxes))
    return image


@app.get("/api/images/{image_id}/content")
async def get_saved_image_content(image_id: str) -> Response:
    try:
        content = await asyncio.to_thread(image_repository.get_content, image_id)
    except DatabaseNotConfigured as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("image.content.failed image_id=%s", image_id)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    if content is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved image was not found.")
    return Response(content=content.image_bytes, media_type=content.content_type)


@app.post("/api/uploads/{upload_id}/save", response_model=SavedImageResponse)
async def save_pending_upload(upload_id: str) -> SavedImageResponse:
    upload = pending_uploads.get(upload_id)
    if upload is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pending upload was not found.")

    logger.info("upload.save.start upload_id=%s filename=%s", upload.upload_id, upload.filename)
    try:
        boxes = await asyncio.to_thread(
            ocr_engine.recognize,
            upload.image_bytes,
            upload.image_width,
            upload.image_height,
        )
        logger.info(
            "upload.save.ocr_finish upload_id=%s boxes=%s texts=%s",
            upload_id,
            len(boxes),
            [box.text for box in boxes],
        )
        saved = await asyncio.to_thread(
            image_repository.save_image,
            upload.filename,
            upload.content_type,
            upload.image_bytes,
            upload.image_width,
            upload.image_height,
            upload.embedding,
            boxes,
        )
        logger.info("upload.save.database_finish upload_id=%s image_id=%s", upload_id, saved.image_id)
    except OCREngineError as exc:
        logger.exception("upload.save.ocr_failed upload_id=%s", upload_id)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except DatabaseNotConfigured as exc:
        logger.exception("upload.save.database_not_configured upload_id=%s", upload_id)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("upload.save.failed upload_id=%s", upload_id)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    pending_uploads.remove(upload_id)
    logger.info("upload.save.finish upload_id=%s image_id=%s boxes=%s", upload_id, saved.image_id, len(saved.boxes))
    return saved


@app.post("/api/cards", response_model=LearningCard)
async def create_learning_card(request: CardRequest) -> LearningCard:
    logger.info(
        "card.request.start image_id=%s box_id=%s target_language=%s",
        request.image_id,
        request.box_id,
        request.target_language,
    )
    box = await load_card_box(request.image_id, request.box_id)
    if box is None:
        logger.warning("card.request.box_not_found image_id=%s box_id=%s", request.image_id, request.box_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="OCR box was not found.")

    try:
        cached = await asyncio.to_thread(
            image_repository.get_learning_card,
            box_id=request.box_id,
            target_language=request.target_language,
            model=settings.openai_model,
            prompt_version=card_service.prompt_version,
        )
    except Exception as exc:
        logger.exception("card.request.cache_lookup_failed image_id=%s box_id=%s", request.image_id, box.id)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    if cached is not None:
        logger.info(
            "card.request.cache_hit image_id=%s box_id=%s target_language=%s model=%s prompt_version=%s",
            request.image_id,
            box.id,
            request.target_language,
            settings.openai_model,
            card_service.prompt_version,
        )
        return cached

    logger.info(
        "card.request.cache_miss image_id=%s box_id=%s target_language=%s model=%s prompt_version=%s",
        request.image_id,
        box.id,
        request.target_language,
        settings.openai_model,
        card_service.prompt_version,
    )
    try:
        card = await asyncio.to_thread(card_service.build_card, box, request.target_language)
    except CardGenerationError as exc:
        logger.exception("card.request.failed image_id=%s box_id=%s source_text=%s", request.image_id, box.id, box.text)
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    try:
        saved = await asyncio.to_thread(
            image_repository.save_learning_card,
            box_id=request.box_id,
            target_language=request.target_language,
            model=settings.openai_model,
            prompt_version=card_service.prompt_version,
            source_text=box.text,
            card=card,
        )
    except Exception as exc:
        logger.exception("card.request.cache_save_failed image_id=%s box_id=%s", request.image_id, box.id)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    logger.info(
        "card.request.finish image_id=%s box_id=%s source_text=%s title=%s stored=true",
        request.image_id,
        box.id,
        box.text,
        saved.title,
    )
    return saved


async def load_card_box(image_id: str, box_id: str) -> OCRBox | None:
    try:
        return await asyncio.to_thread(image_repository.get_box, image_id, box_id)
    except DatabaseNotConfigured as exc:
        logger.exception("card.box.database_not_configured image_id=%s box_id=%s", image_id, box_id)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("card.box.database_failed image_id=%s box_id=%s", image_id, box_id)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


def log_image_matches(filename: str | None, matches: list[ImageMatch]) -> None:
    if not matches:
        logger.info("image.search.matches_empty filename=%s", filename)
        return

    logger.info(
        "image.search.matches_found filename=%s count=%s ids=%s",
        filename,
        len(matches),
        [match.image_id for match in matches],
    )
    for rank, match in enumerate(matches, start=1):
        logger.info(
            "image.search.match rank=%s image_id=%s similarity=%.4f filename=%s image_width=%s image_height=%s",
            rank,
            match.image_id,
            match.similarity,
            match.filename,
            match.image_width,
            match.image_height,
        )
