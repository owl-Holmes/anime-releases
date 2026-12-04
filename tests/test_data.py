"""Stored data must stay correct, and invalid data must never be published."""

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from tests.samples import ANIME
from tracker import Blocked, store
from tracker.__main__ import explain, main
from tracker.schema import validate

SITE = Path(__file__).resolve().parent.parent / "site"


class SchemaTest(unittest.TestCase):
    def test_accepts_valid_data(self):
        validate([ANIME])

    def test_refuses_anything_else(self):
        for change in (
            {"title": "<script>"}, {"title": ""}, {"title": 1},
            {"cover": "javascript:alert(1)"}, {"cover": "https://evil.example/1.jpg"},
            {"cover": ANIME["cover"] + "\n"},
            {"rating": "4"}, {"rating": float("nan")}, {"rating": 6},
            {"genres": ["Unknown"]}, {"genres": ["Action", "Action"]}, {"episodes": []}, {"extra": 1},
            {"episodes": [{"number": "1<", "date": "2026-12-04T18:17:00Z"}]},
            {"episodes": [{"number": "1", "date": "yesterday"}]},
            {"episodes": [{**ANIME["episodes"][0], "estimated": "<b>"}]},
            {"episodes": [{"number": "1", "date": "2026-12-04"}]},
        ):
            with self.subTest(change), self.assertRaises(Blocked):
                validate([{**ANIME, **change}])


class StoreTest(unittest.TestCase):
    def test_adds_each_episode_once(self):
        animes, release = [], {"title": "A", "season": "", "episode": "9"}
        self.assertEqual(len(store.add_releases(animes, [release], "2026-12-03T18:17:00Z")), 1)
        self.assertEqual(store.add_releases(animes, [release], "2026-12-04T18:17:00Z"), [])
        store.add_releases(animes, [{**release, "episode": "10"}], "2026-12-04T18:17:00Z")
        self.assertEqual(len(animes), 1)
        self.assertEqual([e["number"] for e in animes[0]["episodes"]], ["10", "9"])

    def test_estimates_the_previous_episode_once(self):
        animes = [{"episodes": [{"number": n, "date": "2026-12-04T18:17:00Z"}]} for n in ("9", "1")]
        store.add_previous_episodes(animes)
        store.add_previous_episodes(animes)
        previous = {"number": "8", "date": "2026-11-27T18:17:00Z", "estimated": True}
        self.assertEqual(animes[0]["episodes"][1:], [previous])
        self.assertEqual(len(animes[1]["episodes"]), 1)

    def test_newest_release_comes_first(self):
        animes = []
        releases = [{"title": t, "season": "", "episode": "1"} for t in ("New", "Old")]
        store.add_releases(animes, releases, "2026-12-04T18:17:00Z")
        self.assertEqual([anime["title"] for anime in animes], ["New", "Old"])

    def test_saved_data_can_be_loaded(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "data.json"
            store.save(path, [ANIME])
            self.assertEqual(store.load(path), [ANIME])
            path.write_text("<html>")
            with self.assertRaises(Blocked):
                store.load(path)


class CommandTest(unittest.TestCase):
    def test_validates_the_published_file(self):
        with redirect_stdout(io.StringIO()):
            main(["validate", str(SITE / "data.json")])

    def test_errors_never_repeat_web_text(self):
        try:
            raise ValueError("::add-mask::hostile")
        except ValueError as error:
            self.assertNotIn("hostile", explain(error))


class WebsiteTest(unittest.TestCase):
    def test_never_links_to_the_source_or_builds_html_from_text(self):
        for path in SITE.rglob("*.*"):
            content = path.read_text(encoding="utf-8").lower()
            for forbidden in ("anime-sama", "innerhtml", "insertadjacenthtml", "eval("):
                self.assertNotIn(forbidden, content, path.name)
