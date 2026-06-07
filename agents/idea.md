# Приложение для изучения китайского по фото

## Идея

Пользователь загружает фото с китайским текстом, например вывеску на улице. Backend делает OCR, находит фрагменты текста распознает их и возвращает frontend координаты боксов. React показывает исходное фото и поверх него кликабельные OCR-боксы.

Когда пользователь кликает по одному боксу, backend отправляет его в OpenAI API. LLM возвращает учебную карточку: иероглифы, пиньинь, перевод, разбор по символам и короткое объяснение на русском.

## Стек

- Frontend: React + Tailwind CSS.
- Backend: Python + FastAPI.
- OCR: PaddleOCR или другой OCR-движок с хорошей поддержкой китайского.
- LLM: OpenAI API для генерации карточек.
- Хранение MVP: временное хранение изображения и OCR-результата по `image_id`.

## Основные пользовательские действия

1. Upload photo -> OCR -> boxes overlay.
2. Click OCR box -> OpenAI API -> learning card.

## Диаграммы UML

### Action 1: загрузка фото и OCR

![Upload OCR UML](./uml/action-01-upload-ocr.svg)

### Action 2: клик по боксу и генерация карточки

![Click Box Card UML](./uml/action-02-click-box-card.svg)

## Примеры экранов

- `./exmaple/01_uploaded_photo.png` - пользователь загрузил исходное фото.
- `./exmaple/02_ocr_boxes_result.png` - frontend показывает OCR-боксы поверх фото.
- `./exmaple/03_llm_card_result.png` - пользователь кликнул по боксу, frontend показывает карточку.

Папка называется `exmaple`, потому что именно такой путь был указан в задаче.

## Backend API MVP

### `POST /api/ocr`

Запрос:

```http
POST /api/ocr
Content-Type: multipart/form-data

image=<file>
```

Ответ:

```json
{
  "image_id": "img_123",
  "image_width": 1256,
  "image_height": 751,
  "boxes": [
    {
      "id": "box_1",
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

Координаты лучше отдавать нормализованными от `0` до `1`, чтобы frontend мог корректно рисовать боксы при любом размере изображения.

### `POST /api/cards`

Запрос:

```json
{
  "image_id": "img_123",
  "box_id": "box_1",
  "target_language": "ru"
}
```

Ответ:

```json
{
  "box_id": "box_1",
  "source_text": "美伦大楼",
  "title": "美伦大楼 --- Meilun Dalou",
  "translation": "Здание Мэйлунь",
  "pinyin": "mei lun da lou",
  "characters": [
    {
      "hanzi": "美",
      "pinyin": "mei",
      "meaning": "красивый, прекрасный"
    },
    {
      "hanzi": "伦",
      "pinyin": "lun",
      "meaning": "порядок, этика; часто часть имени"
    },
    {
      "hanzi": "大",
      "pinyin": "da",
      "meaning": "большой"
    },
    {
      "hanzi": "楼",
      "pinyin": "lou",
      "meaning": "здание, многоэтажный корпус"
    }
  ],
  "explanation": "美伦 чаще всего является частью собственного названия. 大楼 означает большое здание или корпус.",
  "examples": [
    {
      "hanzi": "这是一座大楼。",
      "pinyin": "Zhe shi yi zuo da lou.",
      "translation": "Это большое здание."
    }
  ]
}
```

## Frontend MVP

- Экран загрузки фото.
- Отображение фото в контейнере с `position: relative`.
- OCR-боксы как absolute overlays поверх изображения.
- Состояния бокса: normal, hover, selected, loading.
- Side panel или modal с карточкой после клика.
- Кэш карточек на клиенте, чтобы повторный клик по тому же боксу не дергал LLM заново.
- не добавлять безсмысленных текстов, карточек, лейболов, кнопок
- не добавлять hint текст то есть текст которые обхясняет Ui

## Backend MVP

- Принимать изображение через FastAPI.
- Валидировать тип и размер файла.
- Запускать OCR.
- Сохранять `image_id -> OCRResult` во временном хранилище.
- Возвращать список боксов.
- По `image_id` и `box_id` доставать текст.
- Отправлять текст в OpenAI API.
- Требовать от LLM JSON-ответ по фиксированной схеме.
- Валидировать ответ перед отправкой на frontend.

## OpenAI prompt idea

System:

```text
You are a Chinese language tutor. Return only valid JSON matching the requested schema.
Explain Chinese text for a Russian-speaking learner.
```

User:

```text
Analyze this Chinese text from a street photo: "美伦大楼".
Return title, pinyin, translation, character breakdown, short explanation, and one example sentence.
```

## Риски и решения

- OCR может ошибаться на вывесках под углом. Решение: хранить confidence и показывать пользователю возможность выбрать или поправить текст.
- Координаты могут съезжать при ресайзе фото. Решение: отдавать нормализованные координаты и пересчитывать overlay на frontend.
- LLM может вернуть невалидный JSON. Решение: использовать строгую JSON schema и backend validation.
- Один и тот же бокс может генерировать карточку несколько раз. Решение: кэшировать карточки по `image_id + box_id + source_text`.

## Следующие шаги

1. Сделать FastAPI endpoint `/api/ocr`.
2. Подключить PaddleOCR для китайского текста.
3. Сделать React экран загрузки и overlay-боксы.
4. Сделать endpoint `/api/cards` с OpenAI API.
5. Добавить карточку с таблицей иероглифов, пиньинем и объяснением.
