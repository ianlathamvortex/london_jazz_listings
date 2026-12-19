"""
scraper_ukjazznews.py — UK Jazz News weekly newsletter
Uses Playwright to bypass Cloudflare bot protection.
The newsletter listings page is publicly accessible — just needs a real browser.
"""
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from utils import gig, load, save, merge_gigs, clean_date, is_future, fetch
from browser import fetch_browser, PLAYWRIGHT_AVAILABLE

BASE_URL   = "https://ukjazznews.com"
NEWSLETTER = f"{BASE_URL}/newsletter-continued"

LONDON_VENUES = {
    "vortex": ("Vortex Jazz Club", "North", "Dalston"),
    "606": ("606 Club", "South West", "Chelsea / Lots Road"),
    "ronnie": ("Ronnie Scott's", "Central", "Soho"),
    "pizza express": ("PizzaExpress Jazz Club", "Central", "Soho"),
    "pheasantry": ("PizzaExpress The Pheasantry", "South West", "Chelsea / Lots Road"),
    "karamel": ("Karamel", "North", "Wood Green"),
    "barbican": ("Barbican Centre", "Central", "Barbican / City"),
    "southbank": ("Southbank Centre", "Central", "Barbican / City"),
    "south bank": ("Southbank Centre", "Central", "Barbican / City"),
    "cadogan": ("Cadogan Hall", "Central", "Whitehall / Westminster"),
    "wigmore": ("Wigmore Hall", "Central", "Piccadilly"),
    "royal albert": ("Royal Albert Hall", "Central", "Piccadilly"),
    "royal festival hall": ("Royal Festival Hall", "Central", "Barbican / City"),
    "queen elizabeth hall": ("Queen Elizabeth Hall", "Central", "Barbican / City"),
    "lauderdale": ("Lauderdale House", "North", "Highgate / Archway"),
    "world heart beat": ("World Heart Beat", "South West", "Nine Elms / Battersea"),
    "jazz café posk": ("Jazz Café POSK", "West", "Hammersmith"),
    "posk": ("Jazz Café POSK", "West", "Hammersmith"),
    "east side jazz": ("East Side Jazz Club", "East", "Leytonstone"),
    "highams park": ("Highams Park Jazz Club", "East", "Highams Park"),
    "bull's head": ("Bull's Head Barnes", "West / South West", "Barnes"),
    "bulls head": ("Bull's Head Barnes", "West / South West", "Barnes"),
    "crazy coqs": ("Crazy Coqs / Brasserie Zedel", "Central", "Piccadilly"),
    "brasserie zedel": ("Crazy Coqs / Brasserie Zedel", "Central", "Piccadilly"),
    "green note": ("Green Note", "North", "Camden"),
    "toulouse": ("Toulouse Lautrec", "South East", "Brixton"),
    "café oto": ("Café OTO", "North", "Dalston"),
    "cafe oto": ("Café OTO", "North", "Dalston"),
    "grow hackney": ("Grow Hackney", "East", "Hackney Wick"),
    "oliver's jazz": ("Oliver's Jazz Bar", "South East", "Greenwich"),
    "spice of life": ("Spice of Life", "Central", "Soho"),
    "king's place": ("King's Place", "Central", "Barbican / City"),
    "kings place": ("King's Place", "Central", "Barbican / City"),
    "hampstead jazz": ("Hampstead Jazz Club", "North", "Hampstead"),
    "haggerston": ("The Haggerston", "North", "Dalston"),
    "cockpit": ("The Cockpit", "North", "Camden"),
    "map studio": ("Map Studio Café", "North", "Kentish Town"),
    "ladbroke hall": ("Ladbroke Hall", "West", "Notting Hill / Ladbroke Grove"),
    "pollini": ("Pollini at Ladbroke Hall", "West", "Notting Hill / Ladbroke Grove"),
    "brunswick house": ("Brunswick House", "South West", "Nine Elms / Battersea"),
    "darby's": ("Darby's", "South West", "Nine Elms / Battersea"),
    "below stone nest": ("Below Stone Nest", "Central", "Soho"),
    "stone nest": ("Below Stone Nest", "Central", "Soho"),
    "one club row": ("One Club Row", "East", "Bethnal Green"),
    "night tales": ("Night Tales Loft", "East", "Hackney Wick"),
    "jazzlive": ("Jazzlive at The Crypt", "South East", "Camberwell"),
    "the crypt": ("Jazzlive at The Crypt", "South East", "Camberwell"),
    "orleans": ("Orleans Bar", "North", "Finsbury Park"),
    "george iv": ("George IV", "West", "Chiswick"),
    "drayton court": ("Drayton Court Hotel", "West", "Ealing"),
    "mamasaint": ("MaMaSaint", "South West", "Tooting"),
    "oval tavern": ("Oval Tavern", "South West", "Croydon"),
    "battersea barge": ("Battersea Barge", "South West", "Nine Elms / Battersea"),
    "piano smithfield": ("Piano Smithfield", "Central", "Barbican / City"),
    "syp": ("SYP City", "North", "Islington / Angel"),
    "jazz cafe": ("Jazz Café", "North", "Camden"),
    "koko": ("KOKO", "North", "Camden"),
    "union chapel": ("Union Chapel", "North", "Islington / Angel"),
    "earth hackney": ("EartH Theatre", "North", "Dalston"),
    "nw3": ("Various North London", "North", "Hampstead"),
    "clocktower": ("Croydon ClockTower Cafe", "South", "Croydon"),
    "clock tower": ("Croydon ClockTower Cafe", "South", "Croydon"),
    "jazz sanctuary": ("The Jazz Sanctuary", "South West", "Twickenham"),
    "the woodman": ("The Woodman", "North", "Highgate / Archway"),
    "bull and gate": ("Bull and Gate", "North", "Kentish Town"),
    "bull & gate": ("Bull and Gate", "North", "Kentish Town"),
    "methodist central hall": ("Methodist Central Hall", "Central", "Whitehall / Westminster"),
    "elgar room": ("Royal Albert Hall (Elgar Room)", "West", "Kensington"),
}

