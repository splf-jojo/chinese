import { useEffect, useRef, useState, type ChangeEvent, type CSSProperties } from "react";

import { getSavedImage, resolveImageUrl, savePendingUpload, searchSimilarImages } from "../api";
import type { AppView, GalleryImage, ImageMatch, ImageSearchResponse, OCRResponse } from "../types";
import { errorMessage } from "../utils/errorMessage";
import { useGallery } from "./useGallery";
import { useLearningCards } from "./useLearningCards";
import { usePreviewUrl } from "./usePreviewUrl";


export function usePhotoTutor() {
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const didLoadInitialGallery = useRef(false);
  const [ocrResult, setOcrResult] = useState<OCRResponse | null>(null);
  const [searchResult, setSearchResult] = useState<ImageSearchResponse | null>(null);
  const [loadingImage, setLoadingImage] = useState(false);
  const [savingUpload, setSavingUpload] = useState(false);
  const [view, setView] = useState<AppView>("gallery");
  const [error, setError] = useState<string | null>(null);

  const { previewUrl, setPreview } = usePreviewUrl();
  const gallery = useGallery(setError);
  const cards = useLearningCards(ocrResult, setError);
  const currentImageSize = ocrResult ?? searchResult;
  const showSearchPanel = Boolean(searchResult && !cards.activeCard && !cards.loadingBoxId);
  const showRightPanel = Boolean((cards.loadingBoxId && cards.selectedBox) || cards.activeCard || showSearchPanel);
  const photoFrameStyle = getPhotoFrameStyle(currentImageSize);

  useEffect(() => {
    if (didLoadInitialGallery.current) {
      return;
    }
    didLoadInitialGallery.current = true;
    void gallery.loadInitialGallery();
  }, []);

  async function uploadImage(file: File) {
    setError(null);
    setLoadingImage(true);
    setOcrResult(null);
    setSearchResult(null);
    cards.resetCards({ clearCache: true });
    setView("workspace");
    setPreview(URL.createObjectURL(file));

    try {
      setSearchResult(await searchSimilarImages(file));
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setLoadingImage(false);
    }
  }

  async function handleSavedImageClick(image: GalleryImage | ImageMatch) {
    setError(null);
    setLoadingImage(true);
    setSearchResult(null);
    cards.resetCards();

    try {
      const saved = await getSavedImage(image.image_id);
      setPreview(resolveImageUrl(saved.image_url));
      setOcrResult(saved);
      setView("workspace");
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
    cards.resetCards();

    try {
      const image = await savePendingUpload(searchResult.upload_id);
      setPreview(resolveImageUrl(image.image_url));
      setOcrResult(image);
      setSearchResult(null);
      gallery.clearGallery();
      setView("workspace");
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setSavingUpload(false);
      setLoadingImage(false);
    }
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (file) {
      void uploadImage(file);
    }
  }

  async function openGallery() {
    setError(null);
    setView("gallery");
    await gallery.loadInitialGallery();
  }

  return {
    ...gallery,
    ...cards,
    fileInputRef,
    previewUrl,
    ocrResult,
    searchResult,
    loadingImage,
    savingUpload,
    view,
    error,
    photoFrameStyle,
    showSearchPanel,
    showRightPanel,
    handleFileChange,
    handleSavedImageClick,
    handleSaveUpload,
    openGallery,
    startUpload: () => fileInputRef.current?.click(),
  };
}


function getPhotoFrameStyle(imageSize: OCRResponse | ImageSearchResponse | null): CSSProperties | undefined {
  if (!imageSize) {
    return undefined;
  }
  return {
    aspectRatio: `${imageSize.image_width} / ${imageSize.image_height}`,
    "--image-ratio": `${imageSize.image_width / imageSize.image_height}`,
  } as CSSProperties;
}
