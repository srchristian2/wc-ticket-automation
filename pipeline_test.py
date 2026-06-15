"""
Offline pipeline test — no network.

Feeds synthetic listings through the exact same scoring + filter + de-dup +
notify path as main.py, so you can confirm the logic before pointing it at
live event URLs. Run:  python pipeline_test.py
"""
import logging

import config
from models import Listing, parse_section_number, qualifies
from store import SeenStore
import notifier

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

# Force a clean DB for the test so results are deterministic.
config.DB_PATH = "test_seen.sqlite3"
import os
if os.path.exists(config.DB_PATH):
    os.remove(config.DB_PATH)

FAKE = [
    # listed 12,500, section 112 -> QUALIFIES
    Listing("tickpick",   "Section 112", "10", 2, 12_500.0, "https://tp/112"),
    # listed 12,650, section 133 -> QUALIFIES
    Listing("vividseats", "133",          "5", 1, 12_650.0, "https://vs/133"),
    # listed 13,225 -> at/over ceiling, REJECT
    Listing("vividseats", "120",          "2", 1, 13_225.0, "https://vs/120"),
    # section 232 (200-level) -> wrong section, REJECT
    Listing("tickpick",   "Section 232", "1", 4,  9_000.0, "https://tp/232"),
    # GA floor, no section number -> REJECT
    Listing("tickpick",   "Floor GA",     None, 2, 8_000.0, "https://tp/ga"),
]

print("\n--- scoring each fake listing ---")
qualifying = []
for L in FAKE:
    L.section_number = parse_section_number(L.section)
    ok = qualifies(L)
    print(f"  {L.source:11} sec={L.section!r:14} "
          f"listed=${L.listed_price:>9,.0f} "
          f"sec#={L.section_number} -> {'KEEP' if ok else 'drop'}")
    if ok:
        qualifying.append(L)

print(f"\n{len(qualifying)} qualifying (expected 2)")

# De-dup: first run should alert on both; second run on none.
def run_dedup(label):
    store = SeenStore()
    fresh = [L for L in qualifying if store.is_new(L.fingerprint())]
    for L in fresh:
        store.mark(L.fingerprint())
    store.close()
    print(f"{label}: {len(fresh)} new")
    return fresh

print("\n--- de-dup behaviour ---")
first = run_dedup("run 1")
second = run_dedup("run 2")

print("\n--- notifier dry-run (run 1 digest) ---")
notifier.notify(first)

assert len(qualifying) == 2, "section/fee filtering broke"
assert len(first) == 2 and len(second) == 0, "de-dup broke"
print("\nALL ASSERTIONS PASSED ✅")
if os.path.exists(config.DB_PATH):
    os.remove(config.DB_PATH)
