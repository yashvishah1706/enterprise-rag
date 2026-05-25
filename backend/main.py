import os
import tempfile
import uuid

from fastapi import FastAPI, Depends, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel

from backend.api.auth import authenticate_user, create_access_token, get_current_user
from backend.db.alloydb import execute_query, get_pool
from backend.ingestion.api_loader import APILoader
from backend.ingestion.audio_loader import AudioLoader
from backend.ingestion.pdf_loader import PDFLoader
from backend.ingestion.url_loader import URLLoader
from backend.rag.embedder import GeminiEmbedder
from backend.rag.pipeline import RAGPipeline

app = FastAPI(title="Enterprise RAG Platform", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

pipeline = RAGPipeline()
embedder = GeminiEmbedder()


# ── Schemas ────────────────────────────────────────────────────────────────────

class QueryRequest(BaseModel):
    question: str

class URLIngestRequest(BaseModel):
    url: str

class APIIngestRequest(BaseModel):
    url: str
    headers: dict = {}


# ── Startup ────────────────────────────────────────────────────────────────────

@app.on_event("startup")
async def startup():
    await get_pool()


# ── Auth ───────────────────────────────────────────────────────────────────────

@app.post("/auth/token")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(status_code=401, detail="Incorrect credentials")
    token = create_access_token({"sub": user["username"]})
    return {"access_token": token, "token_type": "bearer"}


# ── Query ──────────────────────────────────────────────────────────────────────

@app.post("/query")
async def query(req: QueryRequest, user=Depends(get_current_user)):
    return await pipeline.query(req.question, user_id=user["sub"])


# ── Ingestion ──────────────────────────────────────────────────────────────────

@app.post("/ingest/pdf")
async def ingest_pdf(
    file: UploadFile = File(...), user=Depends(get_current_user)
):
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name
    try:
        chunks = PDFLoader().load(tmp_path)
        doc_id = await _store_document(file.filename, "pdf", file.filename, chunks)
        return {"document_id": str(doc_id), "chunks_indexed": len(chunks)}
    finally:
        os.unlink(tmp_path)


@app.post("/ingest/url")
async def ingest_url(req: URLIngestRequest, user=Depends(get_current_user)):
    chunks = await URLLoader().load(req.url)
    doc_id = await _store_document(req.url, "url", req.url, chunks)
    return {"document_id": str(doc_id), "chunks_indexed": len(chunks)}


@app.post("/ingest/audio")
async def ingest_audio(
    file: UploadFile = File(...), user=Depends(get_current_user)
):
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name
    try:
        chunks = await AudioLoader().load(tmp_path)
        doc_id = await _store_document(file.filename, "audio", file.filename, chunks)
        return {"document_id": str(doc_id), "chunks_indexed": len(chunks)}
    finally:
        os.unlink(tmp_path)


@app.post("/ingest/api")
async def ingest_api(req: APIIngestRequest, user=Depends(get_current_user)):
    chunks = await APILoader().load(req.url, headers=req.headers)
    doc_id = await _store_document(req.url, "api", req.url, chunks)
    return {"document_id": str(doc_id), "chunks_indexed": len(chunks)}


# ── Analytics ──────────────────────────────────────────────────────────────────

@app.get("/analytics")
async def analytics(user=Depends(get_current_user)):
    rows = await execute_query(
        """
        SELECT
            COUNT(*)                                            AS total_queries,
            ROUND(AVG(latency_ms))                             AS avg_latency_ms,
            ROUND(SUM(cost_usd)::numeric, 6)                   AS total_cost_usd,
            COUNT(*) FILTER (WHERE safety_passed = false)      AS blocked_queries,
            ROUND(AVG(input_tokens + output_tokens))           AS avg_tokens
        FROM query_logs
        """
    )
    return dict(rows[0])


@app.get("/documents")
async def list_documents(user=Depends(get_current_user)):
    rows = await execute_query(
        "SELECT id, source_type, source_uri, title, created_at FROM documents ORDER BY created_at DESC"
    )
    return [dict(r) for r in rows]


@app.get("/health")
def health():
    return {"status": "ok"}


# ── Helpers ────────────────────────────────────────────────────────────────────

async def _store_document(
    title: str, source_type: str, uri: str, chunks: list
) -> uuid.UUID:
    full_text = " ".join(c["content"] for c in chunks)
    doc_rows = await execute_query(
        "INSERT INTO documents (source_type, source_uri, title, content) VALUES ($1,$2,$3,$4) RETURNING id",
        source_type, uri, title, full_text,
    )
    doc_id = doc_rows[0]["id"]

    texts = [c["content"] for c in chunks]
    embeddings = await embedder.embed_batch(texts)

    for chunk, embedding in zip(chunks, embeddings):
        await execute_query(
            "INSERT INTO chunks (document_id, content, embedding, chunk_index, metadata) VALUES ($1,$2,$3,$4,$5)",
            doc_id, chunk["content"], embedding,
            chunk["chunk_index"], str(chunk.get("metadata", {})),
        )

    return doc_id
