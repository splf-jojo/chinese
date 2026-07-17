from __future__ import annotations

from sqlalchemy import text

from ..database import get_engine
from ..models import GalleryImage, OCRBox, SavedImageResponse
from .common import StoredImageContent, image_content_url, parse_uuid, row_to_box


class ImageReadMixin:
    def list_images(self, limit: int, offset: int) -> tuple[list[GalleryImage], bool]:
        self.ensure_ready()
        query = text(
            """
            SELECT id::text AS image_id, filename, image_width, image_height, created_at
            FROM images
            ORDER BY created_at DESC, id DESC
            LIMIT :limit
            OFFSET :offset
            """
        )
        with get_engine().connect() as connection:
            rows = connection.execute(query, {"limit": limit + 1, "offset": offset}).mappings().all()

        has_more = len(rows) > limit
        return [
            GalleryImage(
                image_id=row["image_id"],
                image_url=image_content_url(row["image_id"]),
                filename=row["filename"],
                image_width=row["image_width"],
                image_height=row["image_height"],
                created_at=row["created_at"],
            )
            for row in rows[:limit]
        ], has_more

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
            boxes = connection.execute(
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
            boxes=[row_to_box(row) for row in boxes],
        )

    def get_content(self, image_id: str) -> StoredImageContent | None:
        self.ensure_ready()
        parsed_id = parse_uuid(image_id)
        if parsed_id is None:
            return None

        with get_engine().connect() as connection:
            row = connection.execute(
                text("SELECT image_bytes, content_type, filename FROM images WHERE id = :image_id"),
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
