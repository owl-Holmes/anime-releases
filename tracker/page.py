"""Turns the HTML of the source page into plain text cards. Nothing in it is ever executed."""

from html.parser import HTMLParser


class PageParser(HTMLParser):
    """Collects the page's title and its anime cards, each with the day it is listed under."""

    def __init__(self):
        super().__init__()
        self.title = ""
        self.cards = []
        self._day = ""
        self._reading = None  # "title", "day" or None.
        self._open_divs = []  # For each one: is it a card's info block?

    def handle_starttag(self, tag, attrs):
        """Note each day and start a card for each anime."""
        attrs = {name: value or "" for name, value in attrs}
        classes = attrs.get("class", "").split()
        if tag == "title":
            self._reading = "title"
        elif tag == "h2" and "nv-jour" in classes:
            self._reading, self._day = "day", ""
        elif tag == "a" and "as-carte-lien" in classes and self.cards:
            self.cards[-1]["link"] = attrs.get("href", "")
        elif tag == "div":
            if "as-carte" in classes:
                self.cards.append({
                    "title": " ".join(attrs.get("data-nom", "").split()),
                    "url": attrs.get("data-url", ""),
                    "day": self._day,
                    "link": "",
                    "info": "",
                })
            self._open_divs.append("as-carte-info" in classes)

    def handle_endtag(self, tag):
        """Leave the current text or block."""
        if tag in ("title", "h2"):
            self._reading = None
        elif tag == "div" and self._open_divs:
            self._open_divs.pop()

    def handle_data(self, data):
        """Keep the text of the title, of the days and of the cards' info blocks."""
        if self._reading == "title":
            self.title += data
        elif self._reading == "day":
            self._day += data
        elif self._open_divs and self._open_divs[-1] and self.cards:
            self.cards[-1]["info"] += f" {data}"
