"""
Hybrid retrieval: ChromaDB (dense/semantic vector search) + BM25
(sparse/keyword search), combined with Reciprocal Rank Fusion (RRF).

Why hybrid: BM25 is excellent at exact keyword/acronym matches ("GPA",
"NTA level", "hostel fee") which embeddings sometimes blur together;
vector search is better at paraphrased or conceptually-similar questions.
Combining both, rather than picking one, is the standard approach used in
production RAG systems.
"""
from typing import List

try:
    import chromadb
    from chromadb.utils.embedding_functions import EmbeddingFunction
except ImportError:  # pragma: no cover - optional dependency for local development
    chromadb = None
    EmbeddingFunction = object

try:
    from rank_bm25 import BM25Okapi
except ImportError:  # pragma: no cover - optional dependency for local development
    BM25Okapi = None

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
except ImportError:  # pragma: no cover - optional dependency for local development
    TfidfVectorizer = None

try:
    from .. import config
    from ..logging_config import get_logger
    from .ingest import Chunk, load_knowledge_base
    from . import reranker
except ImportError:  # pragma: no cover - supports running backend/main.py directly
    import config
    from logging_config import get_logger
    from retrieval.ingest import Chunk, load_knowledge_base
    from retrieval import reranker

logger = get_logger(__name__)


class _TfidfEmbeddingFunction(EmbeddingFunction):
    """
    Local, dependency-light fallback embedding function.

    ChromaDB's default embedding function downloads a small ONNX model from
    Hugging Face on first use. In environments without that access (locked-down
    networks, offline grading machines, this sandbox), that download fails.
    Rather than let the whole pipeline crash, we fit a TF-IDF vectorizer on the
    knowledge base itself and use that as the vector-search embedding instead.
    It is weaker than a real sentence embedding at catching paraphrases, but
    combined with BM25 keyword search via reciprocal rank fusion it still gives
    reasonable hybrid retrieval, and it needs zero network access.

    For production use with full internet access, prefer letting ChromaDB use
    its default embedding function, or swap in a hosted embeddings API.
    """

    def __init__(self):
        self._vectorizer = TfidfVectorizer(max_features=512, stop_words="english")
        self._fitted = False

    def fit(self, corpus: list[str]) -> None:
        if corpus:
            self._vectorizer.fit(corpus)
            self._fitted = True

    def __call__(self, input):  # noqa: A002 - name required by chromadb's interface
        if not self._fitted:
            # No corpus yet (empty knowledge base) -- return zero vectors.
            return [[0.0] * 512 for _ in input]
        return self._vectorizer.transform(list(input)).toarray().tolist()

    @staticmethod
    def name() -> str:
        return "local_tfidf_fallback"


