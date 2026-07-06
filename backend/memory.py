"""
Lightweight in-process conversation memory.

Keyed by session_id, keeps the last N question/answer turns so the LLM can
resolve references like "that course" or "the first option". This is
intentionally simple (a dict in RAM) -- fine for a class project / single
backend instance. For a real production deployment this would move to
Redis or a database so memory survives restarts and works across multiple
backend workers (see docs/report.md, Production Readiness section).
"""
from collections import defaultdict, deque
from typing import Deque, Dict, List

try:
    from . import config
except ImportError:  # pragma: no cover - supports running backend/main.py directly
    import config

_store: Dict[str, Deque[dict]] = defaultdict(lambda: deque(maxlen=config.MAX_HISTORY_TURNS))


def get_history(session_id: str) -> List[dict]:
    return list(_store[session_id])


def add_turn(session_id: str, question: str, answer: str) -> None:
    _store[session_id].append({"question": question, "answer": answer})


def clear_session(session_id: str) -> None:
    _store.pop(session_id, None)
