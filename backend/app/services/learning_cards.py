from __future__ import annotations

import asyncio
import logging

from fastapi import HTTPException, status

from ..cards import CardGenerationError
from ..database import DatabaseNotConfigured
from ..dependencies import card_service, settings
from ..image_repository import image_repository
from ..models import CardRequest, LearningCard, OCRBox


logger = logging.getLogger(__name__)


async def create_card(request: CardRequest) -> LearningCard:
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

    cached = await get_cached_card(request)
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
    card = await build_new_card(request, box)
    saved = await save_card(request, box, card)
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


async def get_cached_card(request: CardRequest) -> LearningCard | None:
    try:
        return await asyncio.to_thread(
            image_repository.get_learning_card,
            box_id=request.box_id,
            target_language=request.target_language,
            model=settings.openai_model,
            prompt_version=card_service.prompt_version,
        )
    except Exception as exc:
        logger.exception("card.request.cache_lookup_failed image_id=%s box_id=%s", request.image_id, request.box_id)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


async def build_new_card(request: CardRequest, box: OCRBox) -> LearningCard:
    try:
        return await asyncio.to_thread(card_service.build_card, box, request.target_language)
    except CardGenerationError as exc:
        logger.exception("card.request.failed image_id=%s box_id=%s source_text=%s", request.image_id, box.id, box.text)
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


async def save_card(request: CardRequest, box: OCRBox, card: LearningCard) -> LearningCard:
    try:
        return await asyncio.to_thread(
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
