# Bush Break Deal Finder

Static GitHub Pages front end plus a scheduled Playwright collector.

## Changes
- Replaces the hardcoded JavaScript array with `data/deals.json`.
- Retains multiple independent offers for the same lodge: records are keyed by source URL, not property name.
- Keeps the existing 114-row manually curated snapshot as seed data and adds the separately verified Simbavati B6 promotion (5 Jan–28 Feb 2027).
- Adds a collector that starts from Specials and Last Minute Deals, follows linked `/rates/` and `/listing/` pages, and checks common WordPress sitemap locations.
- Adds a daily GitHub Actions workflow.
- Unknown prices, discounts and conditions remain blank rather than being fabricated.

## Deploy to GitHub Pages
1. Upload the *contents* of this folder to the root of your GitHub repository.
2. Confirm the entry file is named `index.html`.
3. Repository Settings → Pages → Deploy from a branch → `main` → `/ (root)`.
4. Settings → Actions → General → Workflow permissions: enable **Read and write permissions**.
5. Actions → Update BushBreaks deals → Run workflow to test collection manually.

## Run locally
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m playwright install chromium
python scripts/scrape_bushbreaks.py
```

## Important limitations
This is a first-pass crawler, not a guarantee that every BushBreaks offer is discoverable. It crawls links exposed on the two known index pages and common WordPress sitemap locations. If more rate pages are exposed only through hidden APIs, pagination, forms or scripts, a site-specific adapter will be needed after inspecting those mechanisms. The collector currently adds/updates discovered URLs but deliberately does not delete older records; stale offers require a separate expiry/validation policy. Review BushBreaks terms and robots.txt, respect access restrictions and crawl gently.

The initial dataset contains the old curated snapshot plus the identified Simbavati B6 page. The separate Simbavati entry has unknown price/discount fields because those details were not verified from the page content available.
