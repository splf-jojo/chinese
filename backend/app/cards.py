from __future__ import annotations

import json
import logging

from .config import Settings
from .models import GeneratedCardPayload, LearningCard, OCRBox, validate_model


logger = logging.getLogger(__name__)
CARD_PROMPT_VERSION = "v1"


class CardGenerationError(RuntimeError):
    pass


class CardService:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    @property
    def prompt_version(self) -> str:
        return CARD_PROMPT_VERSION

    def build_card(self, box: OCRBox, target_language: str) -> LearningCard:
        if not self._settings.openai_api_key:
            raise CardGenerationError("OPENAI_API_KEY is required for learning cards.")

        try:
            logger.info(
                "card.openai.start box_id=%s source_text=%s target_language=%s model=%s",
                box.id,
                box.text,
                target_language,
                self._settings.openai_model,
            )
            return self._build_openai_card(box, target_language)
        except Exception as exc:
            logger.exception("card.openai.failed box_id=%s source_text=%s", box.id, box.text)
            raise CardGenerationError(str(exc)) from exc

    def _build_openai_card(self, box: OCRBox, target_language: str) -> LearningCard:
        from openai import OpenAI

        client = OpenAI(api_key=self._settings.openai_api_key)
        response = client.chat.completions.create(
            model=self._settings.openai_model,
            temperature=0.2,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a Chinese language tutor. Return only valid JSON. "
                        "Explain Chinese text for a Russian-speaking learner. "
                        "The JSON object must include title, pinyin, translation, "
                        "characters, explanation, and examples. "
                        "Each character item must include hanzi, pinyin, and meaning. "
                        "Each example must include hanzi, pinyin, and translation."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f'Analyze this Chinese text from a street photo: "{box.text}". '
                        f"Target language: {target_language}. "
                        "Return title, pinyin, translation, character breakdown, "
                        "short explanation, and one example sentence."
                    ),
                },
            ],
        )
        content = response.choices[0].message.content
        if not content:
            raise CardGenerationError("OpenAI returned an empty response.")

        payload = json.loads(content)
        generated = validate_model(GeneratedCardPayload, payload)
        logger.info("card.openai.finish box_id=%s title=%s", box.id, generated.title)
        return LearningCard(
            box_id=box.id,
            source_text=box.text,
            title=generated.title,
            translation=generated.translation,
            pinyin=generated.pinyin,
            characters=generated.characters,
            explanation=generated.explanation,
            examples=generated.examples,
        )
