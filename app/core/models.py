"""
Pydantic models for the KAI schedule domain.

These models are the "contract" between the scraper layer and the
API layer.  Every endpoint returns one of these.
"""
from __future__ import annotations

from datetime import date
from typing import Optional

from pydantic import BaseModel, Field


# ── Domain Models ──────────────────────────────────────────────────────


class Station(BaseModel):
    """A railway station."""

    code: str = Field(description="Station code, e.g. GMR")
    name: str = Field(description="Station name, e.g. GAMBIR")
    city: str = Field(description="City name, e.g. JAKARTA")


class Train(BaseModel):
    """A single train schedule entry."""

    name: str = Field(description="Train name & number, e.g. TAKSAKA (43)")
    no: str = Field(default="", description="Train number")
    brkt: str = Field(default="", description="Departure time (HH:MM)")
    tiba: str = Field(default="", description="Arrival time (HH:MM)")
    dur: str = Field(default="", description="Duration, e.g. 6j 05m")
    gerbong: str = Field(default="", description="Wagon class: EKS / EKO / BIS")
    harga: str = Field(default="", description="Price in IDR")
    avail: bool = Field(default=False, description="Whether tickets remain")


# ── Response Models ────────────────────────────────────────────────────


class SearchResponse(BaseModel):
    """Response from a single origin → dest search."""

    success: bool = True
    origin: str
    dest: str
    date: str
    total: int = 0
    tersedia: int = 0
    trains: list[Train] = Field(default_factory=list)
    error: Optional[str] = None


class RouteResult(BaseModel):
    """One destination within a multi-route response."""

    success: bool
    origin: str
    dest: str
    date: str
    total: int = 0
    tersedia: int = 0
    trains: list[Train] = Field(default_factory=list)
    error: Optional[str] = None


class RoutesResponse(BaseModel):
    """Aggregated response from /api/routes."""

    success: bool = True
    origin: str
    origin_name: str = ""
    date: str
    total_routes: int = 0
    results: dict[str, RouteResult] = Field(default_factory=dict)
    refreshed: int = 0
    error: Optional[str] = None


class StationsResponse(BaseModel):
    """Response from /api/stations."""

    success: bool = True
    total: int = 0
    stations: list[Station] = Field(default_factory=list)
    error: Optional[str] = None
