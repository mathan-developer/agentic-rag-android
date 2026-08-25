"""Swappable chunking strategies for PDFs and plain text.

Learning playground: set CHUNK_STRATEGY (env or .env), re-ingest the same
file, and compare how the chunk boundaries — and the retrieved context —
change.

Text-level strategies (work on any plain string; used by the upload
endpoint's mini-RAG and, per page, by ingest_file.py):

  - fixed     : CharacterTextSplitter. Naive, splits on a single separator.
                Watch it cut words/sentences mid-way. The baseline.
  - recursive : RecursiveCharacterTextSplitter. Tries paragraph -> line ->
                sentence -> word boundaries so chunks stay coherent. Workhorse.
  - token     : TokenTextSplitter. Sizes chunks by *tokens*, not characters,
                matching how the model actually counts. Needs `tiktoken`.
  - semantic  : SemanticChunker. Embeds sentences and splits where meaning
                shifts, giving variable-size chunks. Needs
                `langchain-experimental`.

Document-level strategies (need PDF structure; used by ingest_file.py via
`iter_pdf_chunks`):

  - page      : recursive split *within* each page, so every chunk carries a
                page number for citations and never straddles a page break.
  - layout    : PyMuPDF4LLM extracts markdown (headings, tables preserved),
                then chunks follow the heading structure instead of blind
                character counts. Best for long, well-structured PDFs.
  - caption   : everything `page` does, plus embedded images and scanned
                (text-less) pages are described/transcribed by Claude vision
                on Bedrock and indexed as extra chunks — so questions about a
                figure or a scanned page can actually retrieve it.
"""

from langchain_core.documents import Document
from langchain_text_splitters import (
    CharacterTextSplitter,
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
    TokenTextSplitter,
)

from config import (
    AWS_REGION,
    BEDROCK_MODEL_ID,
    CAPTION_MIN_IMAGE_PX,
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    CHUNK_STRATEGY,
    EMBED_MODEL_NAME,
)

TEXT_STRATEGIES = {"fixed", "recursive", "token", "semantic"}
DOCUMENT_STRATEGIES = {"page", "layout", "caption"}


def get_splitter(strategy: str = CHUNK_STRATEGY):
    """Return a text splitter for the requested strategy.

    All character-based splitters expose `.split_text(str) -> list[str]`, as
    does SemanticChunker, so callers can treat them uniformly.

    Document-level strategies (page/layout/caption) need PDF structure that a
    plain string no longer has, so text-only callers (the upload endpoint)
    fall back to `recursive` here rather than erroring out.
    """
    strategy = (strategy or "recursive").lower()

    if strategy in DOCUMENT_STRATEGIES:
        strategy = "recursive"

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
        "Use one of: fixed, recursive, token, semantic, page, layout, caption."
    )


# --- Document-level strategies (PDF) --------------------------------------

IMAGE_CAPTION_PROMPT = (
    "This image is a figure from a document. Describe it in detail so the "
    "description can stand in for the image in a search index: what it shows, "
    "any text/labels/numbers visible, and what it conveys. Plain text only."
)

PAGE_TRANSCRIBE_PROMPT = (
    "This is a page from a scanned document. Transcribe ALL visible text "
    "faithfully. If it contains figures or tables, describe them briefly in "
    "place. Plain text only."
)

_caption_llm = None


def _get_caption_llm():
    """Lazy singleton so Bedrock is only touched by the `caption` strategy."""
    global _caption_llm
    if _caption_llm is None:
        from langchain_aws import ChatBedrockConverse

        _caption_llm = ChatBedrockConverse(
            model=BEDROCK_MODEL_ID, region_name=AWS_REGION, temperature=0
        )
    return _caption_llm


def _caption_png(png_bytes: bytes, prompt: str) -> str:
    import base64

    from langchain_core.messages import HumanMessage

    message = HumanMessage(
        content=[
            {"type": "text", "text": prompt},
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/png",
                    "data": base64.b64encode(png_bytes).decode(),
                },
            },
        ]
    )
    result = _get_caption_llm().invoke([message])
    content = result.content
    if isinstance(content, list):
        content = "".join(
            block.get("text", "") if isinstance(block, dict) else str(block)
            for block in content
        )
    return (content or "").strip()


