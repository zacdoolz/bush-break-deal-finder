"""Discover BushBreaks deal pages and retain one record per unique source URL."""
from __future__ import annotations
import json, re, hashlib, logging
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse
from playwright.sync_api import sync_playwright

ROOT="https://www.bushbreaks.co.za/"
SEEDS=["specials/","last-minute-deals/"]
OUT=Path("data/deals.json")
LOG=logging.getLogger("bushbreaks")
DATE=re.compile(r"(?<!\d)(\d{1,2})[-/](\d{1,2})[-/](20\d{2})(?!\d)")
PRICE=re.compile(r"R\s?([\d,]+(?:\.\d{2})?)",re.I)
DISCOUNT=re.compile(r"Save\s+(\d{1,2})\s*%",re.I)
REGIONS={"eastern cape":"EC","free state":"FS","greater kruger":"GK","gauteng":"GP","kwa zulu natal":"KZ","limpopo":"LP","mpumalanga":"MP","north west":"NW","western cape":"WC"}
def clean(s): return re.sub(r"\s+"," ",s or "").strip()
def record(url,title,heading,body):
    # Rate page title pattern: Lodge | DD-MM-YYYY to DD-MM-YYYY | Offer name.
    title,heading,body=clean(title),clean(heading),clean(body)
    name=(title.split("|")[0].strip() if "/rates/" in url else (heading or title.split("|")[0].strip()))
    if not name or len(name)>120: return None
    matches=DATE.findall(title)
    if len(matches)<2: matches=DATE.findall(body[:6000])
    dates=[]
    for d,m,y in matches:
        try: dates.append(datetime(int(y),int(m),int(d)).date().isoformat())
        except ValueError: pass
    p=PRICE.search(body); disc=DISCOUNT.search(body); low=body.lower(); region=next((v for k,v in REGIONS.items() if k in low),None)
    terms=[]
    for line in body.splitlines():
        line=clean(line)
        if line and re.search(r"promo|special|min(?:imum)?\s+\d+\s+nights?|excluding|excludes|SADC|midweek|last minute",line,re.I) and line not in terms: terms.append(line)
    key=hashlib.sha1(url.encode()).hexdigest()[:14]
    return {"id":"bb-"+key,"name":name,"region_code":region,"price_from_zar":int(p.group(1).replace(",","")) if p else None,"discount_percent":int(disc.group(1)) if disc else None,"stay_start":dates[0] if len(dates)>1 else None,"stay_end":dates[1] if len(dates)>1 else None,"booking_window_days":None,"conditions":" · ".join(terms)[:500],"source_url":url,"source_type":"scraped_rate_page" if "/rates/" in url else "scraped_listing","last_checked":datetime.now(timezone.utc).isoformat()}
def main():
    logging.basicConfig(level=logging.INFO,format="%(levelname)s %(message)s")
    OUT.parent.mkdir(exist_ok=True); old=json.loads(OUT.read_text()) if OUT.exists() else {"deals":[]}
    # URL-keyed merge means separate promotions for one property are never merged.
    records={d["source_url"]:d for d in old.get("deals",[]) if d.get("source_url")}
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True); page=browser.new_page()
        queue=[urljoin(ROOT,x) for x in SEEDS]
        sitemap_queue=[urljoin(ROOT,x) for x in ["wp-sitemap.xml","sitemap_index.xml","sitemap.xml"]]
        seen_sitemaps=set(); candidate_urls=set(); visited_pages=set()
        # Follow sitemap indexes to their child sitemaps (bounded to avoid runaway crawling).
        while sitemap_queue and len(seen_sitemaps)<30:
            sm=sitemap_queue.pop(0)
            if sm in seen_sitemaps: continue
            seen_sitemaps.add(sm)
            try:
                page.goto(sm,wait_until="domcontentloaded",timeout=30000)
                locs=[clean(x) for x in page.locator("loc").all_text_contents()]
                for loc in locs:
                    if not loc.startswith("http"): continue
                    if ".xml" in urlparse(loc).path.lower(): sitemap_queue.append(loc)
                    elif urlparse(loc).netloc.endswith("bushbreaks.co.za") and ("/rates/" in loc or "/listing/" in loc): candidate_urls.add(loc.rstrip("/")+"/")
            except Exception as e: LOG.info("Sitemap unavailable %s: %s",sm,e)
        # Visit index, listing and rate pages. Each discovered listing/rate page is
        # inspected for further links, which catches rate pages nested below lodges.
        while queue and len(visited_pages)<600:
            url=queue.pop(0).split("#")[0]
            if url in visited_pages: continue
            parsed=urlparse(url)
            if not parsed.netloc.endswith("bushbreaks.co.za"): continue
            is_seed=any(url.rstrip("/").endswith(x.rstrip("/")) for x in SEEDS)
            if not is_seed and not ("/rates/" in parsed.path or "/listing/" in parsed.path): continue
            visited_pages.add(url)
            try:
                page.goto(url,wait_until="domcontentloaded",timeout=45000)
                page.wait_for_timeout(350)
                hrefs=page.locator("a[href]").evaluate_all("els=>els.map(a=>a.href)")
                for href in hrefs:
                    u=urljoin(ROOT,href).split("#")[0].rstrip("/")+"/"
                    if urlparse(u).netloc.endswith("bushbreaks.co.za") and ("/rates/" in u or "/listing/" in u):
                        candidate_urls.add(u)
                        if u not in visited_pages: queue.append(u)
                if "/rates/" in parsed.path or "/listing/" in parsed.path:
                    title=page.title(); heading=page.locator("h1").first.inner_text(timeout=3000) if page.locator("h1").count() else title
                    body=page.locator("body").inner_text(timeout=5000); item=record(url,title,heading,body)
                    if item: records[url]=item
                LOG.info("Inspected %s",url)
            except Exception as e: LOG.warning("Could not inspect %s: %s",url,e)
        browser.close()
    LOG.info("Inspected %d pages; found %d candidate offer URLs",len(visited_pages),len(candidate_urls))
    OUT.write_text(json.dumps({"generated_at":datetime.now(timezone.utc).isoformat(),"source":"BushBreaks index, listing and rate pages; unknown values remain null","deals":sorted(records.values(),key=lambda d:(d.get("name","").lower(),d.get("stay_start") or "",d.get("source_url","")))},indent=2,ensure_ascii=False)+"\n")
    LOG.info("Wrote %d unique URL records",len(records))
if __name__=="__main__": main()
