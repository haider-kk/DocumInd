
markdown
# DocuMind

A production-style RAG (Retrieval-Augmented Generation) document Q&A service. Upload PDFs, ask questions, and get grounded answers with source citations.

## Architecture

```text
User → FastAPI (JWT auth) → PostgreSQL + pgvector
           ↓
      PDF upload → chunk → embed (local MiniLM) → pgvector
           ↓
      RabbitMQ → Celery Worker
           ↓
      question → embed → cosine search top-5 → Groq LLM → answer + citations
Stack
API: FastAPI, Pydantic

Auth: JWT (python-jose) + bcrypt

Database: PostgreSQL 16 + pgvector

Embeddings: sentence-transformers all-MiniLM-L6-v2 (384-dim, runs locally, zero API cost)

LLM: Groq openai/gpt-oss-20b (free tier)

Async Queue: RabbitMQ + Celery

Infra: Docker Compose

CI: GitHub Actions (Ruff linting + Pytest)

Key Design Decisions
Async Ingestion: The /upload endpoint returns in milliseconds. Heavy PDF parsing and embedding runs in a background Celery worker, keeping the API non-blocking.

Local Embeddings: Used sentence-transformers for zero API cost and data privacy. The dimension (384) is pinned to the model choice.

pgvector: Combined relational data and vector similarity search in a single Postgres database, eliminating the need for a separate vector DB.

User-scoped Retrieval: Vector search is filtered by user_id to ensure users can only retrieve chunks from their own documents.

Grounded Prompt: The LLM is instructed to answer only from the retrieved context and cite [doc=X chunk=Y], refusing to answer if the information isn't present.

Run Locally (One Command)
Clone the repository and navigate to the folder.

Create a .env file in the root directory:

env
JWT_SECRET=any-random-string-here
GROQ_API_KEY=your-groq-api-key
Build and start the entire stack (API, Worker, Postgres, RabbitMQ, Redis):

bash
docker compose up -d --build
Enable the vector extension in the database (first time only):

bash
docker exec -it documind-db psql -U documind -d documind -c "CREATE EXTENSION IF NOT EXISTS vector;"
Open the interactive Swagger UI: http://localhost:8000/docs

API Endpoints
Method	Path	Auth	Description
POST	/auth/register	No	Create a new user
POST	/auth/login	No	Get a JWT access token
POST	/documents/upload	Yes	Upload a PDF (queues background processing)
GET	/documents/{id}/status	Yes	Poll the processing status (pending / ready)
POST	/documents/ask	Yes	Ask a question, get a grounded answer with citations
