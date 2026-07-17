import type { OCRBox } from "../types";
import { polygonClassName, polygonPoints } from "../utils/ocrPolygon";


type OcrPolygonProps = {
  box: OCRBox;
  selectedBoxId: string | null;
  loadingBoxId: string | null;
  onBoxClick: (box: OCRBox) => Promise<void>;
};


export function OcrPolygon({ box, selectedBoxId, loadingBoxId, onBoxClick }: OcrPolygonProps) {
  return (
    <polygon
      className={polygonClassName(box, selectedBoxId, loadingBoxId)}
      points={polygonPoints(box)}
      vectorEffect="non-scaling-stroke"
      focusable="false"
      aria-hidden="true"
      onMouseDown={(event) => event.preventDefault()}
      onClick={() => void onBoxClick(box)}
    />
  );
}
