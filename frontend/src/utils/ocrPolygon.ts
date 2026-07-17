import type { OCRBox } from "../types";

export function polygonClassName(box: OCRBox, selectedBoxId: string | null, loadingBoxId: string | null) {
  const names = ["ocr-polygon"];
  if (box.id === selectedBoxId) {
    names.push("is-selected");
  }
  if (box.id === loadingBoxId) {
    names.push("is-loading");
  }
  return names.join(" ");
}

export function polygonPoints(box: OCRBox): string {
  return polygonOrBoundingBox(box)
    .map(([x, y]) => `${x},${y}`)
    .join(" ");
}

function polygonOrBoundingBox(box: OCRBox): number[][] {
  if (box.polygon.length >= 3) {
    return box.polygon;
  }

  const { x, y, width, height } = box.bbox;
  return [
    [x, y],
    [x + width, y],
    [x + width, y + height],
    [x, y + height],
  ];
}
