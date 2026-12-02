import importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location("scraper",Path("scripts/scrape_bushbreaks.py"))
s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
def test_simbavati_rate_page_dates_and_url():
    url="https://www.bushbreaks.co.za/rates/simbavati-river-lodge-05-01-2027-to-28-02-2027-b6-promo/"
    title="Simbavati River Lodge | 05-01-2027 to 28-02-2027 | B6 - Promo"
    d=s.record(url,title,title,"Simbavati River Lodge\nAccommodation Options\nB6 Promo")
    assert d["name"]=="Simbavati River Lodge"
    assert d["stay_start"]=="2027-01-05" and d["stay_end"]=="2027-02-28"
    assert d["source_url"]==url and d["price_from_zar"] is None
def test_missing_price_not_guessed():
    d=s.record("https://www.bushbreaks.co.za/rates/example/","Example Lodge | Promo","Example Lodge","Accommodation Options")
    assert d["price_from_zar"] is None and d["discount_percent"] is None
