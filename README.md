# TrainLens 🚄

**Live train schedule explorer for Indonesian Railways (KAI).**

Scrapes real-time schedule & pricing data from `booking.kai.id` using Camoufox (anti-detection browser) + FastAPI.

```
TrainLens — Melihat jadwal kereta, bukan sekadar menunggu.
```

---

## ⚠️ Disclaimer

**This project is for EDUCATIONAL PURPOSES ONLY.**

- It reads **publicly available** train schedule data — nothing more
- It does **NOT** automate ticket purchases, scalping, or mass booking
- All data is fetched **one request at a time** with reasonable delays
- Users are responsible for complying with KAI's Terms of Service

---

## Quick Start

```bash
cd C:\Users\hp\kai-schedule
python main.py
# → http://127.0.0.1:19876
```

## Features

- **Live search** — real-time schedules from booking.kai.id
- **14 routes from Yogyakarta** — Jakarta, Bandung, Surabaya, Malang, etc.
- **Reverse routes** — both directions (YK→GMR vs GMR→YK)
- **Range search** — price calendar for 7-31 days
- **Warm browser** — persistent Camoufox session (no cold start per request)
- **Smart cache** — 5-min TTL for instant repeat searches

## Tech Stack

```
FastAPI + Uvicorn     → Web server
Camoufox + Playwright → Anti-detection browser automation
Pydantic              → Type-safe data models
Tailwind CSS          → Frontend UI
```

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /` | Web UI |
| `GET /api/stations` | 217 stations |
| `GET /api/search?origin=YK&dest=GMR&date=06-06-2026` | Single route search |
| `GET /api/routes?origin=YK&date=06-06-2026` | All routes from origin |

## Project Structure

```
app/
├── api/routes.py          → FastAPI endpoints
├── api/dependencies.py    → Browser lifecycle
├── services/scraper.py    → KAI scraping engine
├── core/config.py         → Configuration
├── core/models.py         → Pydantic models
├── core/exceptions.py     → Error handling
├── core/cache.py          → TTL cache
└── static/                → Web UI (HTML + JS)
```

## License

MIT — for educational use only.
