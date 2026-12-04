"""Reads MyAnimeList data through Tenrai, a public API without keys.

Tenrai is not trusted. Only the few values we need are kept, each one is checked, and a single
unexpected value stops the build. None of its free text is ever published: titles are only
compared, and the rest is numbers, dates, known genres and MyAnimeList image addresses.
"""

import json
import time
from urllib.parse import urlencode

from . import Blocked
from .schema import GENRES, is_cover, is_date
from .web import API_URL, fetch_text

IMAGE_SERVER = "https://cdn.myanimelist.net/"
MAX_REPLY = 500_000  # Bytes. Real replies stay under 150,000.
DELAY = 1.1  # Seconds between requests, to stay polite.


def expect(condition):
    """Raise ``Blocked`` if a value is not what Tenrai normally sends."""
    if not condition:
        raise Blocked("Tenrai sent unexpected data")


def is_integer(value, highest):
    """Accept whole numbers from 1 to the highest one. True and 1.0 are refused."""
    return type(value) is int and 1 <= value <= highest


def ask(address, read):
    """Return every entry served at an address, each one checked by ``read``."""
    time.sleep(DELAY)
    reply = fetch_text(f"{API_URL}{address}", "application/json", MAX_REPLY)
    try:
        entries = json.loads(reply)["data"]
        expect(isinstance(entries, list))
        return [read(entry) for entry in entries]
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
        raise Blocked("Tenrai has a new format") from None


def read_anime(entry):
    """Return the checked values of a search result."""
    titles = [title["title"] for title in entry["titles"]]
    cover = entry["images"]["jpg"]["image_url"]
    score = entry["score"]
    genres = {genre["name"] for genre in entry["genres"] + entry["themes"]}
    expect(is_integer(entry["mal_id"], 9_999_999))
    expect(type(entry["airing"]) is bool)
    expect(all(isinstance(title, str) for title in titles))
    expect(cover is None or cover.startswith(IMAGE_SERVER))
    expect(score is None or (type(score) in (int, float) and 0 <= score <= 10))
    return {
        "id": entry["mal_id"],
        "airing": entry["airing"],
        "titles": titles,
        "cover": cover if is_cover(cover) else None,
        "rating": round(score / 2, 1) if score else None,  # From 10 to 5 stars.
        "genres": [genre for genre in GENRES if genre in genres],
    }


def read_episode(entry):
    """Return the number of an episode, and the day it aired or None."""
    expect(is_integer(entry["mal_id"], 9_999))
    if entry["aired"] is None:
        return str(entry["mal_id"]), None
    # Only the day is known. Noon keeps it the same in most time zones.
    date = f"{entry['aired'][:10]}T12:00:00Z"
    expect(is_date(date))
    return str(entry["mal_id"]), date


def search(title):
    """Return the animes found for a title."""
    return ask(f"?{urlencode({'q': title, 'limit': 20, 'sfw': 'true'})}", read_anime)


def air_dates(anime_id):
    """Return the air date of each episode number."""
    return dict(ask(f"/{anime_id}/episodes", read_episode))
