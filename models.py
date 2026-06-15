"""
Shared data model and small helpers used across all scrapers.
"""
from __future__ import annotations

import re
import hashlib
from dataclasses import dataclass, field

import config


@dataclass
class Listing:
    """One ticket listing, normalized to a common shape across all sources."""
    source: str            # "tickpick" | "vividseats" | ...
    section: str           # raw section label as the site reports it
    row: str | None        # row, if the site exposes it
    quantity: int          # number of seats in the listing
    listed_price: float    # per-ticket price as the site advertises it
    url: str               # deep link the user can click to buy

    # Filled in by post-processing:
    section_number: int | None = field(default=None)

    def fingerprint(self) -> str:
        """
        Stable ID for de-duplication. We include price so that a price *change*
        on the same seat counts as a new, alert-worthy event (a re-list at a
        lower number is exactly what we want to hear about).
        """
        raw = f"{self.source}|{self.section}|{self.row}|{self.quantity}|{self.listed_price:.2f}"
        return hashlib.sha256(raw.encode()).hexdigest()[:16]


def parse_section_number(section_label: str) -> int | None:
    """
    Pull a 3-digit section number out of a messy label.

    "Section 112"  -> 112
    "112"          -> 112
    "C133"         -> 133
    "Club 232"     -> 232
    "Floor GA"     -> None
    """
    if not section_label:
        return None
    for match in re.findall(r"\d{3}", section_label):
        n = int(match)
        if 100 <= n <= 999:        # plausible stadium section
            return n
    return None


def qualifies(listing: Listing) -> bool:
    """A listing qualifies if it's a 100s-section seat under the price ceiling."""
    if listing.section_number is None:
        return False
    if not (config.SECTION_MIN <= listing.section_number <= config.SECTION_MAX):
        return False
    return listing.listed_price < config.PRICE_CEILING
