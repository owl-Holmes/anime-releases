"""The right season must be picked among search results."""

import unittest

from tracker.matching import best_match


def result(title, airing=False):
    """Return the part of a search result that matters here."""
    return {"titles": [{"title": title}], "airing": airing}


class MatchingTest(unittest.TestCase):
    def check(self, title, label, results, expected):
        """Compare the title of the best match with the expected one."""
        match = best_match([result(*each) for each in results], title, label)
        self.assertEqual(match and match["titles"][0]["title"], expected)

    def test_picks_the_right_season(self):
        results = [("Blue Box", True), ("Blue Box 2nd Season",), ("Blue Box Season 3",)]
        self.check("Blue Box", "S1", results, "Blue Box")
        self.check("Blue Box", "S2", results, "Blue Box 2nd Season")
        self.check("Blue Box", "Saison 3", results, "Blue Box Season 3")

    def test_understands_arc_names(self):
        results = [("Rev",), ("Rev 3rd Season",), ("Rev x Fury",), ("Rev: Final War", True)]
        self.check("Rev", "S4", results, "Rev: Final War")
        results = [("JoJo: Stone Ocean",), ("JoJo Part 7: Steel Ball Run", True)]
        self.check("JoJo", "Steel Ball Run", results, "JoJo Part 7: Steel Ball Run")

    def test_ignores_other_animes(self):
        self.check("South Park", "S29", [("Southpaw",)], None)
        self.check("Blue", "S1", [("Blue Box", True)], None)
        self.check("Blue", "S1", [], None)
