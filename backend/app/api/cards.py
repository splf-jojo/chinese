from __future__ import annotations

from fastapi import APIRouter

from ..models import CardRequest, LearningCard
from ..services.learning_cards import create_card


router = APIRouter(prefix="/api/cards", tags=["cards"])


@router.post("", response_model=LearningCard)
async def create_learning_card(request: CardRequest) -> LearningCard:
    return await create_card(request)
