"""Adds covers, ratings and genres from the official MyAnimeList API."""

import json
import re
import time
import unicodedata
import urllib.error
from difflib import SequenceMatcher
from urllib.parse import urlencode

from . import Blocked
from .schema import GENRES, is_cover
from .web import MAL_URL, fetch_text

MIN_SIMILARITY = 0.8
MAX_LOOKUPS = 80  # Per run. The rest waits for the next one.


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
        others = result.get("alternative_titles") or {}
        names = [result["title"], others.get("en"), *(others.get("synonyms") or [])]
        score = max(similarity(name, wanted) for name in names if name)
        if score > best_score:
            best, best_score = result, score
    return best


def read_details(result):
    """Keep only the allowed details of a search result."""
    cover = (result.get("main_picture") or {}).get("medium") or ""
    cover = cover.replace("https://api-cdn.", "https://cdn.", 1)
    mean = result.get("mean")
    genres = [genre["name"] for genre in result.get("genres") or []]
    return {
        "cover": cover if is_cover(cover) else None,
        "rating": round(float(mean) / 2, 1) if mean else None,  # From 10 to 5 stars.
        "genres": [genre for genre in genres if genre in GENRES],
    }


def look_up(anime, client_id):
    """Return the details of an anime's season, or {} if it is not found."""
    query = urlencode({
        "q": anime["title"][:64],
        "limit": 20,
        "fields": "alternative_titles,mean,genres,main_picture",
    })
    reply = fetch_text(f"{MAL_URL}?{query}", "application/json", {"X-MAL-CLIENT-ID": client_id})
    try:
        results = [item["node"] for item in json.loads(reply)["data"]]
        match = best_match(results, f"{anime['title']} {anime['season']}")
        return read_details(match) if match else {}
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
        raise Blocked("the MyAnimeList format changed") from None


def enrich(animes, changed, client_id):
    """Complete new or incomplete animes. An outage only delays this step."""
    if not client_id:
        print("::warning::No MAL_CLIENT_ID secret: covers, ratings and genres are skipped")
        return
    pending = [anime for anime in animes if anime in changed or not anime["cover"]]
    for anime in pending[:MAX_LOOKUPS]:
        try:
            anime.update(look_up(anime, client_id))
        except urllib.error.HTTPError as error:
            if error.code != 400:  # 400 means the title is too short to search.
                print(f"::warning::MyAnimeList answered with status {error.code}")
                return
        except OSError:
            print("::warning::MyAnimeList is unreachable")
            return
        time.sleep(1)
