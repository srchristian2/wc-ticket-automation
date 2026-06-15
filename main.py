"""
Entry point. Run with:  python main.py

Flow:
  for each enabled target:
      scrape raw listings
      parse section number
      keep only 100s-section listings under the price ceiling
  drop anything we've already alerted on (SQLite)
  email the rest as one digest
"""
from __future__ import annotations

import logging

import config
from scrapers import get_scraper
from models import parse_section_number, qualifies
from store import SeenStore
import notifier

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("main")


def collect_qualifying() -> list:
    qualifying = []
    for target in config.TARGETS:
        if not target.get("enabled"):
            continue
        source = target["source"]
        try:
            scraper = get_scraper(source)
            raw = scraper.fetch(target["event_url"])
        except Exception as exc:  # noqa: BLE001 - one bad source shouldn't kill the run
            log.error("source '%s' failed entirely: %s", source, exc)
            continue

        for L in raw:
            L.section_number = parse_section_number(L.section)
            if qualifies(L):
                qualifying.append(L)

        log.info("[%s] %d raw -> %d qualifying", source, len(raw),
                 sum(1 for L in qualifying if L.source == source))
    return qualifying


def main() -> None:
    qualifying = collect_qualifying()

    store = SeenStore()
    fresh = []
    for L in qualifying:
        fp = L.fingerprint()
        if store.is_new(fp):
            store.mark(fp)
            fresh.append(L)
    store.close()

    log.info("%d qualifying, %d new since last run", len(qualifying), len(fresh))
    notifier.notify(fresh)


if __name__ == "__main__":
    main()
