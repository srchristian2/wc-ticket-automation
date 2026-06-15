"""Scraper registry: maps a source name to its scraper class."""
from scrapers.tickpick import TickPickScraper
from scrapers.vividseats import VividSeatsScraper

# Gametime is scaffolded but disabled in config until you wire its endpoint.
# Add its class here when ready.
REGISTRY = {
    TickPickScraper.source: TickPickScraper,
    VividSeatsScraper.source: VividSeatsScraper,
}


def get_scraper(source: str):
    try:
        return REGISTRY[source]()
    except KeyError:
        raise ValueError(f"No scraper registered for source '{source}'")
