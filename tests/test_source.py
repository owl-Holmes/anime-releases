"""The source page must be recognised, and hostile content dropped."""

import unittest
from unittest import mock

from tests.samples import card, page
from tracker import Blocked
from tracker.source import MAX_RELEASES, other_titles, parse_releases


class SourceTest(unittest.TestCase):
    def test_keeps_only_latest_subtitled_episodes(self):
        latest = (
            card("A &amp; B", "Saison 2 · Épisode 9")
            + card("Dubbed", language="vf")
            + card("Double", "Épisodes 8 - 9")
            + card("Movie", "Film")
        )
        self.assertEqual(parse_releases(page(latest), []), [
            {"title": "A & B", "season": "Saison 2", "episode": "9", "page": "/catalogue/x/"},
            {"title": "Double", "season": "", "episode": "9", "page": "/catalogue/x/"},
        ])

    def test_blocks_another_site_or_format(self):
        good = page(card("A"))
        pages = {
            "empty": "",
            "parked domain": "<h1>Domain for sale</h1>",
            "other name": page(card("A"), heading="Casino"),
            "missing sections": page(card("A"), days=["containerLundi"]),
            "no release": page(""),
            "too many releases": page(card("A") * (MAX_RELEASES + 1)),
            "renamed attribute": good.replace("data-nom", "data-name"),
            "external links": good.replace("/catalogue/", "https://evil.example/"),
        }
        for name, html in pages.items():
            with self.subTest(name), self.assertRaises(Blocked):
                parse_releases(html, [])

    def test_blocks_when_followed_animes_are_gone(self):
        with self.assertRaises(Blocked):
            parse_releases(page(card("A")), [{"title": f"Followed {i}"} for i in range(10)])

    def test_drops_hostile_titles(self):
        hostile = card("&lt;img src=x onerror=alert(1)&gt;") + card("a\u202eb")
        releases = parse_releases(page(hostile + card("Safe")), [])
        self.assertEqual([release["title"] for release in releases], ["Safe"])


class OtherTitlesTest(unittest.TestCase):
    def read(self, **reply):
        """Return the other titles found in a made-up reply."""
        with mock.patch("tracker.source.fetch_text", **reply):
            return list(other_titles("/catalogue/x/"))

    def test_reads_plain_titles_only(self):
        html = '<p id="titreAlter" class="x">Blue &amp; Box, &lt;script&gt;, Ao</p>'
        self.assertEqual(self.read(return_value=html), ["Blue & Box", "Ao"])

    def test_never_stops_the_build(self):
        self.assertEqual(self.read(return_value="<html>"), [])
        for error in (TimeoutError(), Blocked("redirect")):
            self.assertEqual(self.read(side_effect=error), [])
