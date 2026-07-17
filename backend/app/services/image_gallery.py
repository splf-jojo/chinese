from __future__ import annotations

import asyncio
import logging

from fastapi import HTTPException, status

from ..database import DatabaseNotConfigured
from ..image_repository import image_repository
from ..models import ImageListResponse, SavedImageResponse
from ..repositories.common import StoredImageContent


logger = logging.getLogger(__name__)


async def list_saved_images(limit: int, offset: int) -> ImageListResponse:
    try:
        images, has_more = await asyncio.to_thread(image_repository.list_images, limit, offset)
    except DatabaseNotConfigured as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("image.list.failed limit=%s offset=%s", limit, offset)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    logger.info("image.list.finish limit=%s offset=%s count=%s has_more=%s", limit, offset, len(images), has_more)
    return ImageListResponse(images=images, limit=limit, offset=offset, has_more=has_more)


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


async def get_image_content(image_id: str) -> StoredImageContent:
    try:
        content = await asyncio.to_thread(image_repository.get_content, image_id)
    except DatabaseNotConfigured as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("image.content.failed image_id=%s", image_id)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    if content is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved image was not found.")
    return content
