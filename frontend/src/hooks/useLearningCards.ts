import { useRef, useState, type Dispatch, type SetStateAction } from "react";

import { buildCard } from "../api";
import type { LearningCard, OCRBox, OCRResponse } from "../types";
import { errorMessage } from "../utils/errorMessage";


type ResetOptions = {
  clearCache?: boolean;
};


export function useLearningCards(
  ocrResult: OCRResponse | null,
  setError: Dispatch<SetStateAction<string | null>>,
) {
  const latestCardRequest = useRef<string | null>(null);
  const [selectedBoxId, setSelectedBoxId] = useState<string | null>(null);
  const [activeCard, setActiveCard] = useState<LearningCard | null>(null);
  const [cardCache, setCardCache] = useState<Record<string, LearningCard>>({});
  const [loadingBoxId, setLoadingBoxId] = useState<string | null>(null);

  const selectedBox = ocrResult?.boxes.find((box) => box.id === selectedBoxId) ?? null;

  function resetCards(options: ResetOptions = {}) {
    latestCardRequest.current = null;
    setSelectedBoxId(null);
    setActiveCard(null);
    setLoadingBoxId(null);
    if (options.clearCache) {
      setCardCache({});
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

  return {
    selectedBox,
    selectedBoxId,
    activeCard,
    loadingBoxId,
    resetCards,
    handleBoxClick,
  };
}
