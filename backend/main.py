"""
FastAPI backend for the UDSM Student Support Assistant.

Endpoints:
  GET  /health            -> liveness + config summary
  POST /ask                -> main RAG endpoint
  POST /feedback           -> Good / Average / Poor rating (Option E bonus)
  POST /admin/reingest      -> rebuild the knowledge-base index
  GET  /sessions/{id}       -> conversation history for a session
"""
import sys
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

try:
    from . import config, memory
    from .logging_config import get_logger
    from .llm_client import generate_answer, LLMConfigError, LLMTimeoutError, LLMProviderError
    from .models import AskRequest, AskResponse, SourceRef, FeedbackRequest, HealthResponse
    from .retrieval.hybrid_retriever import retriever
    from .system_prompt import SYSTEM_PROMPT, build_user_turn
except ImportError:  # pragma: no cover - supports running backend/main.py directly
    import config
    import memory
    from logging_config import get_logger
    from llm_client import generate_answer, LLMConfigError, LLMTimeoutError, LLMProviderError
    from models import AskRequest, AskResponse, SourceRef, FeedbackRequest, HealthResponse
    from retrieval.hybrid_retriever import retriever
    from system_prompt import SYSTEM_PROMPT, build_user_turn

logger = get_logger(__name__)

app = FastAPI(
    title="UDSM Student Support Assistant API",
    description="Backend for a self-hosted / hybrid-hosted LLM support pipeline (IS 365 assignment).",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

FEEDBACK_LOG = Path(config.LOG_DIR) / "feedback.log"


@app.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse(
        status="ok",
        llm_provider=config.LLM_PROVIDER,
        knowledge_base_chunks=retriever.chunk_count,
        reranker_enabled=config.USE_RERANKER,
    )


@app.post("/ask", response_model=AskResponse)
async def ask(payload: AskRequest):
    """
    Main RAG endpoint: retrieve -> (optional rerank) -> prompt -> generate -> log.

    Empty-question handling is done by AskRequest's validator (returns HTTP 422
    automatically). Provider/model failures are caught below and translated
    into clear, specific error responses per the assignment's error-handling
    requirements (Task 7).
    """
    start = time.perf_counter()
    history = memory.get_history(payload.session_id)

    try:
        retrieved = retriever.retrieve(payload.question)
    except Exception as exc:
        logger.error("Retrieval failed for question=%r: %s", payload.question, exc)
        raise HTTPException(status_code=500, detail="Knowledge base retrieval failed. Please try again.")

    user_turn = build_user_turn(payload.question, retrieved, history)

    try:
        answer_text, provider_used = await generate_answer(SYSTEM_PROMPT, user_turn)
    except LLMConfigError as exc:
        logger.error("LLM config error: %s", exc)
        raise HTTPException(status_code=500, detail=f"Server misconfiguration: {exc}")
    except LLMTimeoutError as exc:
        logger.error("LLM timeout for question=%r: %s", payload.question, exc)
        raise HTTPException(status_code=504, detail="The assistant took too long to respond. Please try again.")
    except LLMProviderError as exc:
        logger.error("LLM provider error for question=%r: %s", payload.question, exc)
        raise HTTPException(
            status_code=502,
            detail="The language model is currently unavailable. Please try again shortly.",
        )

    latency_ms = int((time.perf_counter() - start) * 1000)

    memory.add_turn(payload.session_id, payload.question, answer_text)

    logger.info(
        "session=%s | question=%r | provider=%s | latency_ms=%d | sources=%d",
        payload.session_id,
        payload.question,
        provider_used,
        latency_ms,
        len(retrieved),
    )

    sources = [
        SourceRef(title=r["source"], snippet=r["text"][:180] + ("..." if len(r["text"]) > 180 else ""), score=r["score"])
        for r in retrieved
    ]

    return AskResponse(
        answer=answer_text,
        sources=sources,
        session_id=payload.session_id,
        provider=provider_used,
        latency_ms=latency_ms,
    )


@app.post("/feedback")
async def feedback(payload: FeedbackRequest):
    """Bonus Option E: store Good/Average/Poor feedback for each answer."""
    rating = payload.rating.lower()
    if rating not in ("good", "average", "poor"):
        raise HTTPException(status_code=400, detail="rating must be one of: good, average, poor")

    config.LOG_DIR.mkdir(parents=True, exist_ok=True)
    with open(FEEDBACK_LOG, "a", encoding="utf-8") as f:
        f.write(
            f"{time.strftime('%Y-%m-%d %H:%M:%S')} | session={payload.session_id} | "
            f"rating={rating} | question={payload.question!r}\n"
        )
    logger.info("Feedback recorded: session=%s rating=%s", payload.session_id, rating)
    return {"status": "recorded"}


@app.post("/admin/reingest")
async def reingest():
    """Rebuilds the BM25 + ChromaDB indexes from backend/data/knowledge_base/."""
    retriever.build()
    logger.info("Knowledge base re-ingested: %d chunks.", retriever.chunk_count)
    return {"status": "reingested", "chunks": retriever.chunk_count}


@app.get("/sessions/{session_id}")
async def get_session(session_id: str):
    return {"session_id": session_id, "history": memory.get_history(session_id)}
