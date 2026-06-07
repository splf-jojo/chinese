from __future__ import annotations

from io import BytesIO
import logging
import os
from threading import RLock
from typing import Any

from fastapi import HTTPException, UploadFile, status
from PIL import Image, UnidentifiedImageError

from .models import BoundingBox, OCRBox


ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}
logger = logging.getLogger(__name__)

# PaddlePaddle 3.3.x + PaddleOCR 3.x can fail on Windows CPU inference when
# PaddleX enables MKLDNN/oneDNN by default. This must be set before importing
# paddleocr/paddlex.
os.environ.setdefault("PADDLE_PDX_ENABLE_MKLDNN_BYDEFAULT", "0")


class OCREngineError(RuntimeError):
    pass


async def read_image_upload(file: UploadFile, max_bytes: int, max_pixels: int) -> tuple[bytes, int, int]:
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only JPEG, PNG, and WEBP images are supported.",
        )

    data = await file.read()
    if not data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Image file is empty.")
    if len(data) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Image is larger than {max_bytes // 1024 // 1024} MB.",
        )

    try:
        with Image.open(BytesIO(data)) as image:
            image.load()
            width, height = image.size
    except UnidentifiedImageError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid image file.") from exc

    if width * height > max_pixels:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Image dimensions are too large.",
        )

    return data, width, height


class OCREngine:
    def __init__(self, use_paddleocr: bool) -> None:
        self._use_paddleocr = use_paddleocr
        self._paddle: Any | None = None
        self._paddle_failed = False
        self._lock = RLock()

    def recognize(self, data: bytes, width: int, height: int) -> list[OCRBox]:
        if not self._use_paddleocr:
            raise OCREngineError("Real OCR is disabled. Set USE_PADDLEOCR=true and install PaddleOCR.")

        return self._recognize_with_paddle(data, width, height)

    def _recognize_with_paddle(self, data: bytes, width: int, height: int) -> list[OCRBox]:
        if self._paddle_failed:
            raise OCREngineError("PaddleOCR initialization failed earlier. Restart the backend after fixing it.")

        try:
            with self._lock:
                return self._recognize_with_paddle_locked(data, width, height)
        except ModuleNotFoundError as exc:
            self._paddle_failed = True
            logger.exception("ocr.paddle.dependencies_missing")
            raise OCREngineError("PaddleOCR dependencies are not installed.") from exc
        except Exception as exc:
            logger.exception("ocr.paddle.failed")
            raise OCREngineError(f"PaddleOCR failed: {exc}") from exc

    def _recognize_with_paddle_locked(self, data: bytes, width: int, height: int) -> list[OCRBox]:
        try:
            if self._paddle is None:
                logger.info("ocr.paddle.init.start lang=ch")
                from paddleocr import PaddleOCR

                self._paddle = PaddleOCR(
                    lang="ch",
                    use_textline_orientation=True,
                    use_doc_orientation_classify=False,
                    use_doc_unwarping=False,
                    enable_mkldnn=False,
                )
                logger.info("ocr.paddle.init.finish")

            import numpy as np

            with Image.open(BytesIO(data)) as image:
                image = image.convert("RGB")
                image_array = np.array(image)

            logger.info("ocr.paddle.predict.start image_width=%s image_height=%s", width, height)
            raw_result = self._run_paddle_predict(image_array)
            logger.info("ocr.paddle.predict.finish result_type=%s", type(raw_result).__name__)

            boxes = parse_paddle_result(raw_result, width, height)
            logger.info("ocr.parse.finish boxes=%s", len(boxes))
            log_ocr_boxes(boxes)
            return boxes
        except ModuleNotFoundError:
            raise
        except Exception:
            raise

    def _run_paddle_predict(self, image_array: Any) -> Any:
        if hasattr(self._paddle, "predict"):
            try:
                return self._paddle.predict(
                    image_array,
                    use_textline_orientation=True,
                )
            except TypeError as exc:
                if "use_textline_orientation" not in str(exc):
                    raise
                logger.info("ocr.paddle.predict.retry_without_textline_orientation")
                return self._paddle.predict(image_array)

        return self._paddle.ocr(image_array, cls=True)


