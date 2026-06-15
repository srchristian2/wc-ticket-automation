"""
Vivid Seats scraper.

Vivid Seats serves seat-level listings from an internal "production" listings
endpoint that the seat map calls. The flow mirrors TickPick:
  1. Find the production id on the event page.
  2. Call the listings endpoint for that production -> section/row/qty/price.

Vivid charges a buyer fee at checkout, but per your config the watcher matches
on the LISTED price only, so we don't reconstruct the checkout total here.

As with TickPick, the two re-confirm points are _extract_production_id() and
the JSON keys in _parse(). scraper_smoketest.py prints both.
"""
from __future__ import annotations

import re
import logging

from scrapers.base import BaseScraper
from models import Listing

log = logging.getLogger("scraper.vividseats")


class VividSeatsScraper(BaseScraper):
    source = "vividseats"

    _PROD_ID_RE = re.compile(r'(?:"productionId"\s*:\s*|/production/)(\d{5,})')

    def fetch(self, event_url: str) -> list[Listing]:
        html = self._get(event_url).text

        # --- DIAGNOSTIC -----------------------------------------------------
        log.info("[DIAG vividseats] html length=%d", len(html))
        for marker in ['"productionId"', "/production/", "__NEXT_DATA__",
                       "hermes/api", '"tickets"', '"listings"', '"price"',
                       '"section"', "window.__"]:
            log.info("[DIAG vividseats] marker %r count=%d", marker, html.count(marker))
        # --------------------------------------------------------------------

        prod_id = self._extract_production_id(html, event_url)
        log.info("[DIAG vividseats] extracted prod_id=%r", prod_id)
        if not prod_id:
            log.warning("[vividseats] no production id found on %s", event_url)
            return []

        # Observed listings endpoint. Returns JSON with a "tickets" array.
        api = f"https://www.vividseats.com/hermes/api/v1/listings?productionId={prod_id}"
        try:
            resp = self._get(api, headers={"Accept": "application/json"})
            log.info("[DIAG vividseats] listings endpoint status=%d len=%d head=%s",
                     resp.status_code, len(resp.text), resp.text[:1000])
            data = resp.json()
        except Exception as exc:  # noqa: BLE001
            log.warning("[vividseats] listings endpoint failed: %s", exc)
            return []
        return self._parse(data, event_url)

    def _extract_production_id(self, html: str, event_url: str = "") -> str | None:
        # The production id is reliably in the URL itself (/production/NNNNN),
        # so try that first — it doesn't depend on page internals.
        m = re.search(r"/production/(\d{4,})", event_url)
        if m:
            return m.group(1)
        m = self._PROD_ID_RE.search(html)
        return m.group(1) if m else None

    def _parse(self, data: dict, event_url: str) -> list[Listing]:
        tickets = data.get("tickets") or data.get("listings") or []
        listings: list[Listing] = []
        for t in tickets:
            price = t.get("price") or t.get("p")
            section = str(t.get("section") or t.get("l") or "")
            if price is None:
                continue
            listings.append(Listing(
                source=self.source,
                section=section,
                row=str(t.get("row") or t.get("r") or "") or None,
                quantity=int(t.get("quantity") or t.get("q") or 1),
                listed_price=float(price),
                url=t.get("url") or event_url,
            ))
        log.info("[vividseats] parsed %d listings", len(listings))
        return listings
