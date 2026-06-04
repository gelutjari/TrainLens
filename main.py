#!/usr/bin/env python3
"""
KAI Schedule Explorer — Entry Point.

Usage
-----
    python main.py          # Start server on default port (19876)
    python main.py --port 9000
"""
from __future__ import annotations

import argparse
import logging
import sys

import uvicorn

from app.api.dependencies import lifespan
from app.api.routes import router
from app.core.config import config
from fastapi import FastAPI

# ── Logging ──────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
    stream=sys.stdout,
)
logger = logging.getLogger("kai")

# ── App Factory ──────────────────────────────────────────────────────

app = FastAPI(
    title="KAI Schedule Explorer",
    version="3.0.0",
    lifespan=lifespan,
    docs_url=None,  # disable /docs in production
    redoc_url=None,
)
app.include_router(router)


# ── CLI ──────────────────────────────────────────────────────────────

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="KAI Schedule Explorer")
    parser.add_argument(
        "--port",
        type=int,
        default=config.PORT,
        help=f"Port to listen on (default: {config.PORT})",
    )
    parser.add_argument(
        "--host",
        default=config.HOST,
        help=f"Host to bind (default: {config.HOST})",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    banner = f"""
{'='*50}
  KAI Schedule Explorer v3
  Live from booking.kai.id
  http://{args.host}:{args.port}
{'='*50}
"""
    print(banner, flush=True)
    uvicorn.run(
        "main:app",
        host=args.host,
        port=args.port,
        log_level="info",
        reload=False,
    )
