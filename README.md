# WC Ticket Watch (prototype)

Monitors **2026 World Cup Final** resale listings on lighter-defense sites
(**TickPick**, **Vivid Seats**), filters to **100-level sections** under a
**$13,000** listed-price ceiling, de-duplicates, and **emails** you new matches.
Runs on a **GitHub Actions** cron.

## How it fits together

```
main.py
  ├─ scrapers/            one module per site; returns normalized Listing objects
  │    ├─ base.py         shared HTTP session + retries
  │    ├─ tickpick.py     internal listings JSON  (+ JSON-LD fallback)
  │    └─ vividseats.py   production listings JSON
  ├─ models.py            Listing dataclass, section parsing, price filter
  ├─ store.py             SQLite de-dup ("have I alerted on this already?")
  ├─ notifier.py          SMTP email (dry-run if SMTP_HOST unset)
  └─ config.py            ceiling, section range, fee model, target URLs
```

Per run: scrape → parse section → keep only 100s under the listed-price
ceiling → drop already-seen → email the rest as one digest.

## Test it now (no network, no email)

```bash
pip install -r requirements.txt
python pipeline_test.py     # proves filter + fee math + de-dup + email formatting
```

## Point it at real data

1. Put the Final's real event URLs in `config.TARGETS`.
2. Confirm the scrapers still match each site:
   ```bash
   python scraper_smoketest.py tickpick   "https://www.tickpick.com/...real-url..."
   python scraper_smoketest.py vividseats "https://www.vividseats.com/...real-url..."
   ```
   Empty output = a selector/endpoint drifted; fix spots are flagged in each
   scraper's docstring.

## Deploy on GitHub Actions

Push to a repo, then add these **Settings → Secrets → Actions**:

| Secret | Example | Notes |
|---|---|---|
| `SMTP_HOST` | `smtp.gmail.com` | leave unset to keep dry-run |
| `SMTP_PORT` | `465` | SSL |
| `SMTP_USER` | `you@gmail.com` | |
| `SMTP_PASS` | app password | **not** your login password |
| `ALERT_TO`  | `you@gmail.com` | where alerts go |

The workflow (`.github/workflows/watch.yml`) runs every 15 min and caches
`seen.sqlite3` between runs so you aren't re-alerted.

## Honest caveats

- **ToS / fragility.** TickPick and Vivid restrict scraping; keep volume low.
  Internal endpoints change without notice — when results dry up, re-run the
  smoke test and update the two flagged spots per scraper.
- **Scheduler drift.** GitHub's cron is best-effort and often late. For a
  genuinely time-critical drop, a small always-on VPS polling more frequently
  beats Actions — but Actions is the right call for a free prototype.
- **Listed price only.** The watcher matches on the price each site advertises,
  not the final checkout total — so a listing just under $13,000 may exceed it
  once the site adds service fees at checkout. Widen the ceiling if you want a
  buffer for fees.
- **Coverage.** This watches two sites by design. FIFA's official marketplace
  (where most Final inventory lives) is intentionally excluded — it needs an
  authenticated account and is the riskiest to automate.
```
