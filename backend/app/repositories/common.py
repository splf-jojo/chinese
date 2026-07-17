from __future__ import annotations

from dataclasses import dataclass
import json
from uuid import UUID

from ..models import BoundingBox, LearningCard, OCRBox, validate_model


@dataclass(frozen=True)
class StoredImageContent:
    image_bytes: bytes
    content_type: str
    filename: str | None


def image_content_url(image_id: str) -> str:
    return f"/api/images/{image_id}/content"


def vector_literal(values: list[float]) -> str:
    return "[" + ",".join(f"{value:.8g}" for value in values) + "]"


def parse_uuid(value: str) -> UUID | None:
    try:
        return UUID(value)
    except ValueError:
        return None


def row_to_box(row) -> OCRBox:
    return OCRBox(
        id=row["box_id"],
        text=row["text"],
        confidence=float(row["confidence"]),
        bbox=BoundingBox(**row["bbox"]),
        polygon=row["polygon"],
    )


def row_to_learning_card(value) -> LearningCard:
    if isinstance(value, str):
        value = json.loads(value)
    return validate_model(LearningCard, value)  # type: ignore[return-value]
