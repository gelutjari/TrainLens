"""
FastAPI route handlers.

Every endpoint returns a Pydantic response model defined in
``app.core.models``.
"""
from __future__ import annotations

import asyncio
import logging
import time
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import HTMLResponse

from app.api.dependencies import get_scraper
from app.core.cache import cache
from app.core.config import config
from app.core.exceptions import BrowserNotReady, InvalidOrigin
from app.core.models import (
    RouteResult,
    RoutesResponse,
    SearchResponse,
    Station,
    StationsResponse,
)
from app.services.scraper import KIAScraper

logger = logging.getLogger(__name__)

router = APIRouter()

# ── HTML UI ──────────────────────────────────────────────────────────

HERE = Path(__file__).resolve().parent.parent
STATIC_DIR = HERE / "static"


@router.get("/", response_class=HTMLResponse)
async def index() -> str:
    """Serve the single-page web UI."""
    html_path = STATIC_DIR / "index.html"
    return html_path.read_text(encoding="utf-8") if html_path.exists() else "<h1>404</h1>"


@router.get("/app.js")
async def app_js():
    """Serve the frontend JavaScript."""
    from fastapi.responses import PlainTextResponse
    js_path = STATIC_DIR / "app.js"
    content = js_path.read_text(encoding="utf-8") if js_path.exists() else "// 404"
    return PlainTextResponse(content=content, media_type="application/javascript")


@router.get("/favicon.ico", include_in_schema=False)
async def favicon():
    from fastapi.responses import Response
    return Response(status_code=204)


# ── API: Stations ────────────────────────────────────────────────────


@router.get("/api/stations", response_model=StationsResponse)
async def get_stations(
    scraper: KIAScraper = Depends(get_scraper),
) -> StationsResponse:
    """Return the full station list (cached 1 hour)."""
    cached = await cache.get("stations")
    if cached is not None:
        return StationsResponse(total=len(cached), stations=cached)

    try:
        raw = await scraper.get_stations()
        stations = [Station(**s) for s in raw]
        await cache.set("stations", stations, ttl=3600)
        return StationsResponse(total=len(stations), stations=stations)
    except BrowserNotReady as exc:
        raise HTTPException(503, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Stations fetch failed")
        raise HTTPException(502, detail=str(exc)) from exc


# ── API: Search (single route) ──────────────────────────────────────


@router.get("/api/search", response_model=SearchResponse)
async def search(
    origin: str = Query("YK", description="Station code (origin)"),
    dest: str = Query("GMR", description="Station code (destination)"),
    date: str = Query("06-06-2026", description="Date in dd-MM-yyyy"),
    scraper: KIAScraper = Depends(get_scraper),
) -> SearchResponse:
    """Search a single origin -> destination on a given date."""
    cache_key = f"search:{origin}:{dest}:{date}"
    cached = await cache.get(cache_key)
    if cached is not None:
        return cached

    try:
        trains, available = await scraper.search(origin, dest, date)
        resp = SearchResponse(
            origin=origin,
            dest=dest,
            date=date,
            total=len(trains),
            tersedia=available,
            trains=trains,
        )
        await cache.set(cache_key, resp)
        return resp
    except BrowserNotReady as exc:
        raise HTTPException(503, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Search failed for %s -> %s on %s", origin, dest, date)
        return SearchResponse(
            success=False,
            origin=origin,
            dest=dest,
            date=date,
            error=str(exc),
        )


# ── API: Routes (multi-destination) ──────────────────────────────────


@router.get("/api/routes", response_model=RoutesResponse)
async def routes(
    origin: str = Query("YK", description="Station code (origin)"),
    date: str = Query("06-06-2026", description="Date in dd-MM-yyyy"),
    refresh: str = Query("false", description="Force refresh"),
    scraper: KIAScraper = Depends(get_scraper),
) -> RoutesResponse:
    """Search **all** known destinations from *origin* on *date*.

    Results are fetched in parallel batches (configurable via
    ``ROUTE_BATCH_SIZE``) and cached for ``CACHE_TTL_SECONDS``.
    """
    if origin not in config.ROUTES:
        raise HTTPException(400, detail=f"Unknown origin '{origin}'")

    origin_info = config.ROUTES[origin]
    dests: list[tuple[str, str, str]] = origin_info["dests"]
    force = refresh.lower() == "true"
    results: dict[str, RouteResult] = {}
    batch: list[tuple[str, str, str]] = []

    for dest_code, dest_name, arah in dests:
        cache_key = f"search:{origin}:{dest_code}:{date}"
        if not force and await cache.get(cache_key) is not None:
            cached = await cache.get(cache_key)
            assert isinstance(cached, SearchResponse)
            results[dest_code] = RouteResult(**cached.model_dump())
        else:
            batch.append((dest_code, dest_name, arah))

    # Fetch uncached routes in parallel batches
    for i in range(0, len(batch), config.ROUTE_BATCH_SIZE):
        slice_ = batch[i : i + config.ROUTE_BATCH_SIZE]
        tasks = [scraper.search(origin, dc, date) for dc, _, _ in slice_]
        outcomes = await asyncio.gather(*tasks, return_exceptions=True)

        for (dc, dn, ar), outcome in zip(slice_, outcomes):
            if isinstance(outcome, Exception):
                logger.error("Route %s -> %s failed: %s", origin, dc, outcome)
                results[dc] = RouteResult(
                    success=False,
                    origin=origin,
                    dest=dc,
                    date=date,
                    error=str(outcome),
                )
            else:
                trains, available = outcome
                route_resp = SearchResponse(
                    origin=origin, dest=dc, date=date,
                    total=len(trains), tersedia=available, trains=trains,
                )
                await cache.set(f"search:{origin}:{dc}:{date}", route_resp)
                results[dc] = RouteResult(**route_resp.model_dump())

    return RoutesResponse(
        origin=origin,
        origin_name=origin_info["name"],
        date=date,
        total_routes=len(results),
        results=results,
        refreshed=len(batch),
    )
