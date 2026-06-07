from functools import lru_cache
from hashlib import sha256
import os
from pathlib import Path

from dotenv import load_dotenv


BACKEND_DIR = Path(__file__).resolve().parents[1]
DOTENV_PATH = BACKEND_DIR / ".env"
load_dotenv(DOTENV_PATH, override=True)


def env_str(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name, default)
    if value is None:
        return None
    value = value.strip().strip('"').strip("'")
    return value or None


class Settings:
    def __init__(self) -> None:
        self.dotenv_path = DOTENV_PATH
        self.log_level = env_str("LOG_LEVEL", "INFO").upper()
        self.max_image_mb = int(env_str("MAX_IMAGE_MB", "8"))
        self.max_image_bytes = self.max_image_mb * 1024 * 1024
        self.max_image_pixels = int(env_str("MAX_IMAGE_PIXELS", "24000000"))
        self.use_paddleocr = env_str("USE_PADDLEOCR", "false").lower() == "true"
        self.openai_api_key = env_str("OPENAI_API_KEY")
        self.openai_model = env_str("OPENAI_MODEL", "gpt-4o-mini")
        self.database_url = env_str("DATABASE_URL")
        self.clip_model_name = env_str("CLIP_MODEL_NAME", "ViT-B-32")
        self.clip_pretrained = env_str("CLIP_PRETRAINED", "laion2b_s34b_b79k")
        self.clip_device = env_str("CLIP_DEVICE", "cpu")
        raw_origins = env_str(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173",
        )
        self.cors_origins = [origin.strip() for origin in raw_origins.split(",") if origin.strip()]

    @property
    def openai_key_fingerprint(self) -> str:
        if not self.openai_api_key:
            return "unset"
        digest = sha256(self.openai_api_key.encode("utf-8")).hexdigest()[:10]
        return f"set len={len(self.openai_api_key)} sha256={digest}"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
