"""Only plain text from the two allowed sites may come in."""

import http.client
import unittest
from email.message import Message
from unittest import mock

from tracker import Blocked, web


def reply(body, content_type="text/html"):
    """Replace the network with a fixed reply."""
    response = mock.MagicMock()
    response.__enter__.return_value = response
    response.headers = Message()
    response.headers["Content-Type"] = content_type
    response.read.return_value = body
    return mock.patch.object(web.OPENER, "open", return_value=response)


class WebTest(unittest.TestCase):
    def test_returns_text(self):
        with reply("é".encode()):
            self.assertEqual(web.fetch_text(f"{web.RELEASES_URL}1", "text/html"), "é")

    def test_blocks_redirects(self):
        with self.assertRaises(Blocked):
            web.NoRedirect().redirect_request(None, None, 302, "", {}, "https://evil.example/")
        self.assertTrue(any(isinstance(h, web.NoRedirect) for h in web.OPENER.handlers))

    def test_blocks_unexpected_replies(self):
        replies = {
            "file": (b"x", "application/zip"),
            "binary": (b"\xff\xfe", "text/html"),
            "too large": (b"x" * (web.MAX_BYTES + 1), "text/html"),
        }
        for name, (body, content_type) in replies.items():
            with self.subTest(name), reply(body, content_type), self.assertRaises(Blocked):
                web.fetch_text(f"{web.RELEASES_URL}1", "text/html")

    def test_blocks_other_addresses(self):
        for url in (
            "http://anime-sama.to/",
            "https://anime-sama.to.evil.example/",
            "https://anime-sama.to/other",
            f"{web.RELEASES_URL}1/../../other",
            "https://anime-sama.to/catalogue/../other/",
            "https://api.tenrai.org/v1/anime.evil",
            "https://api.tenrai.org/v1/anime/1/../../users",
            "file:///etc/passwd",
        ):
            with self.subTest(url), self.assertRaises(Blocked):
                web.fetch_text(url, "text/html")

    def test_hides_text_of_broken_replies(self):
        broken = http.client.BadStatusLine("##[add-mask]x")
        with mock.patch.object(web.OPENER, "open", side_effect=broken):
            with self.assertRaises(ConnectionError) as caught:
                web.fetch_text(f"{web.RELEASES_URL}1", "text/html")
        self.assertNotIn("add-mask", str(caught.exception))
