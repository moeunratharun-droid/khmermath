"""
KhmerMath Backend — FastAPI Entry Point

Initializes the FastAPI application, configures CORS for local development
and Vercel/cloud deployments, and mounts `/health`, `/api/health`, and `/api/solve`.
"""

import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.complex import router as complex_router
from app.api.complex import router as complex_router
from app.api.complex import router as complex_router
from app.api.complex import router as complex_router
from app.api.conics import router as conics_router
from app.api.function_study import router as function_study_router
from app.api.ocr import router as ocr_router
from app.api.solve import router as solve_router
from app.api.vectors import router as vectors_router

app = FastAPI(
    title="KhmerMath API",
    description="Backend math solver API for the Cambodian MoEYS curriculum.",
    version="0.3.0",
)

# Default local dev origins + optional comma-separated ALLOWED_ORIGINS env var.
_default_origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]
_raw_origins = os.getenv("ALLOWED_ORIGINS", "").strip()
_extra_origins = (
    ["*"]
    if _raw_origins == "*"
    else [o.strip() for o in _raw_origins.split(",") if o.strip()]
)
ALLOWED_ORIGINS = ["*"] if "*" in _extra_origins else list(
    dict.fromkeys([*_default_origins, *_extra_origins])
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_origin_regex=None if "*" in ALLOWED_ORIGINS else r"https://.*\.vercel\.app",
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(solve_router)
app.include_router(ocr_router)
app.include_router(function_study_router)
app.include_router(vectors_router)
app.include_router(conics_router)
app.include_router(complex_router)
app.include_router(complex_router)
app.include_router(complex_router)
app.include_router(complex_router)


@app.get("/health")
def root_health_check() -> dict[str, str]:
    """Lightweight cloud health check endpoint (Vercel / Render)."""
    return {"status": "ok"}


@app.get("/api/health")
def health_check() -> dict[str, str]:
    """Return a simple health status payload so the frontend can verify connectivity."""
    return {
        "status": "ok",
        "message": "KhmerMath backend ready",
    }
