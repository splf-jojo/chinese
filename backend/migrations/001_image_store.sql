CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS images (
    id UUID PRIMARY KEY,
    filename TEXT,
    content_type TEXT NOT NULL,
    image_bytes BYTEA NOT NULL,
    image_width INTEGER NOT NULL CHECK (image_width > 0),
    image_height INTEGER NOT NULL CHECK (image_height > 0),
    embedding vector(512) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS ocr_boxes (
    id UUID PRIMARY KEY,
    image_id UUID NOT NULL REFERENCES images(id) ON DELETE CASCADE,
    box_order INTEGER NOT NULL,
    text TEXT NOT NULL,
    confidence DOUBLE PRECISION NOT NULL,
    bbox JSONB NOT NULL,
    polygon JSONB NOT NULL
);

CREATE TABLE IF NOT EXISTS learning_cards (
    id UUID PRIMARY KEY,
    ocr_box_id UUID NOT NULL REFERENCES ocr_boxes(id) ON DELETE CASCADE,
    target_language TEXT NOT NULL,
    model TEXT NOT NULL,
    prompt_version TEXT NOT NULL,
    source_text TEXT NOT NULL,
    card JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_ocr_boxes_image_id_order ON ocr_boxes (image_id, box_order);
CREATE INDEX IF NOT EXISTS idx_images_embedding_cosine ON images USING ivfflat (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS idx_learning_cards_ocr_box_id ON learning_cards (ocr_box_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_learning_cards_unique_version
    ON learning_cards (ocr_box_id, target_language, model, prompt_version);
