"""Reads MyAnimeList data through Tenrai, a public API without keys.

Tenrai is not trusted. Only the few values we need are kept, each one is checked, and a single
unexpected value stops the build. None of its free text is ever published: titles are only
compared, and the rest is numbers, known genres and MyAnimeList image addresses.
"""

import json
import time
from urllib.parse import urlencode

from . import Blocked
from .schema import GENRES, is_cover
from .web import API_URL, fetch_text

IMAGE_SERVER = "https://cdn.myanimelist.net/"
MAX_REPLY = 500_000  # Bytes. Real replies stay under 150,000.
DELAY = 1.1  # Seconds between requests, to stay polite.


def expect(condition):
    """Raise ``Blocked`` if a value is not what Tenrai normally sends."""
    if not condition:
        raise Blocked("Tenrai sent unexpected data")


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
    expect(type(entry["airing"]) is bool)
    expect(all(isinstance(title, str) for title in titles))
    expect(cover is None or cover.startswith(IMAGE_SERVER))
    expect(score is None or (type(score) in (int, float) and 0 <= score <= 10))
    return {
        "airing": entry["airing"],
        "titles": titles,
        "cover": cover if is_cover(cover) else None,
        "rating": round(score / 2, 1) if score else None,  # From 10 to 5 stars.
        "genres": [genre for genre in GENRES if genre in genres],
    }


def search(title):
    """Return the animes found for a title."""
    return ask(f"?{urlencode({'q': title, 'limit': 20, 'sfw': 'true'})}", read_anime)
