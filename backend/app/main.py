from fastapi import FastAPI

from app.core.config import settings
from app.api.sources import router as sources_router
from app.api.generate import router as generate_router
from fastapi.middleware.cors import CORSMiddleware
import os

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-powered multimodal study platform"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        *([origin.strip() for origin in os.getenv("FRONTEND_ORIGIN", "").split(",") if origin.strip()]),
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routes
app.include_router(sources_router)
app.include_router(generate_router)


@app.get("/")
async def root():
    return {
        "message": "Welcome to MindKoto API",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION
    }
