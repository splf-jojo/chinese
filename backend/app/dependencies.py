from __future__ import annotations

import logging

from .cards import CardService
from .clip_service import ClipImageEmbedder
from .config import get_settings
from .logging_config import configure_logging
from .ocr import OCREngine


settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger(__name__)

logger.info(
    "settings.loaded dotenv_path=%s openai_key=%s openai_model=%s use_paddleocr=%s database_configured=%s clip_model=%s clip_pretrained=%s clip_device=%s",
    settings.dotenv_path,
    settings.openai_key_fingerprint,
    settings.openai_model,
    settings.use_paddleocr,
    bool(settings.database_url),
    settings.clip_model_name,
    settings.clip_pretrained,
    settings.clip_device,
)

ocr_engine = OCREngine(use_paddleocr=settings.use_paddleocr)
card_service = CardService(settings)
clip_embedder = ClipImageEmbedder(settings)
