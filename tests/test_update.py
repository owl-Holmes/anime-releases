"""The whole update, from the source page to the published file, without the network."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from tests.samples import card, page
from tracker import __main__ as command
from tracker import store


class UpdateTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.data = Path(folder.name) / "data.json"
        self.data.write_text("[]")

    def run_update(self, html, client_id=""):
        """Run the command on a made-up page and return what it prints."""
        reply = json.dumps({"data": []})
        log = io.StringIO()
        with mock.patch.object(command, "DATA", self.data), \
                mock.patch("tracker.source.fetch_text", return_value=html), \
                mock.patch("tracker.myanimelist.fetch_text", return_value=reply), \
                mock.patch("tracker.myanimelist.time.sleep"), \
                mock.patch.dict("os.environ", {"MAL_CLIENT_ID": client_id}), \
                redirect_stdout(log):
            command.main(["update"])
        return log.getvalue()

    def test_publishes_new_releases(self):
        self.run_update(page(card("A", "Saison 2 · Épisode 9")), client_id="id")
        [anime] = store.load(self.data)
        self.assertEqual((anime["title"], anime["season"]), ("A", "Saison 2"))

    def test_hostile_text_reaches_neither_the_data_nor_the_log(self):
        hostile = card("&lt;script&gt;steal()&lt;/script&gt;") + card("::add-mask::&lt;b&gt;")
        log = self.run_update(page(hostile + card("Safe")))
        published = self.data.read_text(encoding="utf-8") + log
        self.assertNotIn("steal", published)
        self.assertNotIn("add-mask", published)

    def test_a_blocked_build_leaves_the_data_untouched(self):
        with self.assertRaises(SystemExit) as caught:
            self.run_update("<h1>Domain for sale</h1>")
        self.assertIn("Build blocked", str(caught.exception))
        self.assertEqual(self.data.read_text(), "[]")
