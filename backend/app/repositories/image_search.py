from __future__ import annotations

from sqlalchemy import bindparam, text

from ..database import get_engine
from ..models import ImageMatch
from .common import image_content_url, vector_literal


class ImageSearchMixin:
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
