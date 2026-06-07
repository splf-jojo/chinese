import type { CSSProperties, KeyboardEvent } from "react";
import { useRef, useState } from "react";
import { ImageUp, LoaderCircle, Plus } from "lucide-react";

import { buildCard, getSavedImage, resolveImageUrl, savePendingUpload, searchSimilarImages } from "./api";
import type { ImageMatch, ImageSearchResponse, LearningCard, OCRBox, OCRResponse } from "./types";

function App() {
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const latestCardRequest = useRef<string | null>(null);

  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [ocrResult, setOcrResult] = useState<OCRResponse | null>(null);
  const [selectedBoxId, setSelectedBoxId] = useState<string | null>(null);
  const [activeCard, setActiveCard] = useState<LearningCard | null>(null);
  const [searchResult, setSearchResult] = useState<ImageSearchResponse | null>(null);
  const [cardCache, setCardCache] = useState<Record<string, LearningCard>>({});
  const [loadingImage, setLoadingImage] = useState(false);
  const [loadingBoxId, setLoadingBoxId] = useState<string | null>(null);
  const [savingUpload, setSavingUpload] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const selectedBox = ocrResult?.boxes.find((box) => box.id === selectedBoxId) ?? null;
  const currentImageSize = ocrResult ?? searchResult;
  const photoFrameStyle: CSSProperties | undefined = currentImageSize
    ? ({
        aspectRatio: `${currentImageSize.image_width} / ${currentImageSize.image_height}`,
        "--image-ratio": `${currentImageSize.image_width / currentImageSize.image_height}`,
      } as CSSProperties)
    : undefined;
  const showSearchPanel = Boolean(searchResult && !activeCard && !loadingBoxId);
  const showPanel = Boolean(activeCard || loadingBoxId || selectedBox || showSearchPanel);

  async function uploadImage(file: File) {
    setError(null);
    setLoadingImage(true);
    setSelectedBoxId(null);
    setActiveCard(null);
    setSearchResult(null);
    setCardCache({});
    latestCardRequest.current = null;

    setPreview(URL.createObjectURL(file));

    try {
      const result = await searchSimilarImages(file);
      setOcrResult(null);
      setSearchResult(result);
    } catch (caught) {
      setOcrResult(null);
      setSearchResult(null);
      setError(errorMessage(caught));
    } finally {
      setLoadingImage(false);
    }
  }

  async function handleBoxClick(box: OCRBox) {
    if (!ocrResult) {
      return;
    }

    const cacheKey = `${ocrResult.image_id}:${box.id}:${box.text}`;
    setSelectedBoxId(box.id);
    setError(null);

    const cachedCard = cardCache[cacheKey];
    if (cachedCard) {
      latestCardRequest.current = null;
      setLoadingBoxId(null);
      setActiveCard(cachedCard);
      return;
    }

    latestCardRequest.current = cacheKey;
    setLoadingBoxId(box.id);
    setActiveCard(null);

    try {
      const card = await buildCard(ocrResult.image_id, box.id);
      setCardCache((current) => ({ ...current, [cacheKey]: card }));
      if (latestCardRequest.current === cacheKey) {
        setActiveCard(card);
      }
    } catch (caught) {
      if (latestCardRequest.current === cacheKey) {
        setError(errorMessage(caught));
      }
    } finally {
      if (latestCardRequest.current === cacheKey) {
        setLoadingBoxId(null);
        latestCardRequest.current = null;
      }
    }
  }

  async function handleMatchClick(match: ImageMatch) {
    setError(null);
    setLoadingImage(true);
    setSelectedBoxId(null);
    setActiveCard(null);
    latestCardRequest.current = null;

    try {
      const image = await getSavedImage(match.image_id);
      setPreview(resolveImageUrl(image.image_url));
      setOcrResult(image);
      setSearchResult(null);
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setLoadingImage(false);
    }
  }

  async function handleSaveUpload() {
    if (!searchResult) {
      return;
    }

    setError(null);
    setSavingUpload(true);
    setLoadingImage(true);
    setSelectedBoxId(null);
    setActiveCard(null);
    latestCardRequest.current = null;

    try {
      const image = await savePendingUpload(searchResult.upload_id);
      setPreview(resolveImageUrl(image.image_url));
      setOcrResult(image);
      setSearchResult(null);
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setSavingUpload(false);
      setLoadingImage(false);
    }
  }

  function handleFileChange(event: React.ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (file) {
      void uploadImage(file);
    }
  }

  function setPreview(nextUrl: string) {
    setPreviewUrl((current) => {
      if (current?.startsWith("blob:")) {
        URL.revokeObjectURL(current);
      }
      return nextUrl;
    });
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="toolbar">
          <input
            ref={fileInputRef}
            className="sr-only"
            type="file"
            accept="image/png,image/jpeg,image/webp"
            onChange={handleFileChange}
          />
          <button
            className="tool-button"
            type="button"
            title="Выбрать фото"
            onClick={() => fileInputRef.current?.click()}
          >
            <ImageUp size={18} aria-hidden="true" />
            <span>Фото</span>
          </button>
        </div>
      </header>

      <main className={`workspace ${showPanel ? "with-panel" : ""}`}>
        <section className="stage">
          <div className={`photo-frame ${previewUrl ? "" : "is-empty"}`} style={photoFrameStyle}>
            {previewUrl ? <img className="source-image" src={previewUrl} alt="" draggable={false} /> : null}

            {ocrResult?.boxes.length ? (
              <svg className="ocr-overlay" viewBox="0 0 1 1" preserveAspectRatio="none">
                {ocrResult.boxes.map((box) => (
                  <OcrPolygon
                    key={box.id}
                    box={box}
                    selectedBoxId={selectedBoxId}
                    loadingBoxId={loadingBoxId}
                    onBoxClick={handleBoxClick}
                  />
                ))}
              </svg>
            ) : null}

            {loadingImage ? (
              <div className="loading-layer">
                <LoaderCircle size={30} aria-hidden="true" />
              </div>
            ) : null}
          </div>
        </section>

        {showPanel ? (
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
                onMatchClick={handleMatchClick}
                onSaveUpload={handleSaveUpload}
              />
            ) : null}
          </aside>
        ) : null}
      </main>

      {error ? <div className="error-bar">{error}</div> : null}
    </div>
  );
}

