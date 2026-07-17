import { ImageUp, LoaderCircle } from "lucide-react";

import { resolveImageUrl } from "../api";
import type { GalleryImage } from "../types";


type GalleryPageProps = {
  images: GalleryImage[];
  loading: boolean;
  hasMore: boolean;
  onImageClick: (image: GalleryImage) => void;
  onUploadClick: () => void;
  onLoadMore: () => void;
};


export function GalleryPage({
  images,
  loading,
  hasMore,
  onImageClick,
  onUploadClick,
  onLoadMore,
}: GalleryPageProps) {
  return (
    <main className="gallery-page">
      <div className="gallery-grid">
        {images.map((image) => (
          <button
            key={image.image_id}
            className="gallery-item"
            type="button"
            onClick={() => onImageClick(image)}
          >
            <img src={resolveImageUrl(image.image_url)} alt="" draggable={false} />
          </button>
        ))}
        <button className="gallery-item gallery-upload-item" type="button" onClick={onUploadClick}>
          <div className="gallery-upload-icon">
            <ImageUp size={42} aria-hidden="true" />
          </div>
        </button>
      </div>

      <div className="gallery-actions">
        {hasMore ? (
          <button className="load-more-button" type="button" disabled={loading} onClick={onLoadMore}>
            {loading ? <LoaderCircle size={18} aria-hidden="true" /> : null}
            <span>Загрузить больше фото</span>
          </button>
        ) : null}
        {loading && !hasMore ? <LoaderCircle className="gallery-loader" size={24} aria-hidden="true" /> : null}
      </div>
    </main>
  );
}
