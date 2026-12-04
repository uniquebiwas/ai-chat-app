import os
import uuid
from pathlib import Path
import fitz
from docx import Document as DocxDocument
from openpyxl import load_workbook
from pptx import Presentation
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.core.security import require_owner
from app.db.session import get_db
from app.models.entities import Document, DocumentChunk
from app.schemas import DocumentOut
from app.services.tika_service import extract_with_tika
from app.services.document_service import clean_text, chunk_text
from app.services.embedding_service import EmbeddingService

router = APIRouter(prefix="/documents", tags=["documents"])
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".doc", ".txt", ".md", ".html", ".csv", ".pptx", ".xlsx"}

def fallback_extract(path: Path, content_type: str) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        with fitz.open(path) as pdf:
            return "\n".join(page.get_text() for page in pdf)
    if suffix == ".docx":
        return "\n".join(p.text for p in DocxDocument(path).paragraphs)
    if suffix == ".xlsx":
        workbook = load_workbook(path, data_only=True, read_only=True)
        return "\n".join(
            "\t".join("" if value is None else str(value) for value in row)
            for sheet in workbook.worksheets for row in sheet.iter_rows(values_only=True)
        )
    if suffix == ".pptx":
        presentation = Presentation(path)
        return "\n".join(shape.text for slide in presentation.slides for shape in slide.shapes if hasattr(shape, "text"))
    if suffix in {".txt", ".md", ".csv", ".html"}:
        return path.read_text(encoding="utf-8", errors="replace")
    raise ValueError(f"Unsupported file format: {suffix}")

async def index_document(db: AsyncSession, document: Document, path: Path):
    text = ""
    method = "fallback"
    try:
        text = await extract_with_tika(path.read_bytes(), document.filename, document.content_type)
        method = "tika"
    except Exception:
        try:
            text = fallback_extract(path, document.content_type)
        except Exception as exc:
            document.status = "failed"
            document.error = f"Document extraction failed: {exc}"
            await db.commit()
            return
    text = clean_text(text)
    if not text:
        document.status = "failed"
        document.error = "No readable text was extracted"
        await db.commit()
        return
    await db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document.id))
    chunks = chunk_text(text, settings.chunk_size, settings.chunk_overlap)
    embedder = EmbeddingService()
    try:
        for index, chunk in enumerate(chunks):
            db.add(DocumentChunk(
                document_id=document.id,
                chunk_index=index,
                content=chunk,
                embedding=await embedder.embed(chunk),
            ))
        document.status = "indexed"
        document.extraction_method = method
        document.error = None
        await db.commit()
    except Exception as exc:
        await db.rollback()
        document.status = "failed"
        document.error = str(exc)
        await db.commit()

@router.post("/upload", response_model=DocumentOut, dependencies=[Depends(require_owner)])
async def upload(file: UploadFile = File(...), db: AsyncSession = Depends(get_db)):
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"Unsupported file format: {suffix or 'unknown'}")
    content = await file.read(settings.max_upload_size_mb * 1024 * 1024 + 1)
    if len(content) > settings.max_upload_size_mb * 1024 * 1024:
        raise HTTPException(413, "Upload exceeds the configured maximum size")
    upload_dir = Path(settings.upload_directory)
    upload_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"{uuid.uuid4().hex}{suffix}"
    path = upload_dir / safe_name
    path.write_bytes(content)
    document = Document(
        filename=Path(file.filename).name,
        stored_filename=safe_name,
        content_type=file.content_type or "application/octet-stream",
        size_bytes=len(content),
        status="processing",
    )
    db.add(document)
    await db.commit()
    await db.refresh(document)
    await index_document(db, document, path)
    await db.refresh(document)
    return document

@router.get("", response_model=list[DocumentOut], dependencies=[Depends(require_owner)])
async def list_documents(db: AsyncSession = Depends(get_db)):
    rows = await db.execute(select(Document).order_by(Document.created_at.desc()))
    return rows.scalars().all()

@router.get("/{document_id}", response_model=DocumentOut, dependencies=[Depends(require_owner)])
async def get_document(document_id: int, db: AsyncSession = Depends(get_db)):
    document = await db.get(Document, document_id)
    if not document:
        raise HTTPException(404, "Document not found")
    return document

@router.post("/{document_id}/reindex", response_model=DocumentOut, dependencies=[Depends(require_owner)])
async def reindex(document_id: int, db: AsyncSession = Depends(get_db)):
    document = await db.get(Document, document_id)
    if not document:
        raise HTTPException(404, "Document not found")
    path = Path(settings.upload_directory) / document.stored_filename
    if not path.exists():
        document.status = "failed"
        document.error = "Stored file is missing"
        await db.commit()
        await db.refresh(document)
        return document
    await index_document(db, document, path)
    await db.refresh(document)
    return document

@router.delete("/{document_id}", dependencies=[Depends(require_owner)])
async def delete_document(document_id: int, db: AsyncSession = Depends(get_db)):
    document = await db.get(Document, document_id)
    if not document:
        raise HTTPException(404, "Document not found")
    path = Path(settings.upload_directory) / document.stored_filename
    if path.exists():
        path.unlink()
    await db.delete(document)
    await db.commit()
    return {"deleted": True}
