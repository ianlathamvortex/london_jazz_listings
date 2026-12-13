"""
scraper_rcm.py — Royal College of Music, South Kensington (Jazz category)
Source: https://www.rcm.ac.uk/events/?filters=1&category=Jazz ; detail pages /events/details/?id=N
Cadence: monthly.
"""
import re
import sys
from datetime import datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import requests
from bs4 import BeautifulSoup
from utils import gig, load, save, merge_gigs, is_future

BASE = "https://www.rcm.ac.uk"
LIST = BASE + "/events/?filters=1&category=Jazz"
UA = {"User-Agent": "Mozilla/5.0"}
MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july",
     "august", "september", "october", "november", "december"], 1)}


def _time(s):
    m = re.search(r"(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)", s, re.I)
    if not m:
        return ""
    h = int(m.group(1)) % 12 + (12 if m.group(3).lower() == "pm" else 0)
    return f"{h:02d}:{m.group(2) or '00'}"


def _detail(path):
    url = BASE + path if path.startswith("/") else path
    try:
        r = requests.get(url, headers=UA, timeout=25)
        s = BeautifulSoup(r.text, "html.parser")
    except Exception:
        return None
    h1 = s.find("h1")
    for x in s(["script", "style", "nav", "footer", "header"]):
        x.decompose()
    t = re.sub(r"\s+", " ", s.get_text(" ", strip=True))
    title = h1.get_text(" ", strip=True) if h1 else ""
    d = re.search(r"Dates?\s+(\d{1,2})\s+([A-Za-z]+)\s+(\d{4}),?\s*([0-9.:]+\s*[ap]m)?", t)
    if not title or not d or d.group(2).lower() not in MONTHS:
        return None
    date = f"{d.group(3)}-{MONTHS[d.group(2).lower()]:02d}-{int(d.group(1)):02d}"
    v = re.search(r"Venue\s+(.+?)\s+Tickets", t)
    p = re.search(r"Tickets\s+(Free|From\s+£[\d.,]+)", t, re.I)
    return {"title": title, "date": date, "time": _time(d.group(4) or ""),
            "venue": v.group(1).strip() if v else "", "price": p.group(1) if p else "", "url": url}


def scrape():
    try:
        s = BeautifulSoup(requests.get(LIST, headers=UA, timeout=30).text, "html.parser")
    except Exception as e:
        print(f"  RCM list failed: {e}")
        return []
    paths = sorted({a["href"] for a in s.select('a[href*="details/?id="]')})
    out = []
    for p in paths:
        e = _detail(p)
        if not e or not is_future(e["date"]):
            continue
        free = e["price"].lower() == "free"
        g = gig(artist_name=e["title"], venue_name="Royal College of Music", date=e["date"],
                start_time=e["time"], price_from="Free" if free else e["price"].replace("From ", ""),
                ticket_url=e["url"], source_url=e["url"], stage=e["venue"],
                zone="Central", neighbourhood="South Kensington",
                format_tags="Concert Hall", genre_tier1="Contemporary Jazz",
                venue_tier="2", nearest_tube="South Kensington")
        out.append(g)
    print(f"  RCM: {len(out)} jazz events")
    return out


def run():
    gigs = scrape()
    if gigs:
        merged, added = merge_gigs(load("gigs"), gigs)
        save("gigs", merged)
        print(f"  Added {added} new RCM gigs")


if __name__ == "__main__":
    for g in scrape():
        print(g["date"], g["start_time"], g["artist_name"], "|", g["stage"], "|", g["price_from"])
