from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class BoundingBox(BaseModel):
    x: float = Field(..., ge=0.0, le=1.0)
    y: float = Field(..., ge=0.0, le=1.0)
    width: float = Field(..., ge=0.0, le=1.0)
    height: float = Field(..., ge=0.0, le=1.0)


class OCRBox(BaseModel):
    id: str
    text: str = Field(..., min_length=1)
    confidence: float = Field(..., ge=0.0, le=1.0)
    bbox: BoundingBox
    polygon: list[list[float]]


class OCRResponse(BaseModel):
    image_id: str
    image_width: int = Field(..., gt=0)
    image_height: int = Field(..., gt=0)
    boxes: list[OCRBox]


class SavedImageResponse(OCRResponse):
    image_url: str
    filename: str | None = None
    content_type: str | None = None


class ImageMatch(BaseModel):
    image_id: str
    image_url: str
    filename: str | None = None
    image_width: int = Field(..., gt=0)
    image_height: int = Field(..., gt=0)
    similarity: float


class ImageSearchResponse(BaseModel):
    upload_id: str
    image_width: int = Field(..., gt=0)
    image_height: int = Field(..., gt=0)
    matches: list[ImageMatch]


class GalleryImage(BaseModel):
    image_id: str
    image_url: str
    filename: str | None = None
    image_width: int = Field(..., gt=0)
    image_height: int = Field(..., gt=0)
    created_at: datetime


class ImageListResponse(BaseModel):
    images: list[GalleryImage]
    limit: int = Field(..., gt=0)
    offset: int = Field(..., ge=0)
    has_more: bool


class CardRequest(BaseModel):
    image_id: str = Field(..., min_length=1)
    box_id: str = Field(..., min_length=1)
    target_language: str = Field("ru", min_length=2, max_length=8)


class CharacterItem(BaseModel):
    hanzi: str = Field(..., min_length=1)
    pinyin: str = Field(..., min_length=1)
    meaning: str = Field(..., min_length=1)


class ExampleSentence(BaseModel):
    hanzi: str = Field(..., min_length=1)
    pinyin: str = Field(..., min_length=1)
    translation: str = Field(..., min_length=1)


class GeneratedCardPayload(BaseModel):
    title: str = Field(..., min_length=1)
    translation: str = Field(..., min_length=1)
    pinyin: str = Field(..., min_length=1)
    characters: list[CharacterItem] = Field(..., min_length=1)
    explanation: str = Field(..., min_length=1)
    examples: list[ExampleSentence] = Field(..., min_length=1)


class LearningCard(GeneratedCardPayload):
    box_id: str
    source_text: str = Field(..., min_length=1)


def validate_model(model: type[BaseModel], value: dict[str, Any]) -> BaseModel:
    if hasattr(model, "model_validate"):
        return model.model_validate(value)
    return model.parse_obj(value)


def dump_model(value: BaseModel) -> dict[str, Any]:
    if hasattr(value, "model_dump"):
        return value.model_dump()
    return value.dict()
