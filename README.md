# DocuMind

A production-style RAG document Q&A service: upload PDFs, ask questions, get grounded answers with source citations.

## Architecture

User → FastAPI (JWT auth) → PostgreSQL + pgvector
                    ↓
         PDF upload → chunk → embed (local MiniLM) → pgvector
                    ↓
         question → embed → cosine search top-5 → Groq Llama → answer + citations

## Stack

- **API:** FastAPI, Pydantic
- **Auth:** JWT (python-jose) + bcrypt
- **Database:** PostgreSQL 16 + pgvector
- **Embeddings:** sentence-transformers `all-MiniLM-L6-v2` (384-dim, runs locally, zero cost)
- **LLM:** Groq `openai/gpt-oss-20b` (free tier)
- **Infra:** Docker Compose

## Design decisions

- **Local embeddings** — no API cost, no data leaves the machine, dimension pinned to model choice.
- **pgvector instead of a separate vector DB** — one database for relational + vector data, transactional consistency, no extra infra.
- **Chunk overlap (150 chars)** — prevents sentences being split across chunk boundaries and losing meaning.
- **User-scoped retrieval** — vector search is filtered by `user_id` so users only ever retrieve from their own documents.
- **Grounded prompt** — the LLM is instructed to answer only from retrieved context and cite `[doc=X chunk=Y]`, refusing when the answer isn't present.

## Run locally

1. Create `.env` with `DATABASE_URL`, `JWT_SECRET`, `JWT_EXPIRY_MINUTES`, `GROQ_API_KEY`
2. `docker compose up -d db`
3. `docker exec -it documind-db psql -U documind -d documind -c "CREATE EXTENSION IF NOT EXISTS vector;"`
4. `pip install -r requirements.txt`
5. `python -c "from app.database import Base, engine; from app import models; Base.metadata.create_all(engine)"`
6. `uvicorn app.main:app --reload`
7. Open `http://127.0.0.1:8000/docs`

## API

- `POST /auth/register` — create user
- `POST /auth/login` — get JWT
- `POST /documents/upload` — upload a PDF (auth required)
- `POST /documents/{id}/process` — extract, chunk, embed, store (temporary; becomes a Celery task on Day 2)
- `POST /documents/ask` — ask a question, get a cited answer (auth required)

## Roadmap

- [ ] Celery + RabbitMQ for async ingestion
- [ ] Full Docker Compose stack (API + worker + broker)
- [ ] GitHub Actions CI
- [ ] Cloud deployment