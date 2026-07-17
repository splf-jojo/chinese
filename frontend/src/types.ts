export type BoundingBox = {
  x: number;
  y: number;
  width: number;
  height: number;
};

export type OCRBox = {
  id: string;
  text: string;
  confidence: number;
  bbox: BoundingBox;
  polygon: number[][];
};

export type OCRResponse = {
  image_id: string;
  image_width: number;
  image_height: number;
  boxes: OCRBox[];
};

export type SavedImageResponse = OCRResponse & {
  image_url: string;
  filename?: string | null;
  content_type?: string | null;
};

export type ImageMatch = {
  image_id: string;
  image_url: string;
  filename?: string | null;
  image_width: number;
  image_height: number;
  similarity: number;
};

export type ImageSearchResponse = {
  upload_id: string;
  image_width: number;
  image_height: number;
  matches: ImageMatch[];
};

export type GalleryImage = {
  image_id: string;
  image_url: string;
  filename?: string | null;
  image_width: number;
  image_height: number;
  created_at: string;
};

export type ImageListResponse = {
  images: GalleryImage[];
  limit: number;
  offset: number;
  has_more: boolean;
};

export type AppView = "workspace" | "gallery";

export type CharacterItem = {
  hanzi: string;
  pinyin: string;
  meaning: string;
};

export type ExampleSentence = {
  hanzi: string;
  pinyin: string;
  translation: string;
};

export type LearningCard = {
  box_id: string;
  source_text: string;
  title: string;
  translation: string;
  pinyin: string;
  characters: CharacterItem[];
  explanation: string;
  examples: ExampleSentence[];
};
