"""Central configuration for the World Cup Companion agent backend.

All secrets/endpoints are read from environment variables (loaded from a local
.env file when present). Nothing machine-specific is hardcoded.
"""

import os

from dotenv import load_dotenv

load_dotenv()

# --- AWS Bedrock ---------------------------------------------------------
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")

# Claude Sonnet on Bedrock. Newer Claude models are served via a region-prefixed
# inference profile (e.g. "us.anthropic.claude-3-5-sonnet-20241022-v2:0").
BEDROCK_MODEL_ID = os.getenv(
    "BEDROCK_MODEL_ID", "us.anthropic.claude-3-5-sonnet-20241022-v2:0"
)

# Embeddings run via the HuggingFace Inference API (Bedrock embedding models are
# blocked by org policy). all-MiniLM-L6-v2 -> 384-dimensional vectors.
# BEDROCK_EMBED_MODEL_ID is retained for reference but no longer used.
BEDROCK_EMBED_MODEL_ID = os.getenv("BEDROCK_EMBED_MODEL_ID", "amazon.titan-embed-text-v2:0")
EMBED_DIM = int(os.getenv("EMBED_DIM", "384"))
EMBED_MODEL_NAME = os.getenv("EMBED_MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2")

# --- Pinecone ------------------------------------------------------------
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY", "")
PINECONE_INDEX = os.getenv("PINECONE_INDEX", "worldcup-assistant")
# Serverless spec used when the index has to be created.
PINECONE_CLOUD = os.getenv("PINECONE_CLOUD", "aws")
PINECONE_REGION = os.getenv("PINECONE_REGION", "us-east-1")

# --- Wikipedia -----------------------------------------------------------
# Wikimedia rate-limits requests that use the `wikipedia` library's generic
# shared User-Agent (returns HTTP 429). A descriptive, unique User-Agent with
# contact info is required by their API etiquette policy.
WIKIPEDIA_USER_AGENT = os.getenv(
    "WIKIPEDIA_USER_AGENT",
    "worldcup-agent/1.0 (https://github.com/; worldcup-agent@example.com)",
)

# --- Knowledge base ------------------------------------------------------
# Wikipedia article titles ingested into the vector store. Edit freely.
WIKIPEDIA_TOPICS = [
    "FIFA World Cup",
    "2026 FIFA World Cup",
    "Laws of the Game (association football)",
    "Offside (association football)",
    "Penalty kick (association football)"
]

# How many top documents the retriever returns per query.
TOP_K = int(os.getenv("TOP_K", "4"))

# Chunking parameters for splitting long articles.
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "800"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "120"))

# --- Fridge Chef ----------------------------------------------------------
# Tavily web search for recipe_search (free tier: app.tavily.com).
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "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")
# USDA FoodData Central for nutrition_lookup. DEMO_KEY works out of the box
# with low rate limits; get a free key at fdc.nal.usda.gov/api-key-signup.
USDA_API_KEY = os.getenv("USDA_API_KEY", "DEMO_KEY")

# --- Uploaded-file mini-RAG / document ingestion --------------------------
# Chunking strategy applied before embedding. Swap freely to compare.
#   Text-level (any caller):        fixed | recursive | token | semantic
#   Document-level (ingest_file.py): page | layout | caption
# The upload endpoint falls back to `recursive` for document-level values.
CHUNK_STRATEGY = os.getenv("CHUNK_STRATEGY", "recursive")
# How many chunks to retrieve from the uploaded file for the question.
FILE_TOP_K = int(os.getenv("FILE_TOP_K", "4"))
# `caption` strategy: skip embedded images smaller than this (px) on either
# side — they are almost always logos, bullets, or decorative rules.
CAPTION_MIN_IMAGE_PX = int(os.getenv("CAPTION_MIN_IMAGE_PX", "64"))
