"""Reads, updates and writes the published data file."""

import json
from datetime import datetime, timedelta

from . import Blocked
from .schema import DATE_FORMAT, validate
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


def days_before(date, days):
    """Return the date that comes some days before another one."""
    return (datetime.strptime(date, DATE_FORMAT) - timedelta(days)).strftime(DATE_FORMAT)


def add_previous_episodes(animes):
    """Give the animes found mid-season a previous episode, estimated one week earlier."""
    for anime in animes:
        latest = anime["episodes"][0]
        if len(anime["episodes"]) == 1 and latest["number"].isdigit() and int(latest["number"]) > 1:
            anime["episodes"].append({
                "number": str(int(latest["number"]) - 1),
                "date": days_before(latest["date"], 7),
                "estimated": True,
            })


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
