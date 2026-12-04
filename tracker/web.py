"""The only module that talks to the network."""

import http.client
import re
import urllib.request

from . import Blocked

SOURCE_URL = "https://anime-sama.to/"
RELEASES_URL = f"{SOURCE_URL}nouveautes/?type=episodes&filtre=VOSTFR&page="
API_URL = "https://api.tenrai.org/v1/anime"
ALLOWED = re.compile(
    rf"{re.escape(RELEASES_URL)}[1-9]"
    rf"|{re.escape(SOURCE_URL)}catalogue/[a-z0-9-]{{1,200}}/"
    rf"|{re.escape(API_URL)}\?[a-zA-Z0-9_.~%&=+-]+"
)
MAX_BYTES = 5_000_000


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Refuses redirects, so a moved or hijacked domain cannot send us elsewhere."""

    def redirect_request(self, *args):
        """Stop the build instead of following the redirect."""
        raise Blocked("the site redirects to another address")


OPENER = urllib.request.build_opener(NoRedirect)


def fetch_text(url, content_type, max_bytes=MAX_BYTES):
    """Return the text served by one of the two allowed HTTPS sites."""
    if not ALLOWED.fullmatch(url):
        raise Blocked("address not allowed")
    request = urllib.request.Request(url, headers={"User-Agent": "anime-release-tracker/1.0"})
    try:
        with OPENER.open(request, timeout=30) as response:
            if response.headers.get_content_type() != content_type:
                raise Blocked("unexpected content type")
            body = response.read(max_bytes + 1)
    except http.client.HTTPException:
        raise ConnectionError("invalid HTTP reply") from None
    if len(body) > max_bytes:
        raise Blocked("the reply is too large")
    try:
        return body.decode("utf-8")
    except UnicodeDecodeError:
        raise Blocked("the reply is not UTF-8 text") from None
