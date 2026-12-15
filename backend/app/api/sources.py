
from fastapi import APIRouter, UploadFile, File, HTTPException
import os
from pathlib import Path
from uuid import uuid4

from app.services.ingestion.pdf_parser import extract_pdf_content
from app.services.ingestion.chunker import (
    chunk_pages,
    chunk_transcript,
    chunk_transcript_text,
)
from app.services.rag.vector_store import store_chunks
from app.services.ingestion.youtube_transcript import (
    TranscriptAccessBlockedError,
    extract_youtube_transcript,
    video_metadata,
)
from pydantic import BaseModel, Field

router = APIRouter(
    prefix="/api/v1/sources",
    tags=["Sources"]
)

BACKEND_DIR = Path(__file__).resolve().parents[2]
UPLOAD_DIR = BACKEND_DIR / "uploads"
if not os.getenv("BLOB_STORE_ID"):
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE_MB = int(os.getenv("MAX_UPLOAD_MB", "20"))
MAX_FILE_SIZE = MAX_FILE_SIZE_MB * 1024 * 1024


class YouTubeRequest(BaseModel):
    url: str = Field(min_length=8, max_length=2048)


class TranscriptRequest(YouTubeRequest):
    transcript: str = Field(min_length=1, max_length=150000)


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
            detail=f"PDF size cannot exceed {MAX_FILE_SIZE_MB} MB."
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
        if os.getenv("BLOB_STORE_ID"):
            from vercel.blob import sync as blob

            blob.put_blob(
                f"mindkoto/uploads/{source_id}.pdf",
                file_bytes,
                access="private",
                content_type="application/pdf",
                allow_overwrite=True,
            )
        else:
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


@router.post("/youtube")
def ingest_youtube(request: YouTubeRequest):
    try:
        video = extract_youtube_transcript(request.url)
        chunks = chunk_transcript(video["segments"])
        if not chunks:
            raise HTTPException(status_code=422, detail="No usable transcript captions were found.")

        source_id = str(uuid4())
        for chunk in chunks:
            chunk["video_title"] = video["title"]
            chunk["video_id"] = video["video_id"]
            chunk["transcript_language"] = video["language_code"]
        stored_chunks = store_chunks(source_id=source_id, chunks=chunks)
        return {
            "success": True,
            "source_id": source_id,
            "source_type": "youtube",
            "video_id": video["video_id"],
            "video_title": video["title"],
            "transcript_language": video["language_code"],
            "status": "ready",
            "total_chunks": len(chunks),
            "stored_chunks": stored_chunks,
            "message": "Video transcript processed and indexed successfully.",
        }
    except HTTPException:
        raise
    except TranscriptAccessBlockedError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail="Video processing failed while extracting captions or creating embeddings.",
        ) from error


@router.post("/transcript")
def ingest_user_transcript(request: TranscriptRequest):
    try:
        metadata = video_metadata(request.url)
        chunks = chunk_transcript_text(request.transcript)
        if not chunks:
            raise HTTPException(status_code=422, detail="Transcript text is empty.")
        source_id = str(uuid4())
        for chunk in chunks:
            chunk["video_title"] = metadata["title"]
            chunk["video_id"] = metadata["video_id"]
            chunk["source_type"] = "youtube_transcript"
        stored_chunks = store_chunks(source_id=source_id, chunks=chunks)
        return {
            "success": True,
            "source_id": source_id,
            "source_type": "youtube_transcript",
            "video_title": metadata["title"],
            "status": "ready",
            "total_chunks": len(chunks),
            "stored_chunks": stored_chunks,
            "message": "Provided transcript processed and indexed successfully.",
        }
    except HTTPException:
        raise
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail="Transcript processing failed while creating embeddings.",
        ) from error
