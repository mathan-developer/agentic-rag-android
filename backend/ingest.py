"""Build the knowledge base: Wikipedia -> chunks -> HF embeddings -> Pinecone.

Run this once (and again whenever WIKIPEDIA_TOPICS changes):

    python ingest.py
"""

import time

import wikipedia
from langchain_huggingface import HuggingFaceEndpointEmbeddings
from langchain_community.document_loaders import WikipediaLoader
from langchain_pinecone import PineconeVectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pinecone import Pinecone, ServerlessSpec

from config import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    EMBED_DIM,
    EMBED_MODEL_NAME,
    PINECONE_API_KEY,
    PINECONE_CLOUD,
    PINECONE_INDEX,
    PINECONE_REGION,
    WIKIPEDIA_TOPICS,
    WIKIPEDIA_USER_AGENT,
)

wikipedia.set_user_agent(WIKIPEDIA_USER_AGENT)


def load_documents():
    """Pull each Wikipedia topic and tag the source for citations."""
    docs = []
    for topic in WIKIPEDIA_TOPICS:
        loaded = WikipediaLoader(query=topic, load_max_docs=1).load()
        for d in loaded:
            d.metadata["source"] = d.metadata.get("title", topic)
        docs.extend(loaded)
        print(f"  loaded: {topic} ({len(loaded)} doc)")
    return docs


def ensure_index():
    """Create the Pinecone index if needed, recreating it on a dimension change."""
    if not PINECONE_API_KEY:
        raise RuntimeError("PINECONE_API_KEY is not set (check your .env).")

    pc = Pinecone(api_key=PINECONE_API_KEY)
    existing = [idx["name"] for idx in pc.list_indexes()]

    if PINECONE_INDEX in existing:
        current_dim = pc.describe_index(PINECONE_INDEX).dimension
        if current_dim == EMBED_DIM:
            print(f"Pinecone index '{PINECONE_INDEX}' already exists (dim={EMBED_DIM}).")
            return
        # Dimension changed (e.g. switched embedding models) -> recreate.
        print(
            f"Recreating index '{PINECONE_INDEX}': dim {current_dim} -> {EMBED_DIM}..."
        )
        pc.delete_index(PINECONE_INDEX)
        while PINECONE_INDEX in [idx["name"] for idx in pc.list_indexes()]:
            time.sleep(1)
    else:
        print(f"Creating Pinecone index '{PINECONE_INDEX}' (dim={EMBED_DIM})...")

    pc.create_index(
        name=PINECONE_INDEX,
        dimension=EMBED_DIM,
        metric="cosine",
        spec=ServerlessSpec(cloud=PINECONE_CLOUD, region=PINECONE_REGION),
    )
    # Wait for the index to be ready before writing to it.
    while not pc.describe_index(PINECONE_INDEX).status["ready"]:
        time.sleep(1)


def main():
    print("Loading Wikipedia documents...")
    docs = load_documents()

    print("Splitting into chunks...")
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
    )
    chunks = splitter.split_documents(docs)
    print(f"  {len(chunks)} chunks")

    ensure_index()

    print("Embedding with HuggingFace Inference API and upserting to Pinecone...")
    embeddings = HuggingFaceEndpointEmbeddings(model=EMBED_MODEL_NAME)
    PineconeVectorStore.from_documents(
        documents=chunks,
        embedding=embeddings,
        index_name=PINECONE_INDEX,
    )
    print("Done. Knowledge base is ready.")


if __name__ == "__main__":
    main()
