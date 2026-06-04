"""
Application configuration.

All tunable parameters are centralised here rather than scattered
through the codebase.  Environment variables override defaults.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import ClassVar


@dataclass(frozen=True)
class Config:
    """Immutable application configuration."""

    # ── Server ──────────────────────────────────────────────────────
    HOST: str = os.getenv("KAI_HOST", "127.0.0.1")
    PORT: int = int(os.getenv("KAI_PORT", "19876"))

    # ── Camoufox / Scraper ──────────────────────────────────────────
    BROWSER_HEADLESS: bool = True
    BROWSER_HUMANIZE: bool = True
    KAI_BASE_URL: str = "https://booking.kai.id"
    SEARCH_TIMEOUT_MS: int = 60_000
    NAVIGATION_TIMEOUT_MS: int = 20_000

    # ── Cache ───────────────────────────────────────────────────────
    CACHE_TTL_SECONDS: int = 300  # 5 minutes

    # ── Performance ─────────────────────────────────────────────────
    ROUTE_BATCH_SIZE: int = 3  # parallel requests when scanning routes

    # ── Predefined routes per origin ────────────────────────────────
    # (dest_code, display_name, direction)
    ROUTES: ClassVar[dict[str, str | list[tuple[str, str, str]]]] = {
        "YK": {
            "name": "YOGYAKARTA (Tugu / Lempuyangan)",
            "dests": [
                ("GMR", "GAMBIR (Jakarta)", "barat"),
                ("PSE", "PASAR SENEN (Jakarta)", "barat"),
                ("BD", "BANDUNG", "barat"),
                ("KAC", "KIARACONDONG", "barat"),
                ("CP", "CILACAP", "barat"),
                ("SBI", "SURABAYA PASAR TURI", "timur"),
                ("ML", "MALANG", "timur"),
                ("BWI", "BANYUWANGI", "timur"),
                ("SMC", "SEMARANG PONCOL", "utara"),
                ("TG", "TEGAL", "utara"),
                ("PML", "PEMALANG", "utara"),
                ("KTA", "KUTOARJO", "lokal"),
                ("WT", "WATES", "lokal"),
                ("KT", "KLATEN", "lokal"),
            ],
        },
        "GMR": {
            "name": "GAMBIR (Jakarta)",
            "dests": [
                ("BD", "BANDUNG", "selatan"),
                ("YK", "YOGYAKARTA", "timur"),
                ("SBI", "SURABAYA PASAR TURI", "timur"),
                ("ML", "MALANG", "timur"),
                ("KAC", "KIARACONDONG", "selatan"),
                ("KTA", "KUTOARJO", "timur"),
            ],
        },
        "BD": {
            "name": "BANDUNG",
            "dests": [
                ("GMR", "GAMBIR (Jakarta)", "barat"),
                ("YK", "YOGYAKARTA", "timur"),
                ("SBI", "SURABAYA PASAR TURI", "timur"),
                ("ML", "MALANG", "timur"),
                ("KAC", "KIARACONDONG", "lokal"),
            ],
        },
        "PSE": {
            "name": "PASAR SENEN (Jakarta)",
            "dests": [
                ("YK", "YOGYAKARTA", "timur"),
                ("BD", "BANDUNG", "selatan"),
                ("KTA", "KUTOARJO", "timur"),
            ],
        },
        "SBI": {
            "name": "SURABAYA PASAR TURI",
            "dests": [
                ("YK", "YOGYAKARTA", "barat"),
                ("ML", "MALANG", "selatan"),
                ("BD", "BANDUNG", "barat"),
                ("GMR", "GAMBIR", "barat"),
            ],
        },
        "ML": {
            "name": "MALANG",
            "dests": [
                ("YK", "YOGYAKARTA", "barat"),
                ("SBI", "SURABAYA PASAR TURI", "utara"),
                ("BD", "BANDUNG", "barat"),
            ],
        },
    }


# Single global instance – modules import `config` not `Config()`.
config = Config()
