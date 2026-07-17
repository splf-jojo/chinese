# Backend

FastAPI backend для фото с китайским текстом: ищет похожие сохранённые фото, сохраняет новые фото с OCR-боксами и генерирует учебные карточки по выбранному тексту.

## Файлы

- `app/main.py` - создаёт FastAPI app, подключает CORS, middleware и routers.
- `app/api/images.py` - HTTP endpoints для поиска, списка, чтения фото и байтов фото.
- `app/api/uploads.py` - HTTP endpoint сохранения pending upload в базу.
- `app/api/cards.py` - HTTP endpoint генерации учебной карточки.
- `app/services/image_search.py` - use case поиска похожих фото по новому upload.
- `app/services/image_gallery.py` - use cases чтения сохранённых фото.
- `app/services/upload_save.py` - use case OCR + сохранения pending upload.
- `app/services/learning_cards.py` - use case чтения OCR-бокса, кэша карточки и OpenAI generation.
- `app/image_uploads.py` - проверка типа, размера и размеров изображения.
- `app/clip_service.py` - загрузка CLIP/open_clip и построение image embedding.
- `app/ocr_engine.py` - lazy init PaddleOCR и запуск OCR.
- `app/ocr_parser.py` - перевод PaddleOCR result в `OCRBox`.
- `app/ocr_geometry.py` - polygon/bbox нормализация в координаты `0..1`.
- `app/image_repository.py` - фасад repository.
- `app/repositories/*.py` - SQL чтение/поиск/запись фото и карточек.
- `app/pending_uploads.py` - временное in-memory хранилище upload до сохранения.
- `app/models.py` - Pydantic request/response модели.
- `app/database.py` - SQLAlchemy engine и применение миграции.
- `migrations/001_image_store.sql` - таблицы `images`, `ocr_boxes`, `learning_cards`.

## Use Cases

### 1. Добавление нового фото

1. `POST /api/images/search` -> `api/images.py`.
2. `services/image_search.py` читает upload через `image_uploads.py`.
3. `clip_service.py` строит CLIP embedding.
4. `repositories/image_search.py` ищет похожие фото в PostgreSQL/pgvector.
5. `pending_uploads.py` сохраняет байты, размеры и embedding во временный cache.
6. Frontend показывает похожие фото и кнопку сохранения.
7. `POST /api/uploads/{upload_id}/save` -> `api/uploads.py`.
8. `services/upload_save.py` берёт pending upload, запускает `ocr_engine.py`.
9. `ocr_parser.py` + `ocr_geometry.py` превращают OCR result в боксы.
10. `repositories/image_writes.py` сохраняет фото, embedding и OCR-боксы в БД.

### 2. Получение текста с фото

1. `GET /api/images/{image_id}` -> `api/images.py`.
2. `services/image_gallery.py` запрашивает сохранённое фото.
3. `repositories/image_reads.py` читает metadata и OCR-боксы из БД.
4. Backend возвращает `SavedImageResponse` с `boxes`.
5. Frontend рисует polygon overlay; OCR повторно не запускается.

### 3. Генерация карточки по OCR-боксу

1. `POST /api/cards` -> `api/cards.py`.
2. `services/learning_cards.py` читает OCR-бокс через `repositories/image_reads.py`.
3. `repositories/learning_cards.py` проверяет кэш карточки.
4. Если кэша нет, `cards.py` вызывает OpenAI и валидирует JSON.
5. `repositories/learning_cards.py` сохраняет карточку в `learning_cards`.
