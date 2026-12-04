"""The right season must be picked, and unexpected details refused."""

import json
import unittest
import urllib.error
from unittest import mock

from tests.samples import ANIME
from tracker import Blocked, myanimelist

IMAGES = "https://cdn.myanimelist.net/images/anime/1/"


def result(title, cover, english=""):
    """Return one search result, as the API formats it."""
    return {"node": {
        "title": title,
        "mean": 8.2,
        "main_picture": {"medium": cover},
        "alternative_titles": {"en": english, "synonyms": []},
        "genres": [{"name": "Action"}, {"name": "<script>"}],
    }}


def look_up(reply, season="Saison 1"):
    with mock.patch.object(myanimelist, "fetch_text", return_value=reply):
        return myanimelist.look_up({**ANIME, "title": "Blue Box", "season": season}, "id")


class LookUpTest(unittest.TestCase):
    def test_picks_the_right_season(self):
        reply = json.dumps({"data": [
            result("Ao no Hako", f"{IMAGES}1.jpg", "Blue Box"),
            result("Ao no Hako 2nd Season", f"{IMAGES}2.jpg", "Blue Box Season 2"),
            result("Something else", f"{IMAGES}3.jpg"),
        ]})
        self.assertEqual(look_up(reply)["cover"], f"{IMAGES}1.jpg")
        self.assertEqual(
            look_up(reply, "Saison 2"),
            {"cover": f"{IMAGES}2.jpg", "rating": 4.1, "genres": ["Action"]},
        )

    def test_ignores_unrelated_results(self):
        self.assertEqual(look_up(json.dumps({"data": [result("Other", f"{IMAGES}1.jpg")]})), {})

    def test_refuses_images_from_elsewhere(self):
        reply = json.dumps({"data": [result("Blue Box", "https://evil.example/x.jpg")]})
        self.assertIsNone(look_up(reply)["cover"])

    def test_blocks_a_new_format(self):
        for reply in ("<html>", "[]", '{"data": [1]}', '{"data": [{"node": {}}]}'):
            with self.subTest(reply), self.assertRaises(Blocked):
                look_up(reply)


class EnrichTest(unittest.TestCase):
    def test_outage_keeps_the_anime(self):
        for error in (TimeoutError(), urllib.error.HTTPError("", 503, "", {}, None)):
            anime = {**ANIME, "cover": None}
            with self.subTest(error), mock.patch.object(myanimelist, "look_up", side_effect=error), \
                    mock.patch("builtins.print"):
                myanimelist.enrich([anime], [], "id")
            self.assertEqual(anime, {**ANIME, "cover": None})
