"""Swappable text-chunking strategies for the uploaded-file mini-RAG.

Learning playground: set CHUNK_STRATEGY (env or .env) to one of
    fixed | recursive | token | semantic
re-upload the same file, and compare how the chunk boundaries — and the
retrieved context — change.

  - fixed     : CharacterTextSplitter. Naive, splits on a single separator.
                Watch it cut words/sentences mid-way. The baseline.
  - recursive : RecursiveCharacterTextSplitter. Tries paragraph -> line ->
                sentence -> word boundaries so chunks stay coherent. Workhorse.
  - token     : TokenTextSplitter. Sizes chunks by *tokens*, not characters,
                matching how the model actually counts. Needs `tiktoken`.
  - semantic  : SemanticChunker. Embeds sentences and splits where meaning
                shifts, giving variable-size chunks. Needs
                `langchain-experimental`.
"""

from langchain_text_splitters import (
    CharacterTextSplitter,
    RecursiveCharacterTextSplitter,
    TokenTextSplitter,
)

from config import CHUNK_OVERLAP, CHUNK_SIZE, CHUNK_STRATEGY, EMBED_MODEL_NAME


def get_splitter(strategy: str = CHUNK_STRATEGY):
    """Return a text splitter for the requested strategy.

    All character-based splitters expose `.split_text(str) -> list[str]`, as
    does SemanticChunker, so callers can treat them uniformly.
    """
    strategy = (strategy or "recursive").lower()

    if strategy == "fixed":
        return CharacterTextSplitter(
            chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
        )

    if strategy == "recursive":
        return RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
        )

    if strategy == "token":
        # Sizes are interpreted as token counts here, not characters.
        return TokenTextSplitter(
            chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
        )

    if strategy == "semantic":
        # Imported lazily so the extra dependency is only required when used.
        from langchain_experimental.text_splitter import SemanticChunker
        from langchain_huggingface import HuggingFaceEndpointEmbeddings

        return SemanticChunker(
            HuggingFaceEndpointEmbeddings(model=EMBED_MODEL_NAME)
        )

    raise ValueError(
        f"Unknown CHUNK_STRATEGY '{strategy}'. "
        "Use one of: fixed, recursive, token, semantic."
    )
