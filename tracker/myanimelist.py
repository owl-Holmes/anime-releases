"""Completes the animes with their MyAnimeList cover, rating, genres and missing dates."""

import time
from itertools import chain

from . import tenrai
from .matching import best_match
from .source import other_titles
from .store import days_before

MAX_SECONDS = 300  # Per run. The rest waits for the next one.
MAX_FAILURES = 3  # After that, the service is considered down.
MAX_GAP = 30  # Days between two episodes. Beyond, the numbering must be different.


def confirm_dates(anime, anime_id):
    """Replace estimated dates with the real ones, when they are known."""
    estimated = [episode for episode in anime["episodes"] if "estimated" in episode]
    if not estimated:
        return
    aired = tenrai.air_dates(anime_id)
    latest = anime["episodes"][0]["date"]
    for episode in estimated:
        date = aired.get(episode["number"])
        if date and days_before(latest, MAX_GAP) < date < latest:
            episode["date"] = date
            del episode["estimated"]


def complete(anime, page):
    """Search an anime by its title, then by its other titles (often the English one)."""
    for title in chain([anime["title"]], other_titles(page)):
        match = best_match(tenrai.search(title), title, anime["season"])
        if match:
            # Missing details never erase the ones we already have.
            anime.update({
                field: match[field] for field in ("cover", "rating", "genres") if match[field]
            })
            confirm_dates(anime, match["id"])
            return


def enrich(animes, changed, pages):
    """Complete new or incomplete animes. An outage only delays this step.

    ``pages`` gives the source page of each title.
    """
    failures = 0
    deadline = time.monotonic() + MAX_SECONDS
    for anime in animes:
        if anime not in changed and anime["cover"]:
            continue
        if failures == MAX_FAILURES or time.monotonic() > deadline:
            print("::warning::Tenrai is slow or unavailable: covers will be added later")
            return
        try:
            complete(anime, pages.get(anime["title"], ""))
        except OSError:
            failures += 1
