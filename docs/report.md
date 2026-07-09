# IS 365 Practical Assignment — Technical Report

**Project title:** UDSM AI — Student Support Assistant
**Use case:** A self-hosted / hybrid-hosted LLM pipeline answering student questions about
university services (course registration, exams, library, ICT, hostels, fees, academic
calendar, student conduct).

## Student Information

| S/N | Name         | Registration Number |
|-----|--------------|---------------------|
| 1   | HARISON NAFTAL MLAWA     | 2023-04-08077      |
| 2   | SIFA OBEDI KAMENDU  | 2023-04-03883       |
| 3  | WAKURU BISENDO MASENZA     | 2023-04-06785      |
| 4   | SABATO ROBERT NJIGE  | 2023-04-10669       |
| 5  | DOREEN FAUSTINE MSACKI     | 2023-04-08679      |
| 6   | SABATO ROBERT NJIGE  | 2023-04-10669       |

---

## 1. Introduction

Modern AI applications are not a single model call — they are a pipeline of connected
components: an environment, a backend, a model, a frontend, and the logging/testing/error
handling that turns a demo into something closer to a real system. This project implements
that full pipeline for a concrete, useful case: a **University Student Support Assistant**
that answers common questions students ask about UDSM services, grounded in a small retrieved
knowledge base rather than the model's own unguided guesses.

## 2. System Use Case

The assistant, branded **UDSM AI**, follows a fixed system prompt (see
`backend/system_prompt.py`) that instructs it to:
- Prioritise retrieved official documents over general knowledge.
- Never fabricate regulations, deadlines, fees, or contacts.
- Say clearly when it cannot verify an answer, and point the student to the right office.
- Format procedures as numbered steps and comparisons as tables.
- Explain abbreviations on first use (e.g., CoICT = College of Information and Communication
  Technologies).

It covers eight topic areas: course registration, examination rules, library services, ICT
support, hostel application, fee payment, the academic calendar, and student conduct.

## 3. Tools and Technologies Used

| Component | Tool |
|---|---|
| Backend framework | FastAPI + Uvicorn |
| Local development | Python 3.12, `venv` |
| Vector search | ChromaDB (persistent client) |
| Keyword search | BM25 (`rank_bm25`) |
| Fusion strategy | Reciprocal Rank Fusion (RRF) |
| Optional reranker | Cross-encoder (`sentence-transformers`), gated behind `USE_RERANKER` |
| LLM providers | Gemini 2.5 Flash, Groq, or OpenRouter (configurable); `mock` provider for offline dev/testing |
| Frontend | React 18 + Vite, plain CSS with design tokens |
| Voice input | Browser Web Speech API (`SpeechRecognition`) |
| Testing | Pytest + FastAPI `TestClient` |
| Logging | Python `logging` with `RotatingFileHandler` |

## 4. System Architecture

```
User
 │
 ▼
React + Vite frontend (chat, quick-topic search, voice input)
 │  HTTP (JSON)
 ▼
FastAPI backend
 │  ├─ Pydantic validation (rejects empty questions with HTTP 422)
 │  ├─ Session memory (last N turns, resolves "that course" style references)
 │  ▼
Hybrid retriever
 │  ├─ BM25 (keyword search over knowledge-base chunks)
 │  ├─ ChromaDB (vector search; default embedding, with a local TF-IDF fallback
 │  │             if the embedding model can't be downloaded)
 │  └─ Reciprocal Rank Fusion → top-k chunks → optional cross-encoder rerank
 ▼
System prompt + retrieved context + conversation history
 ▼
LLM provider (Gemini 2.5 Flash / Groq / OpenRouter / mock)
 ▼
Generated, grounded response + cited sources
 ▼
Logged (question, answer, provider, latency, source count) → returned to frontend
```

Configuration lives entirely in `backend/config.py`, reading from a single `.env` file, so
switching LLM providers or retrieval parameters never requires touching code.

## 5. Implementation Steps

1. **Environment setup** — Python virtual environment; dependencies pinned in
   `requirements.txt`.
2. **Knowledge base** — eight sample FAQ markdown files (clearly marked as illustrative, not
   official UDSM policy) chunked into ~180-word overlapping segments (`retrieval/ingest.py`).
