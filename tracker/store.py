"""Reads, updates and writes the published data file."""

import json

from . import Blocked
from .schema import validate
from .web import MAX_BYTES


def load(path):
    """Return the validated content of a data file."""
    raw = path.read_bytes()
    if len(raw) > MAX_BYTES:
        raise Blocked("the data file is too large")
    try:
        animes = json.loads(raw)
    except (ValueError, RecursionError):
        raise Blocked("the data file is not valid JSON") from None
    validate(animes)
    return animes


def save(path, animes):
    """Write the data file, only if its content is valid."""
    validate(animes)
    path.write_text(json.dumps(animes, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def add_releases(animes, releases):
    """Add the releases to ``animes``, newest anime first, and return the animes that changed."""
    known = {(anime["title"], anime["season"]): anime for anime in animes}
    changed = []
    for release in releases:
        key = (release["title"], release["season"])
        if key not in known:
            known[key] = {
                "title": key[0], "season": key[1], "cover": None,
                "rating": None, "genres": [], "episodes": [],
            }
            animes.append(known[key])
        anime = known[key]
        if any(episode["number"] == release["episode"] for episode in anime["episodes"]):
            continue
        anime["episodes"].append({"number": release["episode"], "date": release["date"]})
        anime["episodes"].sort(key=lambda episode: float(episode["number"]), reverse=True)
        if anime not in changed:
            changed.append(anime)
    animes.sort(key=lambda anime: max(e["date"] for e in anime["episodes"]), reverse=True)
    return changed
