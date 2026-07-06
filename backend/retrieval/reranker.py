"""
Optional cross-encoder reranker.

Enabled via USE_RERANKER=true in .env. Downloads a small cross-encoder
model on first use (requires internet the first time; cached afterwards).
If the model can't be loaded for any reason (offline environment, no
sentence-transformers installed, etc.) we log a warning and fall back to
the hybrid retriever's own ranking -- reranking is a quality boost, not a
hard dependency, matching the assignment's "optional but recommended" note.
"""
from typing import List

try:
    from .. import config
    from ..logging_config import get_logger
    from .ingest import Chunk
except ImportError:  # pragma: no cover - supports running backend/main.py directly
    import config
    from logging_config import get_logger
    from retrieval.ingest import Chunk

logger = get_logger(__name__)

_model = None
_load_attempted = False


def _get_model():
    global _model, _load_attempted
    if _load_attempted:
        return _model
    _load_attempted = True
    try:
        from sentence_transformers import CrossEncoder

        _model = CrossEncoder(config.RERANKER_MODEL)
        logger.info("Reranker model '%s' loaded.", config.RERANKER_MODEL)
    except Exception as exc:  # pragma: no cover - environment dependent
        logger.warning("Could not load reranker model (%s); continuing without reranking.", exc)
        _model = None
    return _model


def rerank(query: str, candidates: List[Chunk], top_k: int) -> List[Chunk]:
    if not config.USE_RERANKER or not candidates:
        return candidates[:top_k]

    model = _get_model()
    if model is None:
        return candidates[:top_k]

    pairs = [(query, c.text) for c in candidates]
    scores = model.predict(pairs)
    ranked = [c for _, c in sorted(zip(scores, candidates), key=lambda x: x[0], reverse=True)]
    return ranked[:top_k]
