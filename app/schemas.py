from datetime import datetime

from pydantic import BaseModel, EmailStr


class UserCreate(BaseModel):
    email: EmailStr
    password: str

class UserOut(BaseModel):
    id: int
    email: EmailStr
    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class DocumentOut(BaseModel):
    id: int
    filename: str
    status: str
    created_at: datetime
    class Config:
        from_attributes = True

class AskRequest(BaseModel):
    question: str

class Citation(BaseModel):
    document_id: int
    chunk_index: int

class AskResponse(BaseModel):
    answer: str
    citations: list[Citation]