3. **Hybrid retrieval** — BM25 index built directly from chunk text; ChromaDB collection built
   with an embedding function, fused via Reciprocal Rank Fusion so keyword and semantic
   matches both contribute.
4. **Backend API** — `/health`, `/ask`, `/feedback`, `/admin/reingest`, `/sessions/{id}`
   implemented in FastAPI with full Pydantic validation and typed exception handling.
5. **LLM integration** — one async function per provider (Gemini/Groq/OpenRouter), sharing a
   common retry/timeout wrapper; a `mock` provider lets the whole pipeline run without any
   API key.
6. **Frontend** — React chat interface with a UDSM-branded sidebar of quick questions, a
   conversation search bar, voice input, per-message source citations, and a typing indicator.
7. **Testing** — nine Pytest cases covering health, successful answers, source relevance,
   empty/missing question validation, conversation memory, and feedback validation.
8. **Logging & error handling** — rotating file log for every request; distinct, user-facing
   error messages for backend-unreachable, model/provider failure, and empty-question cases.

## 6. Testing and Results

All nine automated tests pass (`PYTHONPATH=backend pytest tests/ -v`):

- `test_health_ok` — backend reports a healthy knowledge base.
- `test_ask_returns_answer_and_sources` — a normal question returns an answer and cited
  sources.
- `test_ask_finds_relevant_source_for_hostel_question` — retrieval correctly surfaces the
  Hostel Application document for a hostel question.
- `test_ask_rejects_empty_question` / `test_ask_missing_question_field` — both return HTTP 422.
- `test_conversation_memory_persists_within_session` — a session's history is retrievable.
- `test_feedback_endpoint_accepts_valid_rating` / `test_feedback_endpoint_rejects_invalid_rating`.
- `test_reingest_endpoint` — the admin endpoint rebuilds the index successfully.

Manual end-to-end testing confirmed: `/docs` (Swagger UI) loads; `POST /ask` returns a
grounded answer with sources through both the direct backend URL and the Vite dev-server proxy;
an empty question is rejected before it reaches the LLM; `backend/logs/app.log` records each
interaction with timestamp, provider, and latency.

*(Insert screenshots here for submission: venv activation, `pip install` output, Ollama/LLM
provider running, FastAPI startup, `/docs`, `/health`, `/ask` response, frontend chat, test
output, and a log file excerpt.)*

## 7. Challenges Encountered

- **Embedding model availability**: ChromaDB's default embedding function needs to download a
  small model from Hugging Face on first run. In network-restricted environments this download
  can fail. We handled this by detecting the failure and automatically falling back to a
  TF-IDF-based embedding built from the knowledge base itself, so the vector-search half of the
  hybrid retriever always has *something* to fuse with BM25, even fully offline.
- **Balancing keyword vs. semantic retrieval**: BM25 alone struggles with paraphrased
  questions; vector search alone can blur distinct topics together. Reciprocal Rank Fusion
  gave a simple way to combine both without needing to normalize incomparable raw scores.
- **Provider-agnostic LLM calls**: Gemini, Groq, and OpenRouter each have slightly different
  request/response shapes. Wrapping them behind one `generate_answer()` function kept
  `main.py` and the frontend completely provider-agnostic.

## 8. Production Readiness Discussion

This system is a working prototype, not a production deployment. Before real deployment we
would need to address:

- **Persistence**: conversation memory currently lives in a Python dict in RAM and is lost on
  restart; a production system would use Redis or a database, and would need to support
  multiple backend workers sharing that state.
- **Authentication & rate limiting**: currently anyone who can reach the API can call it
  unauthenticated; a real deployment needs student login (or at least API keys) and rate
  limits to control cost and abuse.
- **Secrets management**: API keys are currently read from a local `.env` file; production
  should use a secrets manager rather than a plain file on disk.
- **Observability**: file-based logging is sufficient for a class project; production would
  want structured logs shipped to a central system (e.g., an ELK stack or a hosted logging
  service) plus metrics/alerting on error rates and latency.
- **Knowledge base governance**: the sample FAQ content here is illustrative. A real deployment
  needs a process for keeping retrieved documents accurate and current, and for auditing what
  the assistant is telling students.
- **Embedding quality**: the TF-IDF fallback is a safety net, not a long-term solution; a
  production deployment with reliable internet access should use a proper sentence-embedding
  model or a hosted embeddings API.

