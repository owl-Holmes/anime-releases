"""Nothing unexpected may come in from Tenrai."""

import json
import unittest
from unittest import mock

from tracker import Blocked, tenrai

COVER = "https://cdn.myanimelist.net/images/anime/1/1.jpg"
ENTRY = {
    "mal_id": 7,
    "airing": True,
    "titles": [{"title": "Blue Box"}],
    "images": {"jpg": {"image_url": COVER}},
    "score": 8.2,
    "genres": [{"name": "Action"}, {"name": "Action"}, {"name": "<script>"}],
    "themes": [{"name": "School"}],
    "synopsis": "<script>steal()</script>",
}


def call(function, argument, reply):
    """Call a function with a made-up reply from Tenrai."""
    text = reply if isinstance(reply, str) else json.dumps({"data": reply})
    with mock.patch.object(tenrai, "fetch_text", return_value=text), \
            mock.patch.object(tenrai.time, "sleep"):
        return function(argument)


class TenraiTest(unittest.TestCase):
    def test_keeps_only_the_needed_values(self):
        self.assertEqual(call(tenrai.search, "Blue Box", [ENTRY]), [{
            "id": 7, "airing": True, "titles": ["Blue Box"],
            "cover": COVER, "rating": 4.1, "genres": ["Action", "School"],
        }])

    def test_blocks_unexpected_values(self):
        for change in (
            {"mal_id": "7/../../users"}, {"mal_id": True}, {"mal_id": -1}, {"airing": "yes"},
            {"titles": [{"title": 1}]}, {"titles": None}, {"genres": [{"name": ["Action"]}]},
            {"score": -1}, {"score": 11}, {"score": 1e999}, {"score": float("nan")}, {"score": "8"},
            {"images": {"jpg": {"image_url": "https://evil.example/x.jpg"}}},
            {"images": {"jpg": {"image_url": "https://cdn.myanimelist.net.evil.example/x.jpg"}}},
            {"images": {"jpg": {"image_url": "javascript:alert(1)"}}},
        ):
            with self.subTest(change), self.assertRaises(Blocked):
                call(tenrai.search, "Blue Box", [{**ENTRY, **change}])

    def test_ignores_other_images_of_the_right_server(self):
        for path in ("images/questionmark_23.gif", "images/anime/../../x.jpg", "x.jpg?a=<b>"):
            images = {"jpg": {"image_url": f"https://cdn.myanimelist.net/{path}"}}
            with self.subTest(path):
                [anime] = call(tenrai.search, "Blue Box", [{**ENTRY, "images": images}])
                self.assertIsNone(anime["cover"])

    def test_blocks_a_new_format(self):
        for reply in ("<html>", "[]", "[" * 100_000, '{"data": {}}', '{"data": [1]}', '{"data": [{}]}'):
            with self.subTest(reply[:20]), self.assertRaises(Blocked):
                call(tenrai.search, "Blue Box", reply)

    def test_reads_only_real_dates(self):
        episodes = [{"mal_id": 8, "aired": "2026-11-27T00:00:00+00:00"}, {"mal_id": 9, "aired": None}]
        self.assertEqual(
            call(tenrai.air_dates, 7, episodes), {"8": "2026-11-27T12:00:00Z", "9": None}
        )
        for aired in ("<script>", "2026-99-99", 5):
            with self.subTest(aired), self.assertRaises(Blocked):
                call(tenrai.air_dates, 7, [{"mal_id": 8, "aired": aired}])
