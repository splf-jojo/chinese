import type { ImageListResponse, ImageSearchResponse, LearningCard, SavedImageResponse } from "./types";

const API_URL = (import.meta.env.VITE_API_URL ?? "http://localhost:8000").replace(/\/$/, "");

async function parseError(response: Response): Promise<string> {
  try {
    const payload = await response.json();
    if (typeof payload.detail === "string") {
      return payload.detail;
    }
  } catch {
    // Fall through to the status text.
  }
  return response.statusText || "Request failed";
}

export async function searchSimilarImages(image: File): Promise<ImageSearchResponse> {
  const formData = new FormData();
  formData.append("image", image);

  const response = await fetch(`${API_URL}/api/images/search`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    throw new Error(await parseError(response));
  }

  return response.json();
}

export async function getSavedImage(imageId: string): Promise<SavedImageResponse> {
  const response = await fetch(`${API_URL}/api/images/${imageId}`);

  if (!response.ok) {
    throw new Error(await parseError(response));
  }

  return response.json();
}

export async function listImages(offset = 0, limit = 10): Promise<ImageListResponse> {
  const response = await fetch(`${API_URL}/api/images?offset=${offset}&limit=${limit}`);

  if (!response.ok) {
    throw new Error(await parseError(response));
  }

  return response.json();
}

export async function savePendingUpload(uploadId: string): Promise<SavedImageResponse> {
  const response = await fetch(`${API_URL}/api/uploads/${uploadId}/save`, {
    method: "POST",
  });

  if (!response.ok) {
    throw new Error(await parseError(response));
  }

  return response.json();
}

export async function buildCard(imageId: string, boxId: string): Promise<LearningCard> {
  const response = await fetch(`${API_URL}/api/cards`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      image_id: imageId,
      box_id: boxId,
      target_language: "ru",
    }),
  });

  if (!response.ok) {
    throw new Error(await parseError(response));
  }

  return response.json();
}

export function resolveImageUrl(imageUrl: string): string {
  if (imageUrl.startsWith("http://") || imageUrl.startsWith("https://") || imageUrl.startsWith("blob:")) {
    return imageUrl;
  }
  return `${API_URL}${imageUrl.startsWith("/") ? "" : "/"}${imageUrl}`;
}
