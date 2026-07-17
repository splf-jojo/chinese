import type { CSSProperties } from "react";
import { LoaderCircle } from "lucide-react";

import type { ImageMatch, ImageSearchResponse, LearningCard, OCRBox, OCRResponse } from "../types";
import { LearningCardView } from "./LearningCardView";
import { OcrPolygon } from "./OcrPolygon";
import { SearchPanel } from "./SearchPanel";


type WorkspaceProps = {
  previewUrl: string | null;
  ocrResult: OCRResponse | null;
  searchResult: ImageSearchResponse | null;
  selectedBox: OCRBox | null;
  selectedBoxId: string | null;
  activeCard: LearningCard | null;
  loadingImage: boolean;
  loadingBoxId: string | null;
  savingUpload: boolean;
  photoFrameStyle?: CSSProperties;
  showSearchPanel: boolean;
  showRightPanel: boolean;
  onBoxClick: (box: OCRBox) => Promise<void>;
  onMatchClick: (match: ImageMatch) => void;
  onSaveUpload: () => void;
};


export function Workspace({
  previewUrl,
  ocrResult,
  searchResult,
  selectedBox,
  selectedBoxId,
  activeCard,
  loadingImage,
  loadingBoxId,
  savingUpload,
  photoFrameStyle,
  showSearchPanel,
  showRightPanel,
  onBoxClick,
  onMatchClick,
  onSaveUpload,
}: WorkspaceProps) {
  return (
    <main className={`workspace ${showRightPanel ? "with-right-panel" : ""}`}>
      <section className="stage">
        <div className={`photo-frame ${previewUrl ? "" : "is-empty"}`} style={photoFrameStyle}>
          {previewUrl ? <img className="source-image" src={previewUrl} alt="" draggable={false} /> : null}
          <OcrOverlay
            ocrResult={ocrResult}
            selectedBoxId={selectedBoxId}
            loadingBoxId={loadingBoxId}
            onBoxClick={onBoxClick}
          />
          {loadingImage ? (
            <div className="loading-layer">
              <LoaderCircle size={30} aria-hidden="true" />
            </div>
          ) : null}
        </div>
      </section>

      {showRightPanel ? (
        <aside className="card-panel">
          {loadingBoxId && selectedBox ? (
            <div className="panel-loading">
              <span className="source-text">{selectedBox.text}</span>
              <LoaderCircle size={24} aria-hidden="true" />
            </div>
          ) : null}
          {activeCard ? <LearningCardView card={activeCard} /> : null}
          {showSearchPanel && searchResult ? (
            <SearchPanel
              result={searchResult}
              saving={savingUpload}
              onMatchClick={onMatchClick}
              onSaveUpload={onSaveUpload}
            />
          ) : null}
        </aside>
      ) : null}
    </main>
  );
}


function OcrOverlay({
  ocrResult,
  selectedBoxId,
  loadingBoxId,
  onBoxClick,
}: {
  ocrResult: OCRResponse | null;
  selectedBoxId: string | null;
  loadingBoxId: string | null;
  onBoxClick: (box: OCRBox) => Promise<void>;
}) {
  if (!ocrResult?.boxes.length) {
    return null;
  }

  return (
    <svg className="ocr-overlay" viewBox="0 0 1 1" preserveAspectRatio="none">
      {ocrResult.boxes.map((box) => (
        <OcrPolygon
          key={box.id}
          box={box}
          selectedBoxId={selectedBoxId}
          loadingBoxId={loadingBoxId}
          onBoxClick={onBoxClick}
        />
      ))}
    </svg>
  );
}
