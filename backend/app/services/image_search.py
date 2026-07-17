from __future__ import annotations

import asyncio
import logging

from fastapi import HTTPException, UploadFile, status

from ..clip_service import ImageEmbeddingError
from ..database import DatabaseNotConfigured
from ..dependencies import clip_embedder, settings
from ..image_repository import image_repository
from ..models import ImageMatch, ImageSearchResponse
from ..ocr import read_image_upload
from ..pending_uploads import pending_uploads


logger = logging.getLogger(__name__)


async def search_uploaded_image(image: UploadFile) -> ImageSearchResponse:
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
