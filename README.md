# UDSM AI — Student Support Assistant

A full-stack, self-hosted RAG (Retrieval-Augmented Generation) pipeline built for the
IS 365 practical assignment: *Full-Stack Pipeline for Deploying a Self-Hosted LLM Application*.

```
React + Vite  ──►  FastAPI  ──►  Hybrid Retrieval (ChromaDB + BM25)  ──►  LLM
(Chat + Search        │              │                                (Gemini 2.5 Flash /
 + Voice input)   Query preprocessing,                                 Groq / OpenRouter)
                  memory, logging          Optional cross-encoder reranker
```

## Project structure

```
student-support-llm/
├── backend/
│   ├── main.py                 FastAPI app (routes)
│   ├── config.py                All settings, read from .env
│   ├── system_prompt.py         UDSM AI persona prompt
│   ├── llm_client.py            Gemini / Groq / OpenRouter / mock providers
│   ├── memory.py                Per-session conversation history
│   ├── models.py                Pydantic request/response schemas
│   ├── logging_config.py        Rotating file logger
│   ├── retrieval/
│   │   ├── ingest.py             Loads + chunks the knowledge base
│   │   ├── hybrid_retriever.py   BM25 + ChromaDB, fused with RRF
│   │   └── reranker.py           Optional cross-encoder reranker
│   ├── data/knowledge_base/     Sample UDSM FAQ markdown files
│   └── logs/                    app.log, feedback.log (created at runtime)
├── frontend/                    React + Vite chat UI (search + voice input)
├── tests/test_api.py            Pytest API test script
├── docs/report.md               Technical report (fill in screenshots)
├── requirements.txt
└── .env.example
```

## 1. Backend setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r ../requirements.txt

copy .env.example .env
# Edit .env: set LLM_PROVIDER=gemini|groq|openrouter and the matching API key,
# or leave LLM_PROVIDER=mock to run everything offline with a clearly-labelled
# placeholder response (useful for development and testing).

cd ..
uvicorn backend.main:app --reload --port 8000
```
```Set-Location -LiteralPath 'C:\Users\DOREEN\Desktop\student-support-llm (100)\student-support-llm'
. .venv\Scripts\Activate.ps1
uvicorn backend.main:app --reload --port 8000
```

Visit **http://localhost:8000/docs** for the interactive Swagger UI, and
**http://localhost:8000/health** to confirm the knowledge base loaded correctly.

> **Note on the vector index:** ChromaDB's default embedding model is downloaded
> from Hugging Face the first time you run the app. If that download isn't
> possible in your environment (offline machine, restricted network), the
> retriever automatically falls back to a local TF-IDF embedding it builds
> from your own knowledge base — no internet required, at some cost to
> semantic-match quality. You'll see which one was used in `backend/logs/app.log`.

## 2. Frontend setup

```bash
cd frontend
npm install
npm run dev
```

Visit **http://localhost:5173**. In development, Vite proxies `/api/*` requests
to the backend at `http://localhost:8000` (see `vite.config.js`), so both
servers just need to be running side by side.

For a production build: `npm run build` (outputs to `frontend/dist/`), then
serve `dist/` with any static host and point `VITE_API_BASE` at your deployed
backend URL.

## 3. Running the tests (Task 5)

```bash
# from the project root
pip install pytest
PYTHONPATH=backend pytest tests/ -v
```

Tests use `LLM_PROVIDER=mock` implicitly (the default with no `.env`), so they
run fully offline and don't require a real API key.

## 4. Adding to the knowledge base

Drop additional `.md` or `.txt` files into `backend/data/knowledge_base/`, then
either restart the backend or call:

```bash
curl -X POST http://localhost:8000/admin/reingest
```

## 5. Error handling (Task 7)

| Situation | Where it's handled | Behaviour |
|---|---|---|
| Backend not running | `frontend/src/api.js` | Chat shows "Can't reach the assistant's server..." |
| Model/provider not running or misconfigured | `backend/main.py` + `llm_client.py` | HTTP 500/502/504 with a clear message, logged |
| Empty question | `backend/models.py` (Pydantic validator) | HTTP 422; frontend also disables Send until text is typed |
| Slow response | `frontend/src/components/MessageBubble.jsx` | Animated "typing" indicator while awaiting the response |

## 6. Logging (Task 8)

Every `/ask` call logs the session id, question, provider used, latency, and
number of sources retrieved to `backend/logs/app.log` (rotating, 3 backups,
1 MB each). Errors are logged with full detail. Feedback ratings (bonus
Option E) go to `backend/logs/feedback.log`.

## 7. Bonus features already included

- **Option B — Simple RAG / hybrid retrieval**: BM25 + ChromaDB fused with
  Reciprocal Rank Fusion, with an optional cross-encoder reranker
  (`USE_RERANKER=true` in `.env`).
- **Option E — Response evaluation**: Good / Average / Poor buttons under
  every answer, saved to `backend/logs/feedback.log`.

Not yet implemented (left as natural next steps): Option A (upload-your-own-file
Q&A), Option C (Docker), Option D (authentication).

## 8. Configuring a real LLM provider

Set one block in `backend/.env`:

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=your-key-here
GEMINI_MODEL=gemini-2.5-flash
```

or `LLM_PROVIDER=groq` / `LLM_PROVIDER=openrouter` with their respective keys.
See `.env.example` for all options.

## Disclaimer

The knowledge base included in `backend/data/knowledge_base/` is **sample,
illustrative FAQ content written for this class project**, not verified
official UDSM policy. See `backend/data/knowledge_base/_README.md`.
