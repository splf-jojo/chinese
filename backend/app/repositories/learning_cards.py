from __future__ import annotations

import json
from uuid import uuid4

from sqlalchemy import text

from ..database import get_engine
from ..models import LearningCard, dump_model
from .common import parse_uuid, row_to_learning_card


class LearningCardMixin:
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
                    "card": json.dumps(dump_model(card)),
                },
            ).mappings().one()

        return row_to_learning_card(row["card"])
