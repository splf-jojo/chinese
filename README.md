# Chinese Photo Tutor

MVP приложения из `agents/idea.md`: пользователь загружает фото с китайским текстом, backend ищет похожие сохранённые фото через CLIP + PostgreSQL/pgvector, а OCR запускается только при сохранении нового фото в базу. Клик по сохранённому похожему фото показывает уже сохранённые OCR-боксы без повторного OCR, клик по боксу генерирует учебную карточку на русском.

## Структура

- `backend/` - FastAPI API.
- `frontend/` - React + Tailwind UI.
- `agents/` - исходная идея, UML и примеры экранов.

## Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Backend ожидает существующую PostgreSQL-базу с установленным `pgvector`. Фото сохраняются прямо в PostgreSQL как `BYTEA`, embedding хранится в `vector(512)`, поиск идёт через cosine distance.

```env
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/chinese_trash
CLIP_MODEL_NAME=ViT-B-32
CLIP_PRETRAINED=laion2b_s34b_b79k
CLIP_DEVICE=cpu
```

Приложение само применяет `backend/migrations/001_image_store.sql` при первом запросе к image store. Если `pgvector` не установлен на PostgreSQL-сервере, image store endpoints вернут ошибку.

```bash
cd backend
python -c "from app.database import ensure_schema; ensure_schema()"
```

OCR работает через PaddleOCR. OCR запускается только при сохранении pending upload через `/api/uploads/{upload_id}/save`.

```env
USE_PADDLEOCR=true
LOG_LEVEL=INFO
```

На Windows CPU backend автоматически отключает PaddleX MKLDNN/oneDNN default path для PaddleOCR 3.x, потому что он может падать с `ConvertPirAttribute2RuntimeAttribute`.

Для LLM-карточек заполни в `backend/.env`:

```env
OPENAI_API_KEY=...
OPENAI_MODEL=gpt-4o-mini
```

Если `OPENAI_API_KEY` пустой или OpenAI вернул ошибку, `/api/cards` вернёт ошибку `502`. Сгенерированные AI-карточки сохраняются в PostgreSQL в `learning_cards.card` как `JSONB` и повторно используются по `ocr_box_id`, `target_language`, `model`, `prompt_version`.

Frontend не загружает дефолтное фото: пользователь выбирает реальный файл вручную.

## Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev -- --host 0.0.0.0
```

Открой `http://localhost:5173`. Frontend ожидает backend на `http://localhost:8000`; это можно изменить через `frontend/.env`:

```env
VITE_API_URL=http://localhost:8000
```

## API

### `POST /api/images/search`

`multipart/form-data`:

```text
image=<file>
```

Считает CLIP embedding, ищет top 5 похожих сохранённых фото и сохраняет upload во временный in-memory cache. OCR здесь не запускается.

Ответ:

```json
{
  "upload_id": "up_123",
  "image_width": 1256,
  "image_height": 751,
  "matches": [
    {
      "image_id": "8a690c5b-2ae7-4c40-a913-9309b631b886",
      "image_url": "/api/images/8a690c5b-2ae7-4c40-a913-9309b631b886/content",
      "filename": "street.png",
      "image_width": 1256,
      "image_height": 751,
      "similarity": 0.91
    }
  ]
}
```

### `POST /api/uploads/{upload_id}/save`

Запускает OCR один раз для pending upload, сохраняет фото, embedding и OCR-боксы в PostgreSQL.

Ответ:

```json
{
  "image_id": "8a690c5b-2ae7-4c40-a913-9309b631b886",
  "image_url": "/api/images/8a690c5b-2ae7-4c40-a913-9309b631b886/content",
  "filename": "street.png",
  "content_type": "image/png",
  "image_width": 1256,
  "image_height": 751,
  "boxes": [
    {
      "id": "6fce9fcb-7087-4425-9774-2ec56cfa9f50",
      "text": "美伦大楼",
      "confidence": 0.94,
      "bbox": {
        "x": 0.656,
        "y": 0.319,
        "width": 0.142,
        "height": 0.052
      },
      "polygon": [
        [0.656, 0.319],
        [0.798, 0.319],
        [0.798, 0.371],
        [0.656, 0.371]
      ]
    }
  ]
}
```

### `GET /api/images/{image_id}`

Возвращает сохранённое фото как `OCRResponse` плюс `image_url`, `filename`, `content_type`. OCR повторно не вызывается.

### `GET /api/images`

Возвращает последние сохранённые фото для галереи.

Query params:

```text
limit=10
offset=0
```

Ответ:

```json
{
  "images": [
    {
      "image_id": "8a690c5b-2ae7-4c40-a913-9309b631b886",
      "image_url": "/api/images/8a690c5b-2ae7-4c40-a913-9309b631b886/content",
      "filename": "street.png",
      "image_width": 1256,
      "image_height": 751,
      "created_at": "2026-06-08T12:00:00Z"
    }
  ],
  "limit": 10,
  "offset": 0,
  "has_more": false
}
```

### `GET /api/images/{image_id}/content`

Возвращает байты фото из PostgreSQL.

### `POST /api/cards`

```json
{
  "image_id": "8a690c5b-2ae7-4c40-a913-9309b631b886",
  "box_id": "6fce9fcb-7087-4425-9774-2ec56cfa9f50",
  "target_language": "ru"
}
```

`box_id` читается из PostgreSQL. Перед вызовом OpenAI backend ищет готовую карточку в `learning_cards`; если записи нет, генерирует карточку и сохраняет её.

## Проверки

```bash
PYTHONPYCACHEPREFIX=/tmp/codex_pycache python3 -m compileall backend/app
cd frontend && npm run build
```
