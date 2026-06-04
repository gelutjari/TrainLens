"""
KAI Booking scraper — optimized with Cloudflare cookie injection.

Key insight: after the initial browser navigation passes the Cloudflare
challenge, the ``cf_clearance`` cookie is available in the page context.
If we inject this cookie into a ``fetch()`` call, Cloudflare trusts the
request and we get the real HTML — not a challenge page.  This means
ALL searches happen via in-page HTTP requests without navigation,
cutting latency from ~6s to ~1s per search.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Optional

from camoufox import AsyncCamoufox
from playwright.async_api import Page

from app.core.config import config
from app.core.exceptions import BrowserNotReady, CloudflareBlocked
from app.core.models import Train

logger = logging.getLogger(__name__)


class KIAScraper:
    """Headless browser session against booking.kai.id."""

    def __init__(self) -> None:
        self._browser: Optional[AsyncCamoufox] = None
        self._page: Optional[Page] = None
        self._lock = asyncio.Lock()
        self._ready = False
        self._cf_cookies: str = ""  # cached Cloudflare cookie string

    # ── Lifecycle ────────────────────────────────────────────────────

    async def start(self) -> None:
        logger.info("Starting Camoufox browser (warm start) ...")
        self._browser = await AsyncCamoufox(
            headless=config.BROWSER_HEADLESS,
            humanize=config.BROWSER_HUMANIZE,
        ).__aenter__()
        self._page = await self._browser.new_page()

        for attempt in range(3):
            try:
                await self._page.goto(
                    config.KAI_BASE_URL,
                    wait_until="networkidle",
                    timeout=config.SEARCH_TIMEOUT_MS,
                )
                await asyncio.sleep(3)
                has_form = await self._page.evaluate(
                    "!!document.getElementById('searchticket')"
                )
                if has_form:
                    # Extract Cloudflare cookies for subsequent fetch() calls
                    await self._refresh_cookies()
                    self._ready = True
                    logger.info("Browser ready on attempt %d", attempt + 1)
                    return
                logger.warning("Form not found attempt %d", attempt + 1)
            except Exception as exc:
                logger.warning("Attempt %d failed: %s", attempt + 1, exc)
            await asyncio.sleep(3)

        raise CloudflareBlocked("Could not load KAI booking form")

    async def stop(self) -> None:
        self._ready = False
        if self._browser is not None:
            await self._browser.close()
            self._browser = None
            self._page = None
            logger.info("Browser closed.")

    async def _refresh_cookies(self) -> None:
        """Extract cookies from the page and build a cookie header string."""
        assert self._page is not None
        cookies = await self._page.context.cookies()
        self._cf_cookies = "; ".join(
            f"{c['name']}={c['value']}" for c in cookies
        )

    # ── Public API ───────────────────────────────────────────────────

    async def search(
        self, origin: str, dest: str, date: str
    ) -> tuple[list[Train], int]:
        if not self._ready or self._page is None:
            raise BrowserNotReady()

        async with self._lock:
            # Refresh cookies before each search to ensure fresh clearance
            await self._refresh_cookies()
            # Escape for JS string
            js_cookies = self._cf_cookies.replace("\\", "\\\\").replace("'", "\\'")

            js_code = f'''
                async () => {{
                    function parseHtml(html) {{
                        const div = document.createElement('div');
                        div.innerHTML = html;
                        const items = div.querySelectorAll('.list-kereta');
                        return Array.from(items).map(el => {{
                            const form = el.querySelector('form');
                            const fd = {{}};
                            if (form) {{
                                form.querySelectorAll('input[name]').forEach(
                                    i => {{ fd[i.name] = i.value; }}
                                );
                            }}
                            const m = el.textContent.match(/(\\d+)j\\s*(\\d+)m/);
                            return {{
                                name: el.querySelector('.name')
                                    ? el.querySelector('.name').textContent.trim() : '',
                                no: fd.nokereta || '',
                                brkt: el.querySelector('.time-start')
                                    ? el.querySelector('.time-start').textContent.trim() : '',
                                tiba: el.querySelector('.time-end')
                                    ? el.querySelector('.time-end').textContent.trim() : '',
                                dur: m ? m[0] : '',
                                gerbong: fd.kelas_gerbong || '',
                                harga: fd.harga || '',
                                avail: !el.querySelector('.habis'),
                            }};
                        }});
                    }}

                    try {{
                        const params = new URLSearchParams();
                        params.set('origination', '{origin}');
                        params.set('destination', '{dest}');
                        params.set('tanggal', '{date}');
                        params.set('adult', '1');
                        params.set('infant', '0');

                        const resp = await fetch('/?' + params.toString(), {{
                            redirect: 'follow',
                            credentials: 'include',
                            headers: {{
                                'Accept': 'text/html',
                                'Cookie': '{js_cookies}',
                                'Referer': window.location.href,
                            }}
                        }});

                        const html = await resp.text();

                        if (html.includes('cf-challenge') || html.includes('cloudflare')) {{
                            return {{ error: 'CLOUDFLARE', len: html.length }};
                        }}

                        const trains = parseHtml(html);
                        return {{
                            trains: trains,
                            tersedia: trains.filter(t => t.avail).length,
                            total: trains.length,
                        }};
                    }} catch (e) {{
                        return {{ error: e.message }};
                    }}
                }}
            '''

            result = await self._page.evaluate(js_code)

            if "error" in result:
                if result.get("error") == "CLOUDFLARE":
                    logger.warning("CF cookie expired, falling back to navigation ...")
                    return await self._search_via_navigation(origin, dest, date)
                else:
                    raise RuntimeError(result["error"])

            trains = [Train(**t) for t in result.get("trains", [])]
            available = result.get("tersedia", 0)
            return trains, available

    async def get_stations(self) -> list[dict]:
        if not self._ready or self._page is None:
            raise BrowserNotReady()
        async with self._lock:
            return await self._page.evaluate(
                """async () => {
                    const r = await fetch("/api/stations2", {method:"POST"});
                    const data = await r.json();
                    return data.map(s => ({code:s.code, name:s.name, city:s.cityname}));
                }"""
            )

    # ── Fallback ─────────────────────────────────────────────────────

    async def _search_via_navigation(
        self, origin: str, dest: str, date: str
    ) -> tuple[list[Train], int]:
        assert self._page is not None
        url = self._page.url
        if "booking.kai.id" not in url or "/search" in url:
            await self._page.goto(
                config.KAI_BASE_URL,
                wait_until="domcontentloaded",
                timeout=config.NAVIGATION_TIMEOUT_MS,
            )
            await asyncio.sleep(1)
            for _ in range(10):
                if await self._page.evaluate("!!document.getElementById('searchticket')"):
                    break
                await asyncio.sleep(1)

        await self._page.evaluate(
            "document.querySelectorAll('.flexdatalist-results').forEach(r => r.remove())"
        )
        await self._page.evaluate(
            f"""
            document.getElementById('origination').value = '{origin}';
            document.getElementById('origination-flexdatalist').value = '{origin}';
            document.getElementById('destination').value = '{dest}';
            document.getElementById('destination-flexdatalist').value = '{dest}';
            document.getElementById('departure_dateh').value = '{date}';
            document.getElementById('dewasa').value = '1';
            document.getElementById('infant').value = '0';
            """
        )
        await asyncio.sleep(0.3)

        async with self._page.expect_navigation(
            timeout=config.NAVIGATION_TIMEOUT_MS
        ):
            await self._page.evaluate(
                'document.getElementById("searchticket").submit();'
            )
        await asyncio.sleep(3)

        raw = await self._page.evaluate("""
            () => {
                const items = document.querySelectorAll('.list-kereta');
                return Array.from(items).map(el => {
                    const form = el.querySelector('form');
                    const fd = {};
                    if (form) form.querySelectorAll('input[name]').forEach(i => { fd[i.name] = i.value; });
                    const m = el.textContent.match(/(\\d+)j\\s*(\\d+)m/);
                    return {
                        name: el.querySelector('.name') ? el.querySelector('.name').textContent.trim() : '',
                        no: fd.nokereta || '',
                        brkt: el.querySelector('.time-start') ? el.querySelector('.time-start').textContent.trim() : '',
                        tiba: el.querySelector('.time-end') ? el.querySelector('.time-end').textContent.trim() : '',
                        dur: m ? m[0] : '',
                        gerbong: fd.kelas_gerbong || '',
                        harga: fd.harga || '',
                        avail: !el.querySelector('.habis'),
                    };
                });
            }
        """)
        trains = [Train(**t) for t in raw]
        return trains, sum(1 for t in trains if t.avail)
