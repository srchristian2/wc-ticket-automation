"""
Live smoke test — use this once you have a real event URL to confirm the
scraper's selectors still match the site's current structure.

Usage:
    python scraper_smoketest.py tickpick   "https://www.tickpick.com/...event..."
    python scraper_smoketest.py vividseats "https://www.vividseats.com/...event..."

It prints how many listings came back and a few samples with their listed
prices, so you can eyeball whether section parsing looks right.
This is the file to run when results unexpectedly go empty — empty output here
means a selector/endpoint drifted (see the re-confirm notes in each scraper).
"""
import sys
import logging

from scrapers import get_scraper
from models import parse_section_number, qualifies

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    source, url = sys.argv[1], sys.argv[2]

    listings = get_scraper(source).fetch(url)
    print(f"\n{source}: {len(listings)} raw listings\n")

    for L in listings[:15]:
        L.section_number = parse_section_number(L.section)
        tag = "KEEP" if qualifies(L) else "drop"
        print(f"  [{tag}] sec={L.section!r:16} sec#={L.section_number} "
              f"listed=${L.listed_price:,.0f} x{L.quantity}")

    if not listings:
        print("  (empty — a selector/endpoint likely drifted; see scraper notes)")


if __name__ == "__main__":
    main()
