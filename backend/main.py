"""
Top-level FastAPI ASGI entrypoint for Vercel Python auto-detection and Render.

Vercel automatically detects `app` in `main.py` when Root Directory is set to `backend`.
Render can run `uvicorn main:app --host 0.0.0.0 --port $PORT` from `backend/`.
"""

from app.main import app

__all__ = ["app"]
