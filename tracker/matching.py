"""Finds which MyAnimeList entry is the season we are looking for."""

import re
import unicodedata
from difflib import SequenceMatcher

MIN_SIMILARITY = 0.85
PART_LABEL = re.compile(r"\s*\bpartie [0-9]{1,3}$", re.I)
SEASON_LABEL = re.compile(r"(?:s|saison ?)([0-9]{1,3})", re.I)


def split_name(name):
    """Split "Title 2nd Season Part 3" into ("title", 2). Parts are ignored."""
    name = unicodedata.normalize("NFKC", name[:200]).casefold()
    name = re.sub(r"\b([0-9]{1,3})(?:st|nd|rd|th) season\b", r"season \1", name)
    name = re.sub(r"\bpart [0-9]{1,3}\b", " ", name)
    season = re.search(r"\bseason ([0-9]{1,3})\b", name)
    if season:
        name = name[: season.start()] + name[season.end():]
    return " ".join(re.findall(r"\w+", name)), int(season.group(1)) if season else 1


def split_wanted(title, label):
    """Do the same for a title and its season label: "S4 Partie 2" or "Steel Ball Run"."""
    label = PART_LABEL.sub("", label)
    number = SEASON_LABEL.fullmatch(label)
    if number:
        return split_name(title)[0], int(number.group(1))
    return split_name(f"{title} {label}")


def rank(name, airing, wanted, wanted_season):
    """Score a name, or return None if it is another anime."""
    title, season = split_name(name)
    similarity = SequenceMatcher(None, wanted, title).ratio()
    # Later seasons may have an arc name instead of a number: "Title: Some Arc".
    is_arc = airing and wanted_season > 1 and title.startswith(f"{wanted} ")
    if similarity < MIN_SIMILARITY and not is_arc:
        return None
    return season == wanted_season, airing, similarity


def best_match(results, title, label):
    """Return the search result for this season, or None."""
    wanted = split_wanted(title, label)
    best, best_rank = None, ()
    for result in results:
        ranks = [rank(title, result["airing"], *wanted) for title in result["titles"]]
        result_rank = max(filter(None, ranks), default=())
        if result_rank > best_rank:
            best, best_rank = result, result_rank
    return best
