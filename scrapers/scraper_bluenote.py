"""
scraper_bluenote.py — Blue Note London, 42-49 St Martin's Lane, Covent Garden (opened Sept 2026)
Source: https://www.bluenotejazz.com/london/shows/?calendar_view&month=M&yr=YYYY
Monthly calendar pages list every show (title, time(s), link). Cadence: weekly.
"""
import re
import sys
from datetime import datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import requests
from bs4 import BeautifulSoup
from utils import gig, load, save, merge_gigs, is_future

VENUE = "Blue Note London"
BASE = "https://www.bluenotejazz.com/london/shows/"
UA = {"User-Agent": "Mozilla/5.0"}
MONTHS_AHEAD = 6


def _t24(s):
    m = re.search(r"(\d{1,2}):(\d{2})\s*(AM|PM)", s, re.I)
    if not m:
        return ""
    h = int(m.group(1)) % 12 + (12 if m.group(3).upper() == "PM" else 0)
    return f"{h:02d}:{m.group(2)}"


def scrape():
    out, now = [], datetime.now()
    for i in range(MONTHS_AHEAD):
        y, m = now.year + (now.month - 1 + i) // 12, (now.month - 1 + i) % 12 + 1
        try:
            r = requests.get(f"{BASE}?calendar_view&month={m}&yr={y}", headers=UA, timeout=25)
            soup = BeautifulSoup(r.text, "html.parser")
        except Exception as e:
            print(f"  Blue Note {y}-{m:02d} failed: {e}")
            continue
        for w in soup.select(".day-wrap"):
            h = w.find("h3")
            dm = re.match(r"\s*(\d{1,2})\b", w.parent.get_text(" ", strip=True)) if w.parent else None
            if not h or not dm:
                continue
            title = h.get_text(" ", strip=True)
            date = f"{y}-{m:02d}-{int(dm.group(1)):02d}"
            if not title or not is_future(date):
                continue
            times = [t.get_text(strip=True) for t in w.select("time")]
            a = h.find("a")
            link = a.get("href", "") if a else ""
            g = gig(artist_name=title, venue_name=VENUE, date=date,
                    start_time=_t24(times[0]) if times else "",
                    price_full_text=("Two shows: " + " & ".join(times)) if len(times) > 1 else "",
                    ticket_url=link, source_url=f"{BASE}?calendar_view&month={m}&yr={y}",
                    zone="Central", neighbourhood="Covent Garden",
                    format_tags="Club", genre_tier1="Contemporary Jazz",
                    venue_tier="1", nearest_tube="Covent Garden")
            out.append(g)
    print(f"  Blue Note London: {len(out)} shows")
    return out


def run():
    gigs = scrape()
    if gigs:
        merged, added = merge_gigs(load("gigs"), gigs)
        save("gigs", merged)
        print(f"  Added {added} new Blue Note London gigs")


if __name__ == "__main__":
    for g in scrape()[:40]:
        print(g["date"], g["start_time"], g["artist_name"], "|", g["ticket_url"][-30:])
