from __future__ import annotations

from dataclasses import dataclass
import json
from uuid import UUID, uuid4

from sqlalchemy import bindparam, text

from .database import ensure_schema, get_engine
from .models import BoundingBox, ImageMatch, LearningCard, OCRBox, SavedImageResponse, dump_model, validate_model


@dataclass(frozen=True)
class StoredImageContent:
    image_bytes: bytes
    content_type: str
    filename: str | None


class ImageRepository:
    def ensure_ready(self) -> None:
        ensure_schema()

    def search_similar(self, embedding: list[float], limit: int = 5) -> list[ImageMatch]:
        self.ensure_ready()
        query = (
            text(
                """
                SELECT
                    id::text AS image_id,
                    filename,
                    image_width,
                    image_height,
                    1 - (embedding <=> CAST(:embedding AS vector)) AS similarity
                FROM images
                ORDER BY embedding <=> CAST(:embedding AS vector)
                LIMIT :limit
                """
            )
            .bindparams(bindparam("embedding", vector_literal(embedding)), bindparam("limit", limit))
        )
        with get_engine().connect() as connection:
            rows = connection.execute(query).mappings().all()
        return [
            ImageMatch(
                image_id=row["image_id"],
                image_url=image_content_url(row["image_id"]),
                filename=row["filename"],
                image_width=row["image_width"],
                image_height=row["image_height"],
                similarity=float(row["similarity"]),
            )
            for row in rows
        ]

    def save_image(
        self,
        filename: str | None,
        content_type: str,
        image_bytes: bytes,
        image_width: int,
        image_height: int,
        embedding: list[float],
        boxes: list[OCRBox],
    ) -> SavedImageResponse:
        self.ensure_ready()
        image_id = uuid4()
        with get_engine().begin() as connection:
            connection.execute(
                text(
                    """
                    INSERT INTO images (
                        id, filename, content_type, image_bytes, image_width, image_height, embedding
                    )
                    VALUES (
                        :id, :filename, :content_type, :image_bytes,
                        :image_width, :image_height, CAST(:embedding AS vector)
                    )
                    """
                ),
                {
                    "id": image_id,
                    "filename": filename,
                    "content_type": content_type,
                    "image_bytes": image_bytes,
                    "image_width": image_width,
                    "image_height": image_height,
                    "embedding": vector_literal(embedding),
                },
            )
            for index, box in enumerate(boxes):
                connection.execute(
                    text(
                        """
                        INSERT INTO ocr_boxes (
                            id, image_id, box_order, text, confidence, bbox, polygon
                        )
                        VALUES (
                            :id, :image_id, :box_order, :text, :confidence,
                            CAST(:bbox AS jsonb), CAST(:polygon AS jsonb)
                        )
                        """
                    ),
                    {
                        "id": uuid4(),
                        "image_id": image_id,
                        "box_order": index,
                        "text": box.text,
                        "confidence": box.confidence,
                        "bbox": json.dumps(dump_model(box.bbox)),
                        "polygon": json.dumps(box.polygon),
                    },
                )

        saved = self.get_image(str(image_id))
        if saved is None:
            raise RuntimeError("Saved image was not found after insert.")
        return saved

    def get_image(self, image_id: str) -> SavedImageResponse | None:
        self.ensure_ready()
        parsed_id = parse_uuid(image_id)
        if parsed_id is None:
            return None

        with get_engine().connect() as connection:
            image = connection.execute(
                text(
                    """
                    SELECT id::text AS image_id, filename, content_type, image_width, image_height
                    FROM images
                    WHERE id = :image_id
                    """
                ),
                {"image_id": parsed_id},
            ).mappings().first()
            if image is None:
                return None

            rows = connection.execute(
                text(
                    """
                    SELECT id::text AS box_id, text, confidence, bbox, polygon
                    FROM ocr_boxes
                    WHERE image_id = :image_id
                    ORDER BY box_order ASC
                    """
                ),
                {"image_id": parsed_id},
            ).mappings().all()

        return SavedImageResponse(
            image_id=image["image_id"],
            image_width=image["image_width"],
            image_height=image["image_height"],
            image_url=image_content_url(image["image_id"]),
            filename=image["filename"],
            content_type=image["content_type"],
            boxes=[row_to_box(row) for row in rows],
        )

    def get_content(self, image_id: str) -> StoredImageContent | None:
        self.ensure_ready()
        parsed_id = parse_uuid(image_id)
        if parsed_id is None:
            return None

        with get_engine().connect() as connection:
            row = connection.execute(
                text(
                    """
                    SELECT image_bytes, content_type, filename
                    FROM images
                    WHERE id = :image_id
                    """
                ),
                {"image_id": parsed_id},
            ).mappings().first()
        if row is None:
            return None
        return StoredImageContent(
            image_bytes=bytes(row["image_bytes"]),
            content_type=row["content_type"],
            filename=row["filename"],
        )

    def get_box(self, image_id: str, box_id: str) -> OCRBox | None:
        self.ensure_ready()
        parsed_image_id = parse_uuid(image_id)
        parsed_box_id = parse_uuid(box_id)
        if parsed_image_id is None or parsed_box_id is None:
            return None

        with get_engine().connect() as connection:
            row = connection.execute(
                text(
                    """
                    SELECT id::text AS box_id, text, confidence, bbox, polygon
                    FROM ocr_boxes
                    WHERE image_id = :image_id AND id = :box_id
                    """
                ),
                {"image_id": parsed_image_id, "box_id": parsed_box_id},
            ).mappings().first()
        if row is None:
            return None
        return row_to_box(row)

    def get_learning_card(
        self,
        box_id: str,
        target_language: str,
        model: str,
        prompt_version: str,
    ) -> LearningCard | None:
        self.ensure_ready()
        parsed_box_id = parse_uuid(box_id)
        if parsed_box_id is None:
            return None

        with get_engine().connect() as connection:
            row = connection.execute(
                text(
                    """
                    SELECT card
                    FROM learning_cards
                    WHERE ocr_box_id = :ocr_box_id
                        AND target_language = :target_language
                        AND model = :model
                        AND prompt_version = :prompt_version
                    """
                ),
                {
                    "ocr_box_id": parsed_box_id,
                    "target_language": target_language,
                    "model": model,
                    "prompt_version": prompt_version,
                },
            ).mappings().first()

        if row is None:
            return None
        return row_to_learning_card(row["card"])

    def save_learning_card(
        self,
        box_id: str,
        target_language: str,
        model: str,
        prompt_version: str,
        source_text: str,
        card: LearningCard,
    ) -> LearningCard:
        self.ensure_ready()
        parsed_box_id = parse_uuid(box_id)
        if parsed_box_id is None:
            raise ValueError(f"Invalid OCR box id: {box_id}")

        card_payload = json.dumps(dump_model(card))
        with get_engine().begin() as connection:
            row = connection.execute(
                text(
                    """
                    INSERT INTO learning_cards (
                        id, ocr_box_id, target_language, model, prompt_version, source_text, card
                    )
                    VALUES (
                        :id, :ocr_box_id, :target_language, :model,
                        :prompt_version, :source_text, CAST(:card AS jsonb)
                    )
                    ON CONFLICT (ocr_box_id, target_language, model, prompt_version)
                    DO UPDATE SET
                        source_text = EXCLUDED.source_text,
                        card = EXCLUDED.card,
                        updated_at = now()
                    RETURNING card
                    """
                ),
                {
                    "id": uuid4(),
                    "ocr_box_id": parsed_box_id,
                    "target_language": target_language,
                    "model": model,
                    "prompt_version": prompt_version,
                    "source_text": source_text,
                    "card": card_payload,
                },
            ).mappings().one()

        return row_to_learning_card(row["card"])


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


image_repository = ImageRepository()
