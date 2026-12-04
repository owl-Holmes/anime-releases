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


def add_releases(animes, releases, now):
    """Add unseen episodes to ``animes`` and return the animes that changed.

    Releases come newest first. The most recently updated anime ends up first.
    """
    known = {(anime["title"], anime["season"]): anime for anime in animes}
    changed = []
    for release in reversed(releases):
        key = (release["title"], release["season"])
        anime = known.setdefault(key, {
            "title": key[0], "season": key[1], "cover": None,
            "rating": None, "genres": [], "episodes": [],
        })
        if any(episode["number"] == release["episode"] for episode in anime["episodes"]):
            continue
        if anime["episodes"]:
            animes.remove(anime)
        anime["episodes"].append({"number": release["episode"], "date": now})
        anime["episodes"].sort(key=lambda episode: float(episode["number"]), reverse=True)
        animes.insert(0, anime)
        if anime not in changed:
            changed.append(anime)
    return changed
