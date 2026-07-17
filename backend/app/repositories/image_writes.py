from __future__ import annotations

import json
from uuid import uuid4

from sqlalchemy import text

from ..database import get_engine
from ..models import OCRBox, SavedImageResponse, dump_model
from .common import vector_literal


class ImageWriteMixin:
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
