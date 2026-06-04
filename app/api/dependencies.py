"""
FastAPI dependencies & lifespan.

Manages the global :class:`KIAScraper` instance so every request
reuses the same persistent browser.
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI

from app.services.scraper import KIAScraper
from app.core.exceptions import CloudflareBlocked

logger = logging.getLogger(__name__)

# Global scraper singleton
scraper: KIAScraper | None = None


async def get_scraper() -> KIAScraper:
    """Dependency: return the global scraper instance."""
    assert scraper is not None, "Scraper not initialised – lifespan bug?"
    return scraper


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Start browser on boot, shut it down on exit."""
    global scraper
    scraper = KIAScraper()
    try:
        await scraper.start()
    except CloudflareBlocked as exc:
        logger.critical("Cannot bypass Cloudflare: %s", exc)
        logger.critical("The application will still start but searches will fail.")
    except Exception as exc:
        logger.critical("Failed to start browser: %s", exc)
    yield
    if scraper is not None:
        await scraper.stop()
