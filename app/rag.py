import io
from groq import Groq
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer
from sqlalchemy.orm import Session
from app.config import settings
from app import models

embed_model = SentenceTransformer("all-MiniLM-L6-v2")
llm_client = Groq(api_key=settings.groq_api_key)
LLM_MODEL = "openai/gpt-oss-20b"

CHUNK_SIZE = 800
CHUNK_OVERLAP = 150


def extract_text(pdf_bytes: bytes) -> str:
    reader = PdfReader(io.BytesIO(pdf_bytes))
    return "\n".join((p.extract_text() or "") for p in reader.pages).strip()


def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    chunks, start = [], 0
    while start < len(text):
        chunk = text[start:start + size].strip()
        if chunk:
            chunks.append(chunk)
        start += size - overlap
    return chunks


def embed_texts(texts: list[str]) -> list[list[float]]:
    vectors = embed_model.encode(texts, normalize_embeddings=True, batch_size=32)
    return vectors.tolist()


def process_document(document_id: int, pdf_bytes: bytes, db: Session):
    doc = db.query(models.Document).filter(models.Document.id == document_id).first()
    if not doc:
        return
    try:
        text = extract_text(pdf_bytes)
        chunks = chunk_text(text)
        if not chunks:
            doc.status = "failed"
            db.commit()
            return
        vectors = embed_texts(chunks)
        for i, (content, vec) in enumerate(zip(chunks, vectors)):
            db.add(models.Chunk(
                document_id=doc.id,
                chunk_index=i,
                content=content,
                embedding=vec,
            ))
        doc.status = "ready"
        db.commit()
    except Exception as e:
        db.rollback()
        doc.status = "failed"
        db.commit()
        raise e


def answer_question(question: str, user_id: int, db: Session) -> dict:
    q_vec = embed_texts([question])[0]
    results = (
        db.query(models.Chunk)
        .join(models.Document)
        .filter(models.Document.user_id == user_id)
        .order_by(models.Chunk.embedding.cosine_distance(q_vec))
        .limit(5)
        .all()
    )
    if not results:
        return {"answer": "No documents found for this user.", "citations": []}

    context = "\n\n".join(
        f"[doc={c.document_id} chunk={c.chunk_index}] {c.content}" for c in results
    )
    prompt = (
        "Answer the user's question using ONLY the context below. "
        "Cite sources as [doc=X chunk=Y]. If the answer is not in the context, "
        f"say you don't know.\n\nContext:\n{context}\n\nQuestion: {question}"
    )
    resp = llm_client.chat.completions.create(
        model=LLM_MODEL,
        messages=[
            {"role": "system", "content": "You are a precise document assistant."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.1,
        reasoning_effort="low",
    )
    answer = resp.choices[0].message.content
    citations = [{"document_id": c.document_id, "chunk_index": c.chunk_index} for c in results]
    return {"answer": answer, "citations": citations}