# Venues with their own dedicated scrapers - skip here to avoid duplicate/noisy entries
HAS_OWN_SCRAPER = {"Vortex Jazz Club", "Ronnie Scott's", "PizzaExpress Jazz Club",
                   "PizzaExpress The Pheasantry", "World Heart Beat", "Lauderdale House",
                   "Highams Park Jazz Club"}
# Always free entry -> free_entry.json
FREE_VENUES = {"Croydon ClockTower Cafe"}

OUTSIDE_M25 = [
    "worthing", "chichester", "guildford", "dorking", "betchworth",
    "rochester", "edinburgh", "manchester", "cardiff", "poole",
    "broadstairs", "faversham", "whitstable", "eastbourne",
    "haverhill", "lincoln", "market harborough", "cambridge arts",
    "burrough on the hill", "brentwood essex", "southend",
    "upwell", "swaffham", "cheltenham", "oxford", "bristol",
    "birmingham", "leeds", "liverpool", "glasgow", "brighton",
    "folkestone", "margate", "ramsgate", "deal", "sandwich",
    "hedsor", "chalfont", "loughton", "chichester", "bath ", "wokingham",
]


def _get_newsletter_urls() -> list[str]:
    """Build URLs for the most recent 4 Wednesday newsletters."""
    urls = []
    today = datetime.now()
    for weeks_back in range(4):
        days_back = (today.weekday() - 2) % 7 + (weeks_back * 7)
        wed = today - timedelta(days=days_back)
        month_name = wed.strftime("%B").lower()
        urls.append(f"{NEWSLETTER}/{wed.day}-{month_name}-{wed.year}/")
    return urls


def scrape() -> list:
    print("Scraping UK Jazz News...")

    results = []

    for url in _get_newsletter_urls():
        print(f"  Trying: {url}")
        soup = fetch(url)
        if not soup or len(soup.get_text(" ", strip=True)) < 500:
            soup = fetch_browser(url, wait_for="article, .entry-content, .post-content") if PLAYWRIGHT_AVAILABLE else None
        if not soup:
            continue

        # Check we got actual content
        text = soup.get_text(separator="\n", strip=True)
        if len(text) < 500:
            print(f"  Page too short ({len(text)} chars) — likely blocked")
            continue

        if "days and weeks ahead" not in text.lower() and "live gigs" not in text.lower():
            print(f"  No listings section found")
            continue

        page_results = _parse_newsletter(soup, url)
        if page_results:
            results.extend(page_results)
            print(f"  Parsed {len(page_results)} London gigs from {url}")
            break  # Found current newsletter

    # Deduplicate
    seen = set()
    unique = []
    for r in results:
        if r["gig_id"] not in seen:
            unique.append(r)
            seen.add(r["gig_id"])

    print(f"  Total UK Jazz News: {len(unique)} London gigs")
    return unique