class HybridRetriever:
    def __init__(self):
        self.chunks: List[Chunk] = []
        self._bm25: BM25Okapi | None = None
        self._tokenized_corpus: List[List[str]] = []
        self._chroma_client = None
        self._collection = None
        self.build()

    def build(self) -> None:
        """(Re)loads the knowledge base and rebuilds both indexes."""
        self.chunks = load_knowledge_base()
        logger.info("Loaded %d knowledge-base chunks.", len(self.chunks))

        # --- BM25 index (pure Python, always available) ---
        self._tokenized_corpus = [c.text.lower().split() for c in self.chunks]
        self._bm25 = BM25Okapi(self._tokenized_corpus) if self._tokenized_corpus and BM25Okapi is not None else None

        # --- ChromaDB index (dense embeddings) ---
        if chromadb is None:
            self._chroma_client = None
            self._collection = None
            logger.warning("ChromaDB is not installed; skipping vector index initialization.")
            return

        self._chroma_client = chromadb.PersistentClient(path=config.CHROMA_PERSIST_DIR)
        for name in (f"{config.CHROMA_COLLECTION_NAME}_default", f"{config.CHROMA_COLLECTION_NAME}_tfidf"):
            try:
                self._chroma_client.delete_collection(name)
            except Exception:
                pass  # collection didn't exist yet

        self._collection = self._add_documents_with_fallback()

    def _add_documents_with_fallback(self):
        """
        Tries ChromaDB's default embedding function first (best quality, needs
        internet on first run to fetch the model). Falls back to a local
        TF-IDF embedding function if that download fails for any reason.
        """
        if not self.chunks:
            return self._chroma_client.create_collection(f"{config.CHROMA_COLLECTION_NAME}_default")

        try:
            collection = self._chroma_client.create_collection(
                f"{config.CHROMA_COLLECTION_NAME}_default"
            )
            collection.add(
                ids=[c.id for c in self.chunks],
                documents=[c.text for c in self.chunks],
                metadatas=[{"source": c.source} for c in self.chunks],
            )
            logger.info("Vector index built using ChromaDB's default embedding model.")
            return collection
        except Exception as exc:
            logger.warning(
                "Default embedding model unavailable (%s). Falling back to local TF-IDF embeddings.",
                exc,
            )
            try:
                self._chroma_client.delete_collection(f"{config.CHROMA_COLLECTION_NAME}_default")
            except Exception:
                pass

        embedding_fn = _TfidfEmbeddingFunction()
        embedding_fn.fit([c.text for c in self.chunks])
        collection = self._chroma_client.create_collection(
            f"{config.CHROMA_COLLECTION_NAME}_tfidf", embedding_function=embedding_fn
        )
        collection.add(
            ids=[c.id for c in self.chunks],
            documents=[c.text for c in self.chunks],
            metadatas=[{"source": c.source} for c in self.chunks],
        )
        logger.info("Vector index built using local TF-IDF fallback embeddings.")
        return collection

    @property
    def chunk_count(self) -> int:
        return len(self.chunks)

    def retrieve(self, query: str, top_k: int = config.TOP_K_FINAL) -> List[dict]:
        """
        Returns up to top_k chunks as dicts: {text, source, score}, ranked
        by fused BM25 + vector relevance (and optionally reranked).
        """
        if not self.chunks:
            return []

        bm25_ranked_ids = self._bm25_rank(query)
        vector_ranked_ids = self._vector_rank(query)

        if not bm25_ranked_ids and not vector_ranked_ids:
            return []

        fused_ids = self._reciprocal_rank_fusion(bm25_ranked_ids, vector_ranked_ids)
        id_to_chunk = {c.id: c for c in self.chunks}
        candidates = [id_to_chunk[cid] for cid, _ in fused_ids if cid in id_to_chunk]

        final = reranker.rerank(query, candidates, top_k=top_k)

        # Attach a simple normalized score for display/citation purposes.
        results = []
        fused_score_map = dict(fused_ids)
        for c in final:
            results.append(
                {
                    "text": c.text,
                    "source": c.source,
                    "score": round(fused_score_map.get(c.id, 0.0), 4),
                }
            )
        return results

    def _bm25_rank(self, query: str) -> List[str]:
        if self._bm25 is None:
            return []
        tokenized_query = query.lower().split()
        scores = self._bm25.get_scores(tokenized_query)
        ranked = sorted(
            range(len(scores)), key=lambda i: scores[i], reverse=True
        )[: config.TOP_K_BM25]
        return [self.chunks[i].id for i in ranked if scores[i] > 0]

    def _vector_rank(self, query: str) -> List[str]:
        if self._collection is None or self._collection.count() == 0:
            return []
        result = self._collection.query(query_texts=[query], n_results=config.TOP_K_VECTOR)
        return result["ids"][0] if result and result["ids"] else []

    @staticmethod
    def _reciprocal_rank_fusion(*ranked_lists: List[str], k: int = 60) -> List[tuple]:
        """
        Standard RRF: score(doc) = sum(1 / (k + rank)) across every list it
        appears in. Documents found by both retrievers naturally rise to
        the top without needing to normalize incomparable raw scores.
        """
        scores: dict = {}
        for ranked_list in ranked_lists:
            for rank, doc_id in enumerate(ranked_list):
                scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank + 1)
        return sorted(scores.items(), key=lambda x: x[1], reverse=True)


# Module-level singleton, built once at import time and reused across requests.
retriever = HybridRetriever()
