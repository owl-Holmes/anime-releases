"""Adds MyAnimeList details and dates, through Tenrai: a public API without keys."""

import json
import time
from itertools import chain
from urllib.parse import urlencode

from . import Blocked
from .matching import best_match
from .schema import GENRES, is_cover, is_date
from .source import other_titles
from .store import days_before
from .web import API_URL, fetch_text

MAX_LOOKUPS = 80  # Per run. The rest waits for the next one.
MAX_FAILURES = 3  # After that, the service is considered down.
DELAY = 1.1  # Seconds between requests, to stay polite.
MAX_GAP = 30  # Days between two episodes. Beyond, the numbering must be different.


def ask(address):
    """Return the data the API serves at an address."""
    time.sleep(DELAY)
    return json.loads(fetch_text(f"{API_URL}{address}", "application/json"))["data"]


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


def confirm_dates(anime, anime_id):
    """Replace estimated dates with the real ones, when they are known."""
    estimated = [episode for episode in anime["episodes"] if "estimated" in episode]
    if not estimated:
        return
    aired = {str(entry["mal_id"]): entry["aired"] for entry in ask(f"/{int(anime_id)}/episodes")}
    latest = anime["episodes"][0]["date"]
    for episode in estimated:
        # Only the day is known. Noon keeps it the same in most time zones.
        date = f"{str(aired.get(episode['number']))[:10]}T12:00:00Z"
        if is_date(date) and days_before(latest, MAX_GAP) < date < latest:
            episode["date"] = date
            del episode["estimated"]


def complete(anime, page):
    """Search an anime by its title, then by its other titles (often the English one)."""
    try:
        for title in chain([anime["title"]], other_titles(page)):
            query = urlencode({"q": title, "limit": 20, "sfw": "true"})
            match = best_match(ask(f"?{query}"), title, anime["season"])
            if match:
                anime.update(read_details(match))
                confirm_dates(anime, match["mal_id"])
                return
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError):
        raise Blocked("the MyAnimeList API has a new format") from None


def enrich(animes, changed, pages):
    """Complete new or incomplete animes. An outage only delays this step.

    ``pages`` gives the source page of each title.
    """
    failures = 0
    pending = [anime for anime in animes if anime in changed or not anime["cover"]]
    for anime in pending[:MAX_LOOKUPS]:
        try:
            complete(anime, pages.get(anime["title"], ""))
        except OSError:
            failures += 1
            if failures == MAX_FAILURES:
                print("::warning::The MyAnimeList API is unavailable: covers will be added later")
                return