function OcrPolygon({
  box,
  selectedBoxId,
  loadingBoxId,
  onBoxClick,
}: {
  box: OCRBox;
  selectedBoxId: string | null;
  loadingBoxId: string | null;
  onBoxClick: (box: OCRBox) => Promise<void>;
}) {
  return (
    <polygon
      className={polygonClassName(box, selectedBoxId, loadingBoxId)}
      points={polygonPoints(box)}
      vectorEffect="non-scaling-stroke"
      role="button"
      tabIndex={0}
      aria-label={`${box.text} (${Math.round(box.confidence * 100)}%)`}
      onClick={() => void onBoxClick(box)}
      onKeyDown={(event) => handlePolygonKeyDown(event, box, onBoxClick)}
    >
      <title>{`${box.text} (${Math.round(box.confidence * 100)}%)`}</title>
    </polygon>
  );
}

function SearchPanel({
  result,
  saving,
  onMatchClick,
  onSaveUpload,
}: {
  result: ImageSearchResponse;
  saving: boolean;
  onMatchClick: (match: ImageMatch) => void;
  onSaveUpload: () => void;
}) {
  return (
    <div className="search-panel">
      <div className="search-heading">
        <h2>Похожие</h2>
        <span>{result.matches.length}</span>
      </div>

      <div className="match-list">
        {result.matches.map((match) => (
          <button
            key={match.image_id}
            className="match-button"
            type="button"
            title={match.filename ?? match.image_id}
            onClick={() => onMatchClick(match)}
          >
            <img src={resolveImageUrl(match.image_url)} alt="" draggable={false} />
            <span>{Math.round(match.similarity * 100)}%</span>
          </button>
        ))}
      </div>

      <button className="save-upload-button" type="button" disabled={saving} onClick={onSaveUpload}>
        {saving ? <LoaderCircle size={18} aria-hidden="true" /> : <Plus size={18} aria-hidden="true" />}
        <span>Добавить фото в базу</span>
      </button>
    </div>
  );
}

function LearningCardView({ card }: { card: LearningCard }) {
  const example = card.examples[0];

  return (
    <div className="learning-card">
      <div className="card-heading">
        <span className="source-text">{card.source_text}</span>
        <h1>{card.title}</h1>
        <p>{card.translation}</p>
        <p>{card.pinyin}</p>
      </div>

      <table className="character-table">
        <thead>
          <tr>
            <th>Иероглиф</th>
            <th>Пиньинь</th>
            <th>Значение</th>
          </tr>
        </thead>
        <tbody>
          {card.characters.map((character, index) => (
            <tr key={`${character.hanzi}-${index}`}>
              <td>{character.hanzi}</td>
              <td>{character.pinyin}</td>
              <td>{character.meaning}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <p className="explanation">{card.explanation}</p>

      {example ? (
        <div className="example">
          <p>{example.hanzi}</p>
          <p>{example.pinyin}</p>
          <p>{example.translation}</p>
        </div>
      ) : null}
    </div>
  );
}

function handlePolygonKeyDown(
  event: KeyboardEvent<SVGPolygonElement>,
  box: OCRBox,
  handleBoxClick: (box: OCRBox) => Promise<void>,
) {
  if (event.key !== "Enter" && event.key !== " ") {
    return;
  }
  event.preventDefault();
  void handleBoxClick(box);
}

function polygonClassName(box: OCRBox, selectedBoxId: string | null, loadingBoxId: string | null) {
  const names = ["ocr-polygon"];
  if (box.id === selectedBoxId) {
    names.push("is-selected");
  }
  if (box.id === loadingBoxId) {
    names.push("is-loading");
  }
  return names.join(" ");
}

function polygonPoints(box: OCRBox): string {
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

function errorMessage(caught: unknown): string {
  if (caught instanceof Error) {
    return caught.message;
  }
  return "Unexpected error";
}

export default App;