def _image_xref_to_png(doc, xref: int):
    """Render an embedded image to PNG bytes, or None if below the size floor.

    Going through a Pixmap (instead of doc.extract_image) normalizes exotic
    colorspaces/formats (CMYK, JPX...) into plain RGB PNG that Claude accepts.
    """
    import pymupdf

    pix = pymupdf.Pixmap(doc, xref)
    if pix.width < CAPTION_MIN_IMAGE_PX or pix.height < CAPTION_MIN_IMAGE_PX:
        return None
    if pix.n - pix.alpha > 3:  # CMYK etc. -> RGB
        pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
    return pix.tobytes("png")


def _page_text_chunks(page_text: str, source: str, page_no: int, strategy: str):
    """Split one page's text, tagging every chunk with its page number."""
    splitter = get_splitter(strategy if strategy in TEXT_STRATEGIES else "recursive")
    for text in splitter.split_text(page_text):
        if text.strip():
            yield Document(
                page_content=text,
                metadata={"source": source, "page": page_no, "kind": "text"},
            )


def _iter_layout_chunks(doc, source: str):
    """`layout`: markdown extraction -> split on headings -> size-cap sections."""
    import pymupdf4llm

    header_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=[("#", "h1"), ("##", "h2"), ("###", "h3")],
        strip_headers=False,
    )
    size_splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
    )

    pages = pymupdf4llm.to_markdown(doc, page_chunks=True)
    for page in pages:
        page_no = page["metadata"]["page_number"]
        for section in header_splitter.split_text(page["text"]):
            heading = " > ".join(
                section.metadata[key]
                for key in ("h1", "h2", "h3")
                if key in section.metadata
            )
            for text in size_splitter.split_text(section.page_content):
                if text.strip():
                    yield Document(
                        page_content=text,
                        metadata={
                            "source": source,
                            "page": page_no,
                            "kind": "text",
                            "section": heading,
                        },
                    )


def _iter_caption_chunks(doc, page, source: str, page_no: int, seen_xrefs: set):
    """Extra chunks for the `caption` strategy: figure captions, and a full
    vision transcription for pages with no extractable text."""
    import pymupdf

    if not page.get_text().strip():
        # Scanned/image-only page: render it and let Claude transcribe.
        png = page.get_pixmap(matrix=pymupdf.Matrix(2, 2)).tobytes("png")
        try:
            transcript = _caption_png(png, PAGE_TRANSCRIBE_PROMPT)
        except Exception as exc:
            print(f"  [caption] page {page_no} transcription failed: {exc}")
            return
        if transcript:
            yield Document(
                page_content=transcript,
                metadata={"source": source, "page": page_no, "kind": "page_caption"},
            )
        return

    for image_info in page.get_images(full=True):
        xref = image_info[0]
        if xref in seen_xrefs:  # same image reused on several pages
            continue
        seen_xrefs.add(xref)
        try:
            png = _image_xref_to_png(doc, xref)
            if png is None:
                continue
            caption = _caption_png(png, IMAGE_CAPTION_PROMPT)
        except Exception as exc:
            print(f"  [caption] image xref={xref} p{page_no} failed: {exc}")
            continue
        if caption:
            yield Document(
                page_content=f"[Figure on page {page_no}] {caption}",
                metadata={"source": source, "page": page_no, "kind": "image_caption"},
            )


def iter_pdf_chunks(doc, source: str, strategy: str = CHUNK_STRATEGY):
    """Yield metadata-rich Document chunks from an open PyMuPDF document.

    Streams page-by-page (except `layout`, whose markdown extraction is done
    by PyMuPDF4LLM up front) so large PDFs never need their full text in
    memory at once. Text-level strategies are applied per page, so even
    `fixed`/`token` chunks keep page numbers when ingested this way.
    """
    strategy = (strategy or "recursive").lower()
    if strategy not in TEXT_STRATEGIES | DOCUMENT_STRATEGIES:
        raise ValueError(f"Unknown strategy '{strategy}'.")

    if strategy == "layout":
        yield from _iter_layout_chunks(doc, source)
        return

    seen_xrefs: set = set()
    for page_index, page in enumerate(doc):
        page_no = page_index + 1
        yield from _page_text_chunks(page.get_text(), source, page_no, strategy)
        if strategy == "caption":
            yield from _iter_caption_chunks(doc, page, source, page_no, seen_xrefs)
