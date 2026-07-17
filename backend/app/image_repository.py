from __future__ import annotations

from .database import ensure_schema
from .repositories.image_reads import ImageReadMixin
from .repositories.image_search import ImageSearchMixin
from .repositories.image_writes import ImageWriteMixin
from .repositories.learning_cards import LearningCardMixin


class ImageRepository(ImageReadMixin, ImageSearchMixin, ImageWriteMixin, LearningCardMixin):
    def ensure_ready(self) -> None:
        ensure_schema()


image_repository = ImageRepository()