## 9. Conclusion

The project demonstrates a complete, working LLM application pipeline: a validated FastAPI
backend, hybrid (BM25 + vector) retrieval fused with RRF, a provider-agnostic LLM client
supporting three hosted models plus an offline mock mode, a React chat frontend with search
and voice input, automated tests, rotating file logging, and typed error handling for every
failure mode listed in the assignment brief. The emphasis throughout was on making every
component swappable and every failure mode explicit and user-visible, in line with the
assignment's goal of understanding the full deployment pipeline rather than building the
"smartest" possible chatbot.

## 10. Appendix: Screenshots and Code Snippets

*(To be completed by the group before submission — see the checklist in Section 6 above and
`README.md` for exactly which screenshots are required.)*

---

## Task 9 — Industry Production Reflection

**1. What are the main components of your deployed LLM system?**
A React/Vite frontend; a FastAPI backend with Pydantic validation; a hybrid retriever
(BM25 + ChromaDB, fused with Reciprocal Rank Fusion, plus an optional cross-encoder
reranker); a provider-agnostic LLM client (Gemini 2.5 Flash / Groq / OpenRouter / mock);
in-memory conversation history; and a rotating file logger.

**2. Why is FastAPI useful in this pipeline?**
It gives automatic request validation via Pydantic (so an empty question never reaches the
LLM), auto-generated interactive documentation at `/docs` for manual testing, native `async`
support for calling external LLM APIs without blocking, and clear, typed exception handling
that maps directly onto HTTP status codes.

**3. What role does your chosen LLM model play?**
It is the generation step: given the system prompt, the retrieved UDSM documents, and recent
conversation history, it produces the final natural-language answer. It does not decide what
counts as "true" — the retrieval layer and system prompt constrain it to the provided context.

**4. What role does the frontend play?**
It is the only interface a student interacts with: it collects the question (by typing or
voice), shows a loading state while waiting, renders the answer together with its cited
sources, and surfaces backend/network errors in plain language rather than a raw stack trace.

**5. What is the difference between running the model locally and using an external API?**
A locally hosted model (e.g., via Ollama) runs entirely on the developer's own machine — no
per-request cost, no internet dependency after the model is downloaded, but limited by local
hardware and generally lower quality than large hosted models. An external API (Gemini, Groq,
OpenRouter) offloads compute to the provider's infrastructure, giving access to larger,
higher-quality models with lower setup effort, at the cost of per-request pricing, an
internet dependency, and sending data to a third party.

**6. What security risks may exist if this system is deployed in an organisation?**
Unauthenticated access to the API; API keys stored in plaintext `.env` files; students'
questions (which may contain personal details) being logged and retained without a clear
retention policy; prompt injection via crafted questions attempting to override the system
prompt; and reliance on a third-party LLM provider that receives the full conversation content.

**7. What improvements would be needed before deploying this system in production?**
Authentication and per-user rate limiting; moving conversation memory to a persistent,
shared store; centralized, access-controlled logging with a defined retention/deletion policy;
input sanitization and monitoring for prompt-injection attempts; replacing the TF-IDF fallback
with a proper embeddings model; and a process for keeping the knowledge base accurate and
current with real, verified UDSM sources.

**8. How would you monitor the system in real-world use?**
Track request volume, latency, and error rate per endpoint (already partially visible in
`app.log`); monitor LLM provider error rates and cost; track the Good/Average/Poor feedback
ratio as a proxy for answer quality over time; and alert on repeated retrieval failures or a
spike in "I couldn't verify that information" responses, which could indicate a knowledge-base
gap.

**9. How would you protect sensitive student information?**
Avoid logging full question text where it may contain identifying information (or encrypt
logs at rest); require authentication so questions are tied to a verified student session
rather than being fully anonymous and unaccountable; set a clear data-retention period for
logs and conversation history; and review whether hosted LLM providers' data-usage policies
are acceptable for handling student data before sending real (non-sample) records to them.

**10. What challenges did you face during implementation?**
See Section 7 above — the main challenges were handling embedding-model availability
gracefully, tuning hybrid retrieval so keyword and semantic search complement rather than
duplicate each other, and keeping the LLM client provider-agnostic despite each hosted API
having a different request/response format.
