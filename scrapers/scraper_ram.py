"""
scraper_ram.py — Royal Academy of Music, Marylebone (jazz events)
ram.ac.uk blocks automated requests, so events are read from scrapers/ram_programme.json,
which is refreshed by hand monthly (browser read of ram.ac.uk/whats-on, Jazz filter).
Cadence: monthly.
"""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from utils import gig, load, save, merge_gigs, is_future

PROGRAMME = Path(__file__).parent / "ram_programme.json"


def scrape():
    try:
        events = json.loads(PROGRAMME.read_text(encoding="utf-8")).get("events", [])
    except Exception as e:
        print(f"  RAM programme unreadable: {e}")
        return []
    out = []
    for e in events:
        if not is_future(e["date"]):
            continue
        out.append(gig(artist_name=e["title"], venue_name="Royal Academy of Music", date=e["date"],
                       start_time=e.get("start_time", ""), ticket_url=e["url"], source_url=e["url"],
                       description=e.get("description", ""), zone="Central", neighbourhood="Marylebone",
                       format_tags="Concert Hall", genre_tier1="Contemporary Jazz",
                       venue_tier="2", nearest_tube="Baker Street"))
    print(f"  RAM: {len(out)} jazz events")
    return out


def run():
    gigs = scrape()
    if gigs:
        merged, added = merge_gigs(load("gigs"), gigs)
        save("gigs", merged)
        print(f"  Added {added} new Royal Academy gigs")


if __name__ == "__main__":
    for g in scrape():
        print(g["date"], g["start_time"], g["artist_name"])
