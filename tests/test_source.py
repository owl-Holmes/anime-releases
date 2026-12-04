"""The source page must be recognised, and hostile content dropped."""

import unittest
from datetime import datetime, timezone
from unittest import mock

from tests.samples import card, page
from tracker import Blocked, source

NOW = datetime(2026, 12, 4, 20, 0, tzinfo=timezone.utc)


def parse(html):
    return source.parse_releases(html, NOW)


class SourceTest(unittest.TestCase):
    def test_keeps_only_subtitled_episodes(self):
        latest = card("A &amp; B", "S2 · Épisode 9") + card("Dubbed", language="vf") + card("Test")
        self.assertEqual(parse(page(latest)), [{
            "title": "A & B", "season": "S2", "episode": "9",
            "date": "2026-12-02T18:17:00Z", "page": "/catalogue/x/",
        }])

    def test_reads_every_way_to_write_episodes(self):
        for info, season, episodes in (
            ("Steel Ball Run Episode 12 [FIN]", "Steel Ball Run", ["12"]),
            ("S4 Partie 2 Episode 8", "S4 Partie 2", ["8"]),
            ("S29 · Épisode 1 à 6", "S29", ["6", "5"]),
            ("Épisode 12.5", "", ["12.5"]),
        ):
            with self.subTest(info):
                releases = parse(page(card("A", info)))
                self.assertEqual([r["episode"] for r in releases], episodes)
                self.assertEqual({r["season"] for r in releases}, {season})

    def test_reads_every_way_to_write_days(self):
        for day, date in (
            ("Aujourd&#039;hui", "2026-12-04"), ("Hier", "2026-12-03"),
            ("Mardi 1 décembre", "2026-12-01"), ("Mardi 1er décembre", "2026-12-01"),
            ("Jeudi 25 décembre", "2025-12-25"),
        ):
            with self.subTest(day):
                [release] = parse(page(card("A"), day=day))
                self.assertEqual(release["date"], f"{date}T18:17:00Z")

    def test_blocks_another_site_or_format(self):
        good = page(card("A"))
        pages = {
            "empty": "",
            "parked domain": "<title>Domain for sale</title>",
            "other name": page(card("A"), title="Casino"),
            "unknown day": page(card("A"), day="Wednesday"),
            "impossible day": page(card("A"), day="Lundi 31 février"),
            "too many cards": page(card("A") * 300),
            "renamed attribute": good.replace("data-nom", "data-name"),
            "external links": good.replace("/catalogue/", "https://evil.example/"),
        }
        for name, html in pages.items():
            with self.subTest(name), self.assertRaises(Blocked):
                parse(html)

    def test_blocks_when_followed_animes_are_gone(self):
        followed = [{"title": f"Followed {i}"} for i in range(10)]
        with mock.patch.object(source, "fetch_text", return_value=page(card("A"), day="Hier")):
            self.assertEqual(len(source.latest_releases([])), source.PAGES)
            with self.assertRaises(Blocked):
                source.latest_releases(followed)

    def test_drops_hostile_titles(self):
        hostile = card("&lt;img src=x onerror=alert(1)&gt;") + card("a\u202eb")
        self.assertEqual([r["title"] for r in parse(page(hostile + card("Safe")))], ["Safe"])


class OtherTitlesTest(unittest.TestCase):
    def read(self, **reply):
        """Return the other titles found in a made-up reply."""
        with mock.patch.object(source, "fetch_text", **reply):
            return list(source.other_titles("/catalogue/x/"))

    def test_reads_plain_titles_only(self):
        html = '<p id="titreAlter" class="x">Blue &amp; Box, &lt;script&gt;, Ao</p>'
        self.assertEqual(self.read(return_value=html), ["Blue & Box", "Ao"])

    def test_never_stops_the_build(self):
        self.assertEqual(self.read(return_value="<html>"), [])
        for error in (TimeoutError(), Blocked("redirect")):
            self.assertEqual(self.read(side_effect=error), [])
