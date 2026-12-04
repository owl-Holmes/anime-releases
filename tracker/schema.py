"""Strict rules for published data. Anything not explicitly allowed is refused."""

import json
import re
import unicodedata
from datetime import datetime
from pathlib import Path

from . import Blocked

# MyAnimeList genre -> French label. Shared with the website.
GENRES = json.loads(
    (Path(__file__).resolve().parent.parent / "site" / "genres.json").read_text(encoding="utf-8")
)
COVER = re.compile(
    r"https://cdn\.myanimelist\.net/images/anime/[0-9]{1,6}/[0-9]{1,9}l?\.(?:jpg|webp)"
)
DATE_FORMAT = "%Y-%m-%dT%H:%M:%SZ"  # UTC.
EPISODE_NUMBER = re.compile(r"[0-9]{1,4}(?:\.[0-9])?")
MAX_TITLE = 200
MAX_SEASON = 60
MAX_ANIMES = 10_000
MAX_EPISODES = 3_000


def is_plain_text(value, max_length):
    """Accept text without markup, control characters or invisible characters."""
    return (
        isinstance(value, str)
        and len(value) <= max_length
        and not any(c in "<>`\\" or unicodedata.category(c)[0] == "C" for c in value)
    )


def is_cover(value):
    """Accept only image addresses on MyAnimeList's image server."""
    return isinstance(value, str) and COVER.fullmatch(value) is not None


def is_date(value):
    """Accept only dates written exactly like DATE_FORMAT."""
    try:
        return (
            isinstance(value, str)
            and datetime.strptime(value, DATE_FORMAT).strftime(DATE_FORMAT) == value
        )
    except ValueError:
        return False


def is_episode(value):
    """Accept {"number": "12", "date": "2026-12-04T18:17:00Z"}, maybe with "estimated": true."""
    return (
        isinstance(value, dict)
        and value.keys() | {"estimated"} == {"number", "date", "estimated"}
        and value.get("estimated", True) is True
        and isinstance(value["number"], str)
        and EPISODE_NUMBER.fullmatch(value["number"]) is not None
        and is_date(value["date"])
    )


# One rule per field. An anime must have exactly these fields.
ANIME_RULES = {
    "title": lambda v: is_plain_text(v, MAX_TITLE) and v != "",
    "season": lambda v: is_plain_text(v, MAX_SEASON),
    "cover": lambda v: v is None or is_cover(v),
    "rating": lambda v: v is None or (type(v) in (int, float) and 0 <= v <= 5),
    "genres": lambda v: isinstance(v, list)
    and all(isinstance(genre, str) and genre in GENRES for genre in v)
    and len(set(v)) == len(v),
    "episodes": lambda v: isinstance(v, list)
    and 0 < len(v) <= MAX_EPISODES
    and all(map(is_episode, v)),
}


def validate(animes):
    """Raise ``Blocked`` unless the whole data set follows the rules."""
    if not isinstance(animes, list) or len(animes) > MAX_ANIMES:
        raise Blocked("the data is not a valid list")
    for position, anime in enumerate(animes):
        if not isinstance(anime, dict) or anime.keys() != ANIME_RULES.keys():
            raise Blocked(f"entry {position} does not have the expected fields")
        for field, rule in ANIME_RULES.items():
            if not rule(anime[field]):
                raise Blocked(f"entry {position} has an invalid {field}")
