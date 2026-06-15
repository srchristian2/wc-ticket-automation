"""
TickPick scraper.

Why TickPick is the friendliest DIY target:
  * It advertises "no buyer fees", so the listed price is close to the final
    checkout total.
  * Event pages embed structured data and it exposes an internal JSON endpoint
    for the per-listing seat data that powers the interactive map.

Two strategies, tried in order:
  1. Internal listings JSON. TickPick event pages load seat listings from an
     endpoint shaped like /listings/{eventId}. We discover {eventId} from the
     event page HTML, then hit the JSON directly. This gives section/row/qty/price.
  2. Fallback: JSON-LD (<script type="application/ld+json">) on the event page,
     which carries offer/price summary data if the listings endpoint changes.

IMPORTANT: site internals drift. The field names below reflect TickPick's
observed shape, but treat _extract_event_id() and the JSON keys as the two
spots to re-confirm if results come back empty. Run scraper_smoketest.py to
print what each step actually returns.
"""
from __future__ import annotations

import re
import json
import logging

from scrapers.base import BaseScraper
from models import Listing

log = logging.getLogger("scraper.tickpick")


class TickPickScraper(BaseScraper):
    source = "tickpick"

    # TickPick embeds the numeric event id in the page; this matches patterns
    # like "eventId":123456 or /listings/123456.
    _EVENT_ID_RE = re.compile(r'(?:"eventId"\s*:\s*|/listings/)(\d{4,})')

    def fetch(self, event_url: str) -> list[Listing]:
        html = self._get(event_url).text

        # --- DIAGNOSTIC: report what the page actually looks like -----------
        log.info("[DIAG tickpick] html length=%d", len(html))
        for marker in ['"eventId"', "/listings/", "__NEXT_DATA__",
                       "window.__", "application/ld+json", "listingsUrl",
                       '"sections"', '"price"', '"listings"']:
            log.info("[DIAG tickpick] marker %r count=%d", marker, html.count(marker))
        # Dump the first chunk of any __NEXT_DATA__ blob, where Next.js sites
        # usually stash the real listing data.
        m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',
                      html, flags=re.DOTALL)
        if m:
            blob = m.group(1)
            log.info("[DIAG tickpick] __NEXT_DATA__ length=%d", len(blob))
            log.info("[DIAG tickpick] __NEXT_DATA__ head: %s", blob[:1500])
        else:
            log.info("[DIAG tickpick] no __NEXT_DATA__ block found")
        # --------------------------------------------------------------------

        event_id = self._extract_event_id(html)
        log.info("[DIAG tickpick] extracted event_id=%r", event_id)
        if event_id:
            try:
                api = f"https://www.tickpick.com/listings/{event_id}"
                resp = self._get(api, headers={"Accept": "application/json"})
                log.info("[DIAG tickpick] listings endpoint status=%d len=%d head=%s",
                         resp.status_code, len(resp.text), resp.text[:1000])
                return self._fetch_from_listings_api(event_id, event_url)
            except Exception as exc:  # noqa: BLE001
                log.warning("listings API failed (%s); falling back to JSON-LD", exc)

        return self._fetch_from_jsonld(html, event_url)

    # --- strategy 1: internal listings JSON ---------------------------------

    def _extract_event_id(self, html: str) -> str | None:
        m = self._EVENT_ID_RE.search(html)
        return m.group(1) if m else None

    def _fetch_from_listings_api(self, event_id: str, event_url: str) -> list[Listing]:
        api = f"https://www.tickpick.com/listings/{event_id}"
        data = self._get(api, headers={"Accept": "application/json"}).json()

        # The endpoint returns a list of listing objects. Field names observed:
        #   s  -> section, r -> row, q -> quantity, p -> price (per ticket)
        # We defensively support both short and long key names.
        rows = data if isinstance(data, list) else data.get("listings", [])
        listings: list[Listing] = []
        for r in rows:
            section = str(r.get("s") or r.get("section") or "")
            price = r.get("p") or r.get("price")
            if price is None:
                continue
            listings.append(Listing(
                source=self.source,
                section=section,
                row=str(r.get("r") or r.get("row") or "") or None,
                quantity=int(r.get("q") or r.get("quantity") or 1),
                listed_price=float(price),
                # Deep-link back to the event with the section preselected.
                url=f"{event_url}?section={section}",
            ))
        log.info("[tickpick] listings API returned %d rows", len(listings))
        return listings

    # --- strategy 2: JSON-LD fallback ---------------------------------------

    def _fetch_from_jsonld(self, html: str, event_url: str) -> list[Listing]:
        blocks = re.findall(
            r'<script[^>]+type="application/ld\+json"[^>]*>(.*?)</script>',
            html, flags=re.DOTALL,
        )
        listings: list[Listing] = []
        for block in blocks:
            try:
                obj = json.loads(block)
            except json.JSONDecodeError:
                continue
            offers = obj.get("offers") if isinstance(obj, dict) else None
            if not offers:
                continue
            if isinstance(offers, dict):
                offers = [offers]
            for off in offers:
                price = off.get("price") or off.get("lowPrice")
                if price is None:
                    continue
                # JSON-LD rarely carries section; mark unknown so the section
                # filter can decide. This path is a safety net, not the goal.
                listings.append(Listing(
                    source=self.source,
                    section=str(off.get("name") or ""),
                    row=None,
                    quantity=1,
                    listed_price=float(price),
                    url=off.get("url") or event_url,
                ))
        log.info("[tickpick] JSON-LD fallback returned %d offers", len(listings))
        return listings
