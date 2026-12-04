"""Reads the latest releases and checks that the source is still the site we know."""

import re
from datetime import datetime, timedelta, timezone
from html import unescape

from . import Blocked
from .page import PageParser
from .schema import DATE_FORMAT, MAX_SEASON, MAX_TITLE, is_plain_text
from .web import RELEASES_URL, SOURCE_URL, fetch_text

PAGES = 4  # About four weeks, so that every weekly anime has several episodes.
MAX_OTHER_TITLES = 3
IGNORED_TITLES = {"Test"}  # The source site has a test entry.

# Expected page format. If any of this changes, the build is blocked.
PAGE_TITLE = re.compile(r"derniers épisodes ajoutés.*anime-sama", re.I | re.S)
CARD_URL = re.compile(r"/catalogue/[^/<>\"'\s]{1,200}/")
OTHER_TITLES = re.compile(r'<p id="titreAlter"[^<>]{0,200}>([^<>]{1,2000})</p>')
MIN_CARDS = 20
MAX_CARDS = 300
MAX_INVALID_SHARE = 0.1

# A copycat site would not list the animes we already follow.
MIN_FOLLOWED = 10
MIN_STILL_LISTED = 3

# Matches "Épisode 9", "Épisodes 8 - 9", "Episode 12 [FIN]" and "Épisode 1 à 6".
_NUMBER = r"([0-9]{1,4}(?:\.[0-9])?)"
EPISODE = re.compile(rf"[ée]pisodes?\s+{_NUMBER}(?:\s*(?:-|à|et|,|&)\s*{_NUMBER})?(?![0-9])", re.I)
TIME = re.compile(r"\b([01][0-9]|2[0-3]):([0-5][0-9])\s*$")
DAY = re.compile(r"\w+ ([0-9]{1,2})(?:er)? (\w+)")
MONTHS = (
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
)


def read_day(text, now):
    """Return the date of "Aujourd'hui", "Hier" or "Mercredi 2 décembre", or None."""
    text = text.strip().lower().replace("’", "'")
    if text in ("aujourd'hui", "hier"):
        return now - timedelta(days=text == "hier")
    match = DAY.fullmatch(text)
    if not match or match.group(2) not in MONTHS:
        return None
    try:
        day = now.replace(month=MONTHS.index(match.group(2)) + 1, day=int(match.group(1)))
        # The year is not written: it is the last time this day happened.
        return day if day <= now else day.replace(year=now.year - 1)
    except ValueError:
        return None


def read_date(card, now):
    """Return when a card's episode was added, or None."""
    day, time = read_day(card["day"], now), TIME.search(card["info"])
    if not day or not time:
        return None
    added = day.replace(hour=int(time.group(1)), minute=int(time.group(2)), second=0)
    return min(added, now).strftime(DATE_FORMAT)


# What every card must have, with how to check it.
CARD_PARTS = {
    "title": lambda card, now: card["title"] != "",
    "episode": lambda card, now: EPISODE.search(card["info"]) is not None,
    "date": lambda card, now: read_date(card, now) is not None,
    "address": lambda card, now: CARD_URL.fullmatch(card["url"]) is not None,
    "link": lambda card, now: card["link"].startswith(card["url"]),
}


def check_page(page, now):
    """Raise ``Blocked`` unless this is the same site, in the same format."""
    if not PAGE_TITLE.search(page.title):
        raise Blocked("the page title changed: this may be another site")
    cards = page.cards
    missing = {
        part: sum(not check(card, now) for card in cards) for part, check in CARD_PARTS.items()
    }
    too_many = max(missing.values()) > MAX_INVALID_SHARE * len(cards)
    if too_many or not MIN_CARDS <= len(cards) <= MAX_CARDS:
        counts = ", ".join(f"{count} without {part}" for part, count in missing.items())
        raise Blocked(f"the anime cards have a new format ({len(cards)} cards: {counts})")


def read_releases(card, now):
    """Return the releases of a card: none if it is invalid, two if it groups episodes."""
    info = " ".join(card["info"][:300].split())
    match, date = EPISODE.search(info), read_date(card, now)
    if not match or not date or "/vostfr" not in card["link"] or card["title"] in IGNORED_TITLES:
        return []
    season = info[: match.start()].strip(" ·-|")
    if not (is_plain_text(card["title"], MAX_TITLE) and is_plain_text(season, MAX_SEASON)):
        return []
    first, last = match.group(1), match.group(2) or match.group(1)
    numbers = [last]
    if first != last and last.isdigit() and int(last) > 1:
        numbers.append(str(int(last) - 1))
    return [
        {"title": card["title"], "season": season, "episode": n, "date": date, "page": card["url"]}
        for n in numbers
    ]


def parse_releases(html, now):
    """Return the subtitled (VOSTFR) releases listed on one page, newest first."""
    page = PageParser()
    page.feed(html)
    check_page(page, now)
    return [release for card in page.cards for release in read_releases(card, now)]


def latest_releases(animes):
    """Return the releases of the last weeks, newest first."""
    now = datetime.now(timezone.utc)
    releases = []
    for number in range(1, PAGES + 1):
        releases += parse_releases(fetch_text(f"{RELEASES_URL}{number}", "text/html"), now)
    followed = {anime["title"] for anime in animes}
    listed = {release["title"] for release in releases}
    if len(followed) >= MIN_FOLLOWED and len(followed & listed) < MIN_STILL_LISTED:
        raise Blocked("the animes we follow are gone from the site")
    return releases


def other_titles(page):
    """Yield the other titles of an anime. Its page is only read if they are needed."""
    try:
        html = fetch_text(SOURCE_URL + page.lstrip("/"), "text/html") if page else ""
    except (OSError, Blocked):
        return  # These titles are only a bonus: never stop the build for them.
    match = OTHER_TITLES.search(html)
    titles = unescape(match.group(1)).split(",") if match else []
    for title in titles[:MAX_OTHER_TITLES]:
        if title.strip() and is_plain_text(title, MAX_TITLE):
            yield title.strip()
