
from fastapi import APIRouter, UploadFile, File, HTTPException
from pathlib import Path
from uuid import uuid4

from app.services.ingestion.pdf_parser import extract_pdf_content
from app.services.ingestion.chunker import chunk_pages
from app.services.rag.vector_store import store_chunks

router = APIRouter(
    prefix="/api/v1/sources",
    tags=["Sources"]
)

BACKEND_DIR = Path(__file__).resolve().parents[2]
UPLOAD_DIR = BACKEND_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 20 * 1024 * 1024


@router.post("/ingest")
async def ingest_pdf(file: UploadFile = File(...)):

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported."
        )

    file_bytes = await file.read()

    if not file_bytes:
        raise HTTPException(
            status_code=400,
            detail="Uploaded PDF is empty."
        )

    if len(file_bytes) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="PDF size cannot exceed 20 MB."
        )

    if not file_bytes.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file."
        )

    source_id = str(uuid4())

    try:
        # 1. Extract PDF content
        result = extract_pdf_content(file_bytes)

        if not result["full_text"].strip():
            raise HTTPException(
                status_code=422,
                detail="No selectable text found. OCR is required."
            )

        # 2. Divide extracted pages into chunks
        chunks = chunk_pages(result["pages"])

        if not chunks:
            raise HTTPException(
                status_code=422,
                detail="No usable text chunks were generated."
            )

        # 3. Store chunks and embeddings
        stored_chunks = store_chunks(
            source_id=source_id,
            chunks=chunks
        )

        # 4. Save original PDF
        file_path = UPLOAD_DIR / f"{source_id}.pdf"
        file_path.write_bytes(file_bytes)

        return {
            "success": True,
            "source_id": source_id,
            "filename": file.filename,
            "status": "ready",
            "total_pages": result["total_pages"],
            "extracted_pages": result["extracted_pages"],
            "total_chunks": len(chunks),
            "stored_chunks": stored_chunks,
            "message": "PDF processed and indexed successfully."
        }

    except HTTPException:
        raise

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"PDF processing failed: {str(e)}"
        )

    finally:
        await file.close()
