# MindKoto

MindKoto turns study PDFs and YouTube captions into structured learning materials. Select English, Hinglish, Hindi, or another language, then generate explained notes, diagrams, flashcards, a quick revision sheet, and important topics with a short test.

## Project status

- **Frontend:** Next.js app in `frontend/`.
- **Backend:** FastAPI service in `backend/`.
- **Production frontend:** [mindkoto.vercel.app](https://mindkoto.vercel.app).
- **Production backend:** [MindKoto API](https://mindkoto-api.vercel.app) ([health](https://mindkoto-api.vercel.app/health), [API docs](https://mindkoto-api.vercel.app/docs)). FastAPI runs as a separate Vercel project; private Vercel Blob storage keeps uploaded PDFs and embeddings available across serverless requests.

## Features

- Upload text based PDF files up to 20 MB locally (production accepts PDFs up to 4 MB because of Vercel function request limits).
- Process public YouTube videos when captions are available. MindKoto extracts transcript text and timestamps without downloading video files; caption availability depends on the video.
- YouTube may block transcript requests from Vercel's cloud IPs even when a video is public and has captions. MindKoto reports this as an access limitation; it does not route around YouTube's block.
- If automatic transcript retrieval is blocked, paste transcript text you are permitted to use. MindKoto will send it through the same chunking, embedding, retrieval, and study-resource pipeline.
- Extract selectable PDF text, split it into chunks, and index it with multilingual embeddings. Local development stores vectors in ChromaDB; production stores vectors and PDFs in private Vercel Blob storage.
- Generate all five study resources in a selected language using the Groq API. PDF page references and YouTube transcript timestamps are included in source context.
- Check backend health at `/health` and browse API documentation at `/docs` while the backend is running.

Scanned PDFs without selectable text are not processed; OCR is not currently included.

## Requirements

- Node.js and npm for the frontend.
- Python 3.10 or later for the backend.
- A Groq API key for study material generation.

## Run locally

Start the backend first. From the repository root, create and activate a Python virtual environment, then install the backend dependencies:

```powershell
cd backend
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements-local.txt
```

Create `backend/.env` and add your Groq API key:

```env
GROQ_API_KEY=your_groq_api_key
```

Run the API from the `backend/` directory:

```powershell
uvicorn app.main:app --reload
```

The API will be available at `http://127.0.0.1:8000`; its health endpoint is `http://127.0.0.1:8000/health` and interactive documentation is at `http://127.0.0.1:8000/docs`.

In a second terminal, install and start the frontend:

```powershell
cd frontend
npm ci
```

Create `frontend/.env.local`:

```env
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
```

Then run:

```powershell
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). Keep the backend running while using upload and generation features.

## API routes

| Method | Route | Purpose |
| --- | --- | --- |
| `GET` | `/` | API welcome/status response |
| `GET` | `/health` | Health check |
| `POST` | `/api/v1/sources/ingest` | Upload and index a PDF (`multipart/form-data`, field `file`) |
| `POST` | `/api/v1/sources/youtube` | Process a YouTube URL with publicly available captions (`application/json`, `{ "url": "..." }`) |
| `POST` | `/api/v1/sources/transcript` | Index a user-provided YouTube transcript (`application/json`, `{ "url": "...", "transcript": "..." }`) |
| `POST` | `/api/v1/sources/{source_id}/generate?language=English` | Generate study materials for an indexed PDF or YouTube transcript |

## Deploy

The Next.js frontend is deployed on Vercel with `frontend/` as its project root. To deploy it yourself, create a Vercel project using that root directory and set this production environment variable:

```env
NEXT_PUBLIC_API_URL=https://mindkoto-api.vercel.app
```

Deploy the backend as its own Vercel project using `backend/` as the project root. Configure `GROQ_API_KEY`, `FRONTEND_ORIGIN`, and `MAX_UPLOAD_MB=4` in the backend project, and connect a private Vercel Blob store for persistent PDF and embedding storage. Set the frontend project's `NEXT_PUBLIC_API_URL` to the backend production URL and `NEXT_PUBLIC_MAX_PDF_SIZE_MB=4`. Keep API keys in the deployment environment; do not commit them.

## Repository layout

```text
backend/   FastAPI API, PDF ingestion, embeddings, ChromaDB, and generation
frontend/  Next.js user interface
```
