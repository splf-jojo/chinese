import { useState, type Dispatch, type SetStateAction } from "react";

import { listImages } from "../api";
import type { GalleryImage } from "../types";
import { errorMessage } from "../utils/errorMessage";


const GALLERY_PAGE_SIZE = 10;


export function useGallery(setError: Dispatch<SetStateAction<string | null>>) {
  const [galleryImages, setGalleryImages] = useState<GalleryImage[]>([]);
  const [galleryHasMore, setGalleryHasMore] = useState(false);
  const [loadingGallery, setLoadingGallery] = useState(false);

  async function loadGalleryPage(offset: number, append: boolean) {
    setError(null);
    setLoadingGallery(true);
    try {
      const response = await listImages(offset, GALLERY_PAGE_SIZE);
      setGalleryImages((current) => (append ? [...current, ...response.images] : response.images));
      setGalleryHasMore(response.has_more);
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setLoadingGallery(false);
    }
  }

  async function loadInitialGallery() {
    await loadGalleryPage(0, false);
  }

  async function loadMoreGallery() {
    await loadGalleryPage(galleryImages.length, true);
  }

  function clearGallery() {
    setGalleryImages([]);
    setGalleryHasMore(false);
  }

  return {
    galleryImages,
    galleryHasMore,
    loadingGallery,
    clearGallery,
    loadInitialGallery,
    loadMoreGallery,
  };
}