def _parse_newsletter(soup, source_url: str) -> list:
    results = []
    text = soup.get_text(separator="\n", strip=True)
    lines = [l.strip() for l in text.split("\n") if l.strip()]

    # Find "Days and Weeks Ahead" section
    # The heading also appears in the page's top menu, so use the LAST occurrence
    start_idx = 0
    for i, line in enumerate(lines):
        if any(s in line.lower() for s in
               ["days and weeks ahead", "live gigs this week",
                "gigs this week", "days & weeks ahead"]):
            start_idx = i

    if start_idx == 0:
        print("  Could not find 'Days and Weeks Ahead' section")
        return []

    # Find end of section
    end_idx = len(lines)
    for i in range(start_idx + 1, len(lines)):
        if any(s in lines[i].lower() for s in
               ["residencies", "radio listings", "courses",
                "not timed", "live streamed", "read elsewhere",
                "news features", "album reviews"]):
            end_idx = i
            break

    gig_lines = lines[start_idx:end_idx]
    print(f"  Found listings section: {len(gig_lines)} lines")

    for line in gig_lines:
        if len(line) < 20 or _is_boilerplate(line):
            continue
        date = _extract_date(line)
        if not date or not is_future(date):
            continue
        venue_info = _identify_venue(line)
        if not venue_info or venue_info[0] in HAS_OWN_SCRAPER:
            continue
        venue_name, zone, hood = venue_info
        result = _parse_gig_line(line, date, venue_name, zone, hood, source_url)
        if result:
            results.append(result)

    return results


MONTHS_RE = ("January|February|March|April|May|June|July|August|September|October|November|December|"
             "Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Oct|Nov|Dec")


def _extract_date(line: str) -> str | None:
    """Date at the START of a gig line, e.g. 'Thursday, 17th December- ...'."""
    m = re.match(r"\s*(?:(?:Mon|Tues?|Wednes|Thurs?|Fri|Satur|Sun)(?:day)?\s*,?\s*)?"
                 r"(\d{1,2})(?:st|nd|rd|th)?\s+(" + MONTHS_RE + r")\b(?:\s+(\d{4}))?", line, re.I)
    if not m:
        return None
    day, mon, year = m.group(1), m.group(2), m.group(3)
    now = datetime.now()
    if not year:
        year = str(now.year)
        try:
            d = datetime.strptime(f"{day} {mon[:3].title()} {year}", "%d %b %Y")
            if d < now - timedelta(days=60):
                year = str(now.year + 1)
        except ValueError:
            return None
    try:
        return clean_date(f"{day} {mon} {year}")
    except Exception:
        return None


def _identify_venue(line: str) -> tuple | None:
    line_lower = line.lower()
    for outside in OUTSIDE_M25:
        if outside in line_lower:
            return None
    for keyword, venue_info in LONDON_VENUES.items():
        if keyword in line_lower:
            return venue_info
    # Catch London postcodes
    postcode_m = re.search(r"\b(N\d|NW\d|E\d|EC\d|SE\d|SW\d|W\d|WC\d)\b", line)
    if postcode_m:
        pc = postcode_m.group(1)
        zone, hood = _postcode_to_zone(pc)
        return (f"London Venue ({pc})", zone, hood)
    return None


def _postcode_to_zone(pc: str) -> tuple:
    mapping = {
        "N": ("North", "North London"), "NW": ("North", "North London"),
        "E": ("East", "East London"), "EC": ("Central", "Barbican / City"),
        "SE": ("South East", "South East London"),
        "SW": ("South West", "South West London"),
        "W": ("West", "West London"), "WC": ("Central", "Covent Garden"),
    }
    for prefix in ["NW","SW","SE","EC","WC","N","E","W"]:
        if pc.startswith(prefix):
            return mapping.get(prefix, ("Central", "London"))
    return ("Central", "London")


