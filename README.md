# MindKoto

MindKoto turns text based study PDFs into structured learning materials. Upload a PDF to extract and index its text, then generate explained notes, diagrams, flashcards, a quick revision sheet, and important topics with a short test.

## Project status

- **Frontend:** Next.js app in `frontend/`.
- **Backend:** FastAPI service in `backend/`.
- **Production frontend:** [frontend-three-rouge-n0x88y3x6p.vercel.app](https://frontend-three-rouge-n0x88y3x6p.vercel.app).
- **Production backend:** Not configured yet. The deployed frontend needs a public backend URL to support PDF uploads and study generation. The local frontend setting points to `127.0.0.1` and is not suitable for production.

## Features

- Upload PDF files up to 20 MB.
- Extract selectable PDF text, split it into chunks, and index it with multilingual embeddings in ChromaDB.
- Generate study resources in a selected language using the Groq API.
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
python -m pip install -r requirements.txt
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
| `POST` | `/api/v1/sources/{source_id}/generate?language=English` | Generate study materials for an uploaded PDF |

## Deploy

The Next.js frontend is deployed on Vercel with `frontend/` as its project root. To deploy it yourself, create a Vercel project using that root directory and set this production environment variable:

```env
NEXT_PUBLIC_API_URL=https://your-public-api-host
```

The backend must be deployed separately to a host that supports the Python dependencies in `backend/requirements.txt`. Set `GROQ_API_KEY` in that host's environment and configure FastAPI CORS in `backend/app/main.py` to allow the deployed frontend origin. The backend stores uploaded PDFs in `backend/uploads/` and its ChromaDB index in `backend/data/chroma/`; use persistent storage if those files need to survive service restarts. Do not commit API keys or other secrets.

## Repository layout

```text
backend/   FastAPI API, PDF ingestion, embeddings, ChromaDB, and generation
frontend/  Next.js user interface
```
