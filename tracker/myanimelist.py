"""Adds MyAnimeList covers, ratings and genres, through Jikan: a public API without keys."""

import json
import re
import time
import unicodedata
from difflib import SequenceMatcher
from urllib.parse import urlencode

from . import Blocked
from .schema import GENRES, is_cover
from .web import JIKAN_URL, fetch_text

MIN_SIMILARITY = 0.8
MAX_LOOKUPS = 80  # Per run. The rest waits for the next one.
MAX_FAILURES = 3  # After that, the service is considered down.
DELAY = 1.1  # Seconds between requests. Jikan allows 60 per minute.


def split_name(name):
    """Split "Title 2nd Season Part 3" into ("title", 2, 3)."""
    name = unicodedata.normalize("NFKC", name[:200]).casefold()
    name = re.sub(r"([0-9]+)(?:st|nd|rd|th) season", r"season \1", name)
    numbers = []
    for word in ("season|saison", "part|partie"):
        match = re.search(rf"\b(?:{word}) ([0-9]{{1,3}})\b", name)
        numbers.append(int(match.group(1)) if match else 1)
        if match:
            name = name[: match.start()] + name[match.end():]
    return " ".join(re.findall(r"\w+", name)), *numbers


def similarity(name, wanted):
    """Score a name. A close title is required, then the right season wins."""
    title, season, part = split_name(name)
    wanted_title, wanted_season, wanted_part = split_name(wanted)
    ratio = SequenceMatcher(None, wanted_title, title).ratio()
    if ratio < MIN_SIMILARITY:
        return 0
    return ratio + 2 * (season == wanted_season) + (part == wanted_part)


def best_match(results, wanted):
    """Return the search result closest to the wanted name, or None."""
    best, best_score = None, 0
    for result in results:
        score = max(similarity(name["title"], wanted) for name in result["titles"])
        if score > best_score:
            best, best_score = result, score
    return best


def read_details(result):
    """Keep only the allowed details of a search result."""
    cover = result["images"]["jpg"]["image_url"]
    rating = round(float(result["score"] or 0) / 2, 1)  # From 10 to 5 stars.
    names = {genre["name"] for genre in result["genres"] + result["themes"]}
    return {
        "cover": cover if is_cover(cover) else None,
        "rating": rating if 0 < rating <= 5 else None,
        "genres": [genre for genre in GENRES if genre in names],
    }


def look_up(anime):
    """Return the details of an anime's season, or {} if it is not found."""
    query = urlencode({"q": anime["title"], "limit": 20, "sfw": "true"})
    reply = fetch_text(f"{JIKAN_URL}?{query}", "application/json")
    try:
        match = best_match(json.loads(reply)["data"], f"{anime['title']} {anime['season']}")
        return read_details(match) if match else {}
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
        raise Blocked("the Jikan format changed") from None


def enrich(animes, changed):
    """Complete new or incomplete animes. An outage only delays this step."""
    failures = 0
    pending = [anime for anime in animes if anime in changed or not anime["cover"]]
    for anime in pending[:MAX_LOOKUPS]:
        try:
            anime.update(look_up(anime))
        except OSError:
            failures += 1
            if failures == MAX_FAILURES:
                print("::warning::Jikan is unavailable: covers will be added later")
                return
        time.sleep(DELAY)
