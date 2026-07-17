import { LoaderCircle, Plus } from "lucide-react";

import { resolveImageUrl } from "../api";
import type { ImageMatch, ImageSearchResponse } from "../types";


type SearchPanelProps = {
  result: ImageSearchResponse;
  saving: boolean;
  onMatchClick: (match: ImageMatch) => void;
  onSaveUpload: () => void;
};


export function SearchPanel({ result, saving, onMatchClick, onSaveUpload }: SearchPanelProps) {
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
