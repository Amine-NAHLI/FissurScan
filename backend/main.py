"""FastAPI entry point for FissurScan (Vision, RAG, Extraction, Priority, Planning, Agent, PDF)."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.api.e3 import router as e3_router
from backend.config import MODELS_DIR, ROOT_DIR

app = FastAPI(
    title="FissurScan API",
    version="0.1.0",
    description="Assistant IA d'inspection du beton (Vision PyTorch + Grad-CAM, RAG, LoRA, Agent LangGraph, Planning SQLite ou Neon).",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, object]:
    vision_ckpt = MODELS_DIR / "vision" / "pretrained_best.pt"
    vision_cfg = MODELS_DIR / "vision" / "vision_config.json"
    return {
        "status": "ok",
        "vision_ready": vision_ckpt.is_file() and vision_cfg.is_file(),
        "modules": [
            "vision",
            "rag",
            "extraction",
            "priority",
            "planning",
            "agent",
            "report",
        ],
    }


app.include_router(e3_router)


# Serve built React frontend in production if frontend/dist exists
_frontend_dist = ROOT_DIR / "frontend" / "dist"
if _frontend_dist.is_dir():
    app.mount("/", StaticFiles(directory=str(_frontend_dist), html=True), name="frontend")
