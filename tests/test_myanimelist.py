"""Animes must be completed without losing anything."""

import io
import unittest
import urllib.error
from contextlib import redirect_stdout
from unittest import mock

from tests.samples import ANIME
from tracker import myanimelist

COVER = "https://cdn.myanimelist.net/images/anime/1/1.jpg"
MATCH = {
    "airing": True, "titles": ["Blue Box"],
    "cover": COVER, "rating": 4.5, "genres": ["School"],
}


def complete(*searches, other_titles=(), **changes):
    """Complete an anime, with made-up search results."""
    anime = {**ANIME, "title": "Blue Box", **changes}
    with mock.patch.object(myanimelist.tenrai, "search", side_effect=searches), \
            mock.patch.object(myanimelist, "other_titles", return_value=other_titles):
        myanimelist.complete(anime, "")
    return anime


class CompleteTest(unittest.TestCase):
    def test_searches_the_english_title_but_keeps_the_displayed_one(self):
        anime = complete([], [MATCH], title="La Boîte bleue", other_titles=["Blue Box"])
        self.assertEqual((anime["title"], anime["cover"]), ("La Boîte bleue", COVER))

    def test_missing_details_never_erase_known_ones(self):
        anime = complete([{**MATCH, "cover": None, "rating": None, "genres": []}])
        self.assertEqual(anime, {**ANIME, "title": "Blue Box"})


class EnrichTest(unittest.TestCase):
    def test_outage_keeps_the_animes_and_stops_asking(self):
        for error in (TimeoutError(), urllib.error.HTTPError("", 503, "", {}, None)):
            animes = [{**ANIME, "cover": None} for _ in range(10)]
            with self.subTest(error), redirect_stdout(io.StringIO()), \
                    mock.patch.object(myanimelist, "complete", side_effect=error) as asked:
                myanimelist.enrich(animes, [], {})
            self.assertEqual(animes, [{**ANIME, "cover": None}] * 10)
            self.assertEqual(asked.call_count, myanimelist.MAX_FAILURES)