def parse_paddle_result(raw_result: Any, width: int, height: int) -> list[OCRBox]:
    boxes: list[OCRBox] = []
    for result in iter_paddle_results(raw_result):
        if is_structured_paddle_result(result):
            parsed_lines = parse_structured_paddle_result(result)
        else:
            parsed = parse_legacy_paddle_line(result)
            parsed_lines = [parsed] if parsed is not None else []

        for parsed in parsed_lines:
            if parsed is None:
                continue
            points, text, confidence = parsed
            if not text.strip():
                continue
            polygon = normalize_polygon(points, width, height)
            if not polygon:
                continue
            bbox = bbox_from_polygon(polygon)
            boxes.append(
                OCRBox(
                    id=f"box_{len(boxes) + 1}",
                    text=text.strip(),
                    confidence=clamp01(confidence),
                    bbox=bbox,
                    polygon=polygon,
                )
            )
    return boxes


def iter_paddle_results(raw_result: Any) -> list[Any]:
    if not raw_result:
        return []

    if is_structured_paddle_result(raw_result):
        return [raw_result]

    if len(raw_result) == 1 and isinstance(raw_result[0], list):
        inner = raw_result[0]
        if inner and is_structured_paddle_result(inner[0]):
            return inner
        return inner

    return raw_result


def is_structured_paddle_result(value: Any) -> bool:
    return isinstance(value, dict) and "rec_texts" in value


def parse_structured_paddle_result(result: dict[str, Any]) -> list[tuple[Any, str, float]]:
    texts = to_plain_list(result.get("rec_texts", []))
    scores = to_plain_list(result.get("rec_scores", []))
    polygons = to_plain_list(result.get("rec_polys", [])) or to_plain_list(result.get("dt_polys", []))
    axis_boxes = to_plain_list(result.get("rec_boxes", []))

    parsed: list[tuple[Any, str, float]] = []
    for index, text_value in enumerate(texts):
        text = str(text_value)
        confidence = safe_float(scores[index] if index < len(scores) else 0.0)
        points: Any | None = None
        if index < len(polygons):
            points = polygons[index]
        elif index < len(axis_boxes):
            points = polygon_from_axis_box(axis_boxes[index])
        if points is not None:
            parsed.append((points, text, confidence))
    return parsed


def parse_legacy_paddle_line(line: Any) -> tuple[Any, str, float] | None:
    if not isinstance(line, (list, tuple)) or len(line) < 2:
        return None

    points = line[0]
    text_confidence = line[1]
    if not isinstance(text_confidence, (list, tuple)) or len(text_confidence) < 2:
        return None

    text = str(text_confidence[0])
    try:
        confidence = safe_float(text_confidence[1])
    except (TypeError, ValueError):
        confidence = 0.0

    return points, text, confidence


def normalize_polygon(points: Any, width: int, height: int) -> list[list[float]]:
    plain_points = to_plain_list(points)
    if is_axis_box(plain_points):
        plain_points = polygon_from_axis_box(plain_points)

    polygon: list[list[float]] = []
    for point in plain_points:
        if not isinstance(point, (list, tuple)) or len(point) < 2:
            continue
        x, y = safe_float(point[0]), safe_float(point[1])
        polygon.append([clamp01(x / width), clamp01(y / height)])
    return polygon


def bbox_from_polygon(polygon: list[list[float]]) -> BoundingBox:
    xs = [point[0] for point in polygon]
    ys = [point[1] for point in polygon]
    left = min(xs)
    top = min(ys)
    right = max(xs)
    bottom = max(ys)
    return BoundingBox(x=left, y=top, width=max(0.0, right - left), height=max(0.0, bottom - top))


def log_ocr_boxes(boxes: list[OCRBox]) -> None:
    logger.info("ocr.box count=%s", len(boxes))


def polygon_from_axis_box(box: Any) -> list[list[float]]:
    plain_box = to_plain_list(box)
    if not is_axis_box(plain_box):
        return []
    left, top, right, bottom = [safe_float(value) for value in plain_box[:4]]
    return [[left, top], [right, top], [right, bottom], [left, bottom]]


def is_axis_box(value: Any) -> bool:
    return (
        isinstance(value, (list, tuple))
        and len(value) >= 4
        and all(isinstance(item, (int, float)) for item in value[:4])
    )


def to_plain_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if hasattr(value, "tolist"):
        return value.tolist()
    if isinstance(value, tuple):
        return list(value)
    if isinstance(value, list):
        return value
    return [value]


def safe_float(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def clamp01(value: float) -> float:
    return max(0.0, min(1.0, value))
