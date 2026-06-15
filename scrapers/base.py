"""
Base scraper: shared HTTP session, retries, and the interface each
site-specific scraper implements.
"""
from __future__ import annotations

import time
import logging

import requests

import config
from models import Listing

log = logging.getLogger("scraper")


class BaseScraper:
    source: str = "base"

    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": config.USER_AGENT,
            "Accept": "application/json, text/html;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        })

    def _get(self, url: str, **kwargs) -> requests.Response:
        """GET with retries + backoff. Raises on final failure."""
        last_exc: Exception | None = None
        for attempt in range(1, config.RETRIES + 1):
            try:
                resp = self.session.get(url, timeout=config.REQUEST_TIMEOUT, **kwargs)
                resp.raise_for_status()
                return resp
            except Exception as exc:  # noqa: BLE001 - we want to retry on anything
                last_exc = exc
                wait = config.RETRY_BACKOFF * attempt
                log.warning("[%s] attempt %d/%d failed: %s (retrying in %.1fs)",
                            self.source, attempt, config.RETRIES, exc, wait)
                time.sleep(wait)
        assert last_exc is not None
        raise last_exc

    def fetch(self, event_url: str) -> list[Listing]:
        """Return raw (pre-fee) listings for one event page. Override me."""
        raise NotImplementedError
