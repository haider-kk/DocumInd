import os
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app import auth, models, schemas
from app.database import get_db
from app.tasks import process_document_task

router = APIRouter(prefix="/documents", tags=["documents"])

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/upload", response_model=schemas.DocumentOut, status_code=201)
async def upload_pdf(
    file: UploadFile = File(...),
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    if file.content_type != "application/pdf":
        raise HTTPException(400, "Only PDF files allowed")
    contents = await file.read()
    if not contents.startswith(b"%PDF"):
        raise HTTPException(400, "File is not a valid PDF")
    stored_name = f"{uuid.uuid4()}.pdf"
    path = os.path.join(UPLOAD_DIR, stored_name)
    with open(path, "wb") as f:
        f.write(contents)
    doc = models.Document(
        user_id=user.id,
        filename=file.filename,
        stored_filename=stored_name,
        status="pending",
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    process_document_task.delay(doc.id)
    return doc

@router.get("/{document_id}/status", response_model=schemas.DocumentOut)
def get_status(
    document_id: int,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(models.Document).filter(models.Document.id == document_id).first()
    if not doc or doc.user_id != user.id:
        raise HTTPException(404, "Document not found")
    return doc

@router.post("/ask", response_model=schemas.AskResponse)
def ask(
    payload: schemas.AskRequest,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    from app import rag
    return rag.answer_question(payload.question, user.id, db)