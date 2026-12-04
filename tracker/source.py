"""Reads the source page and checks that it is still the site we know."""

import re
from html import unescape
from html.parser import HTMLParser

from . import Blocked
from .schema import MAX_SEASON, MAX_TITLE, is_plain_text
from .web import SOURCE_URL, fetch_text

# Expected page format. If any of this changes, the build is blocked.
SITE_NAME = "anime-sama"
LATEST = "containerAjoutsAnimes"
DAYS = {
    f"container{day}"
    for day in ("Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche")
}
CARD_URL = re.compile(r"/catalogue/[^/<>\"'\s]{1,200}/")
OTHER_TITLES = re.compile(r'<p id="titreAlter"[^<>]{0,200}>([^<>]{1,2000})</p>')
MIN_CARDS = 20
MAX_INVALID_SHARE = 0.1
MAX_RELEASES = 300
MAX_OTHER_TITLES = 3

# A copycat site would not list the animes we already follow.
MIN_FOLLOWED = 10
MIN_STILL_LISTED = 3

# Matches "Épisode 9", "Épisodes 8 - 9" and "Épisode 12.5".
_NUMBER = r"([0-9]{1,4}(?:\.[0-9])?)"
EPISODE = re.compile(rf"[ée]pisodes?\s+{_NUMBER}(?:\s*(?:-|à|et|,|&)\s*{_NUMBER})?(?![0-9])", re.I)


class PageParser(HTMLParser):
    """Collects the anime cards and the section each one belongs to."""

    def __init__(self):
        super().__init__()
        self.heading = ""
        self.sections = set()
        self.cards = []
        self._in_heading = False
        self._open_divs = []  # (section, is this a card's info block?)

    def handle_starttag(self, tag, attrs):
        """Note each section and start a card for each anime."""
        attrs = {name: value or "" for name, value in attrs}
        classes = attrs.get("class", "").split()
        if tag == "h1":
            self._in_heading = True
        elif tag == "a" and "as-carte-lien" in classes and self.cards:
            self.cards[-1]["link"] = attrs.get("href", "")
        elif tag == "div":
            section = self._open_divs[-1][0] if self._open_divs else None
            if attrs.get("id", "").startswith("container"):
                section = attrs["id"]
                self.sections.add(section)
            if "as-carte" in classes:
                self.cards.append({
                    "section": section,
                    "title": " ".join(attrs.get("data-nom", "").split()),
                    "url": attrs.get("data-url", ""),
                    "link": "",
                    "info": "",
                })
            self._open_divs.append((section, "as-carte-info" in classes))

    def handle_endtag(self, tag):
        """Leave the current heading or block."""
        if tag == "h1":
            self._in_heading = False
        elif tag == "div" and self._open_divs:
            self._open_divs.pop()

    def handle_data(self, data):
        """Keep the text of the heading and of the cards' info blocks."""
        if self._in_heading:
            self.heading += data
        if self._open_divs and self._open_divs[-1][1] and self.cards:
            self.cards[-1]["info"] += f" {data}"


# What every card must have, with how to check it.
CARD_PARTS = {
    "title": lambda card: card["title"] != "",
    "info": lambda card: card["info"].strip() != "",
    "address": lambda card: CARD_URL.fullmatch(card["url"]) is not None,
    "link": lambda card: card["link"].startswith(card["url"]),
}


def check_cards(cards):
    """Raise ``Blocked`` if too many cards lack an expected part."""
    missing = {part: sum(not check(card) for card in cards) for part, check in CARD_PARTS.items()}
    if len(cards) < MIN_CARDS or max(missing.values()) > MAX_INVALID_SHARE * len(cards):
        counts = ", ".join(f"{count} without {part}" for part, count in missing.items())
        raise Blocked(f"the anime cards have a new format ({len(cards)} cards: {counts})")


def check_page(page, animes):
    """Raise ``Blocked`` unless this is the same site, in the same format."""
    if SITE_NAME not in page.heading.lower():
        raise Blocked("the site name is gone: this may be another site")
    if not (DAYS | {LATEST}) <= page.sections:
        raise Blocked("expected sections are missing: the page format changed")
    check_cards([card for card in page.cards if card["section"] in DAYS | {LATEST}])
    followed = {anime["title"] for anime in animes}
    listed = {card["title"] for card in page.cards}
    if len(followed) >= MIN_FOLLOWED and len(followed & listed) < MIN_STILL_LISTED:
        raise Blocked("the animes we follow are gone from the page")


def read_release(card):
    """Turn a card into a release, or return None if it is not a valid episode."""
    info = " ".join(card["info"][:300].split())
    match = EPISODE.search(info)
    if not match:
        return None
    season = info[: match.start()].strip(" ·-|")
    if not (is_plain_text(card["title"], MAX_TITLE) and is_plain_text(season, MAX_SEASON)):
        return None
    return {
        "title": card["title"],
        "season": season,
        "episode": match.group(2) or match.group(1),
        "page": card["url"],
    }


def parse_releases(html, animes):
    """Return the subtitled (VOSTFR) releases listed on the page, newest first."""
    page = PageParser()
    page.feed(html)
    check_page(page, animes)
    latest = [card for card in page.cards if card["section"] == LATEST]
    subtitled = [card for card in latest if "/vostfr" in card["link"]]
    releases = [release for release in map(read_release, subtitled) if release]
    if not 0 < len(releases) <= MAX_RELEASES:
        raise Blocked(
            f"unexpected number of releases ({len(latest)} latest cards, "
            f"{len(subtitled)} subtitled, {len(releases)} with an episode)"
        )
    return releases


def latest_releases(animes):
    """Download the source page and return its latest releases."""
    return parse_releases(fetch_text(SOURCE_URL, "text/html"), animes)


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
