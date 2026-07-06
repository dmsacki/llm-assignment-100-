"""
Loads the UDSM FAQ knowledge base (Markdown/plain-text files) from disk and
splits each document into overlapping word-chunks suitable for embedding
and BM25 indexing.
"""
from dataclasses import dataclass
from pathlib import Path
from typing import List

try:
    from .. import config
except ImportError:  # pragma: no cover - supports running backend/main.py directly
    import config


@dataclass
class Chunk:
    id: str
    text: str
    source: str  # document title, used for citations


def _chunk_text(text: str, chunk_size: int, overlap: int) -> List[str]:
    words = text.split()
    if not words:
        return []
    chunks = []
    start = 0
    step = max(chunk_size - overlap, 1)
    while start < len(words):
        piece = words[start : start + chunk_size]
        chunks.append(" ".join(piece))
        if start + chunk_size >= len(words):
            break
        start += step
    return chunks


def load_knowledge_base(kb_dir: Path = config.KNOWLEDGE_BASE_DIR) -> List[Chunk]:
    """
    Reads every .md / .txt file in kb_dir and returns a flat list of Chunks.
    Each file's first '# Heading' line (if present) is used as the source
    title for citations; otherwise the filename is used.
    """
    chunks: List[Chunk] = []
    if not kb_dir.exists():
        return chunks

    for path in sorted(kb_dir.glob("*")):
        if path.suffix.lower() not in (".md", ".txt"):
            continue
        raw = path.read_text(encoding="utf-8").strip()
        if not raw:
            continue

        lines = raw.splitlines()
        title = path.stem.replace("_", " ").title()
        if lines and lines[0].startswith("#"):
            title = lines[0].lstrip("#").strip()

        pieces = _chunk_text(raw, config.CHUNK_SIZE_WORDS, config.CHUNK_OVERLAP_WORDS)
        for i, piece in enumerate(pieces):
            chunks.append(Chunk(id=f"{path.stem}-{i}", text=piece, source=title))

    return chunks
