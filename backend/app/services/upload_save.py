from __future__ import annotations

import asyncio
import logging

from fastapi import HTTPException, status

from ..database import DatabaseNotConfigured
from ..dependencies import ocr_engine
from ..image_repository import image_repository
from ..models import SavedImageResponse
from ..ocr import OCREngineError
from ..pending_uploads import pending_uploads


logger = logging.getLogger(__name__)


async def save_upload(upload_id: str) -> SavedImageResponse:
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
