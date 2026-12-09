import os

from app import models, rag
from app.celery_app import celery_app
from app.database import SessionLocal

UPLOAD_DIR = "uploads"

@celery_app.task(bind=True, max_retries=2, default_retry_delay=10)
def process_document_task(self, document_id: int):
    db = SessionLocal()
    try:
        doc = db.query(models.Document).filter(models.Document.id == document_id).first()
        if not doc:
            return {"status": "not_found"}
        if doc.status == "ready":
            return {"status": "already_ready"}

        path = os.path.join(UPLOAD_DIR, doc.stored_filename)
        if not os.path.exists(path):
            doc.status = "failed"
            db.commit()
            return {"status": "file_missing"}

        with open(path, "rb") as f:
            pdf_bytes = f.read()

        rag.process_document(doc.id, pdf_bytes, db)
        return {"status": "done", "document_id": document_id}

    except Exception as exc:
        db.rollback()
        doc = db.query(models.Document).filter(models.Document.id == document_id).first()
        if doc:
            doc.status = "failed"
            db.commit()
        raise self.retry(exc=exc) from exc
    finally:
        db.close()