def _parse_gig_line(line, date, venue_name, zone, hood, source_url):
    artist = ""
    body = re.sub(r"^\s*(?:\w+day\s*,?\s*)?\d{1,2}(?:st|nd|rd|th)?\s+\w+(?:\s+\d{4})?[^–\-]{0,30}?[–\-]\s*", "", line, count=1)
    m0 = re.match(r"(.+?)\s+(?:are|is|at|@)\s+", body, re.I)
    if m0 and len(m0.group(1)) >= 3:
        artist = m0.group(1).strip(" ,–-")

    # Pattern: "Thursday 11 June – John Smith Quartet are at Vortex"
    # or just: "John Smith Quartet are at Vortex, N16, 7.30pm"
    patterns = [
        r"[–\-]\s+(.+?)\s+(?:are|is)\s+at\b",
        r"[–\-]\s+(.+?)\s+at\s+(?:the\s+)?(?:" +
        "|".join(re.escape(k) for k in list(LONDON_VENUES.keys())[:30]) + ")",
    ]
    for pattern in ([] if artist else patterns):
        m = re.search(pattern, line, re.IGNORECASE)
        if m:
            artist = m.group(1).strip()
            break

    # Fallback: text before venue keyword
    if not artist:
        for keyword in LONDON_VENUES:
            idx = line.lower().find(keyword)
            if idx > 5:
                before = line[:idx].strip()
                before = re.sub(
                    r"^.*?(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)"
                    r"\s+\d+\w*\s+\w+\s*[–\-]\s*",
                    "", before, flags=re.IGNORECASE
                ).strip()
                before = re.sub(r"\s+(?:are|is|–|-)\s*$", "", before).strip()
                if before and len(before) > 2:
                    artist = before
                    break

    if not artist or len(artist) < 3:
        return None

    artist = re.sub(r"\s+(?:are|is)\s*$", "", artist).strip().rstrip("–-,").strip()
    # strip leading time ranges, e.g. "6.30pm – 8.30pm – ACT NAME"
    artist = re.sub(r"^(?:\d{1,2}(?:[.:]\d{2})?\s*(?:am|pm)?\s*[–\-to]*\s*)+(?=[A-Za-z“\"'])", "", artist, flags=re.I).strip()
    # "The Elgar Room Royal Albert Hall ...: Act" -> take the act after the colon
    if artist.lower().startswith("the elgar room") and ":" in line:
        artist = line.split(":", 1)[1].split(" – ")[0].strip()

    # Clean up leading date fragments
    artist = re.sub(
        r"^(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)"
        r"\s+\d+\w*\s+\w+\s*[–\-]\s*",
        "", artist, flags=re.IGNORECASE
    ).strip()

    if not artist or len(artist) < 3:
        return None

    start = _start_time(line)
    special = ""
    if "album launch" in line.lower():
        special = "Album launch"
    elif "birthday" in line.lower():
        special = "Birthday celebration"
    elif "farewell" in line.lower():
        special = "Farewell"

    return gig(
        artist_name=artist,
        venue_name=venue_name,
        date=date,
        start_time=start,
        price_from="Free" if venue_name in FREE_VENUES else "",
        source_url=source_url,
        ticket_url="",
        zone=zone,
        neighbourhood=hood,
        format_tags="Jazz Club",
        genre_tier1="Contemporary Jazz",
        special_occasion=special,
    )


def _start_time(line: str) -> str:
    if re.search(r"12\s*noon", line, re.I):
        return "12:00"
    m = re.search(r"(\d{1,2})(?:[.:](\d{2}))?\s*(am|pm)", line, re.I)
    if not m:
        return ""
    h = int(m.group(1)) % 12 + (12 if m.group(3).lower() == "pm" else 0)
    return f"{h:02d}:{m.group(2) or '00'}"


def _is_boilerplate(line: str) -> bool:
    skip = [
        "read more", "book now", "find out more", "newsletter",
        "subscribe", "contact", "privacy", "cookie", "uk jazz news",
        "©", "powered by", "sign up", "advertisement", "advertise",
        "click here", "days and weeks ahead",
    ]
    line_lower = line.lower()
    return any(s in line_lower for s in skip)


def run():
    new_gigs = scrape()
    if not new_gigs:
        print("  No gigs found")
        return
    free = [g for g in new_gigs if g["venue_name"] in FREE_VENUES]
    paid = [g for g in new_gigs if g["venue_name"] not in FREE_VENUES]
    if paid:
        merged, added = merge_gigs(load("gigs"), paid)
        save("gigs", merged)
        print(f"  Added {added} new gigs from UK Jazz News")
    if free:
        existing = load("free_entry")
        have = {(e.get("artist_name"), e.get("date"), e.get("venue_name")) for e in existing}
        n = 0
        for g in free:
            if (g["artist_name"], g["date"], g["venue_name"]) in have:
                continue
            e = dict(g)
            e["entry_id"] = "free-" + g["gig_id"]
            e["event_name"] = g["artist_name"]
            e["booking_url"] = ""
            e["free_entry_type"] = "Free"
            existing.append(e); n += 1
        save("free_entry", existing)
        print(f"  Added {n} new free UK Jazz News events")


if __name__ == "__main__":
    run()
