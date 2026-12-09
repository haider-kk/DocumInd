from fastapi import FastAPI

from app.routers import auth as auth_router
from app.routers import documents as docs_router

app = FastAPI(title="DocuMind", version="0.1.0")

app.include_router(auth_router.router)
app.include_router(docs_router.router)

@app.get("/health")
def health():
    return {"status": "ok"}