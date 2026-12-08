import uuid, os
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from app.database import get_db
from app import models, schemas, auth, rag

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
    return doc

@router.post("/{document_id}/process", response_model=schemas.DocumentOut)
def process(
    document_id: int,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(models.Document).filter(models.Document.id == document_id).first()
    if not doc or doc.user_id != user.id:
        raise HTTPException(404, "Document not found")
    if doc.status == "ready":
        return doc
    path = os.path.join(UPLOAD_DIR, doc.stored_filename)
    if not os.path.exists(path):
        raise HTTPException(404, "File missing on disk")
    with open(path, "rb") as f:
        pdf_bytes = f.read()
    rag.process_document(doc.id, pdf_bytes, db)
    db.refresh(doc)
    return doc

@router.post("/ask", response_model=schemas.AskResponse)
def ask(
    payload: schemas.AskRequest,
    user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    return rag.answer_question(payload.question, user.id, db)