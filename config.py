"""
Central configuration for the World Cup Final ticket watcher.

Everything you'd want to tweak lives here so the scraper logic stays clean.
"""

# --- What we're hunting for -------------------------------------------------

# Price ceiling, in USD. A listing qualifies only if its LISTED price (the
# number the site advertises, before any checkout fees) is strictly below this.
PRICE_CEILING = 13_000.00

# We only care about the lower bowl: 100-level sections. Sections on these
# sites come through as strings like "Section 112", "112", "C133", etc.
# We treat a listing as "100s" if a 3-digit section number in [100, 199] appears.
SECTION_MIN = 100
SECTION_MAX = 199

# --- Sources ----------------------------------------------------------------
#
# Each target is one event page on one site. You fill in the real event URLs
# once the Final's matchup is set / the pages are live. The `enabled` flag lets
# you turn a flaky source off without deleting it.
#
TARGETS = [
    {
        "source": "tickpick",
        "event_url": "https://www.tickpick.com/buy-fifa-world-cup-26-final-match-104-tickets-metlife-stadium-7-19-26-3pm/6250040/",
        "enabled": True,
    },
    {
        "source": "vividseats",
        "event_url": "https://www.vividseats.com/world-cup-soccer-tickets-hard-rock-stadium-7-19-2026--sports-soccer/production/5080877",
        "enabled": True,
    },
]

# --- Runtime knobs ----------------------------------------------------------

# Path to the SQLite file used for de-duplication. In GitHub Actions we persist
# this via the cache action (see the workflow) so alerts don't re-fire.
DB_PATH = "seen.sqlite3"

# Network politeness / resilience.
REQUEST_TIMEOUT = 20          # seconds per HTTP request
RETRIES = 3                   # attempts per source before giving up
RETRY_BACKOFF = 2.0           # seconds, multiplied by attempt number

# A realistic browser UA reduces trivial blocking. This is a courtesy, not a
# cloak: these sites' ToS restrict scraping, so keep volume low and humane.
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)
