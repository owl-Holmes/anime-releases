"""Details must be found, and unexpected ones refused."""

import json
import unittest
import urllib.error
from unittest import mock

from tests.samples import ANIME
from tracker import Blocked, myanimelist

IMAGES = "https://cdn.myanimelist.net/images/anime/1/"
RESULT = {
    "mal_id": 7,
    "airing": True,
    "titles": [{"title": "Blue Box"}],
    "images": {"jpg": {"image_url": f"{IMAGES}1.jpg"}},
    "score": 8.2,
    "genres": [{"name": "Action"}, {"name": "<script>"}],
    "themes": [{"name": "School"}],
}
ESTIMATED = {"number": "8", "date": "2026-11-27T18:17:00Z", "estimated": True}


def complete(*replies, **changes):
    """Complete an anime, with made-up replies from the API."""
    anime = {**ANIME, "title": "Blue Box", "cover": None, "rating": None, "genres": [], **changes}
    replies = [reply if isinstance(reply, str) else json.dumps({"data": reply}) for reply in replies]
    with mock.patch.object(myanimelist, "fetch_text", side_effect=replies), \
            mock.patch.object(myanimelist.time, "sleep"):
        myanimelist.complete(anime, "")
    return anime


class CompleteTest(unittest.TestCase):
    def test_adds_the_details(self):
        anime = complete([RESULT])
        self.assertEqual(
            (anime["cover"], anime["rating"], anime["genres"]),
            (f"{IMAGES}1.jpg", 4.1, ["Action", "School"]),
        )

    def test_searches_the_english_title_but_keeps_the_displayed_one(self):
        with mock.patch.object(myanimelist, "other_titles", return_value=["Blue Box"]):
            anime = complete([], [RESULT], title="La Boîte bleue")
        self.assertEqual((anime["title"], anime["cover"]), ("La Boîte bleue", f"{IMAGES}1.jpg"))

    def test_refuses_images_from_elsewhere(self):
        hostile = {**RESULT, "images": {"jpg": {"image_url": "https://evil.example/x.jpg"}}}
        self.assertIsNone(complete([hostile])["cover"])

    def test_ignores_absurd_ratings_and_repeated_genres(self):
        for score in (-1, 11, 1e999, float("nan"), None):
            with self.subTest(score):
                anime = complete([{**RESULT, "score": score, "genres": [{"name": "Action"}] * 1000}])
                self.assertIsNone(anime["rating"])
                self.assertEqual(anime["genres"], ["Action", "School"])

    def test_confirms_only_plausible_dates(self):
        latest = {"number": "9", "date": "2026-12-04T18:17:00Z"}
        for aired, expected in (
            ("2026-11-26T00:00:00+00:00", {"number": "8", "date": "2026-11-26T12:00:00Z"}),
            ("2020-01-01T00:00:00+00:00", ESTIMATED),
            ("<script>", ESTIMATED),
            (None, ESTIMATED),
        ):
            with self.subTest(aired):
                episodes = [latest, dict(ESTIMATED)]
                anime = complete([RESULT], [{"mal_id": 8, "aired": aired}], episodes=episodes)
                self.assertEqual(anime["episodes"], [latest, expected])

    def test_blocks_a_new_format(self):
        for reply in ("<html>", "[]", '{"data": [1]}', '{"data": [{}]}'):
            with self.subTest(reply), self.assertRaises(Blocked):
                complete(reply)


class EnrichTest(unittest.TestCase):
    def test_outage_keeps_the_anime(self):
        for error in (TimeoutError(), urllib.error.HTTPError("", 503, "", {}, None)):
            anime = {**ANIME, "cover": None}
            with self.subTest(error), mock.patch.object(myanimelist, "complete", side_effect=error):
                myanimelist.enrich([anime], [], {})
            self.assertEqual(anime, {**ANIME, "cover": None})
