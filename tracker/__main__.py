"""Command line entry point.

    python3 -m tracker update            fetch new releases into site/data.json
    python3 -m tracker validate <file>   check a data file before publishing it
"""

import sys
import traceback
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

from . import Blocked, myanimelist, source, store
from .schema import DATE_FORMAT

DATA = Path(__file__).resolve().parent.parent / "site" / "data.json"


def update():
    """Add the latest releases to the published data."""
    now = datetime.now(timezone.utc).strftime(DATE_FORMAT)
    animes = store.load(DATA)
    releases = source.latest_releases(animes)
    changed = store.add_releases(animes, releases, now)
    store.add_previous_episodes(animes)
    pages = {release["title"]: release["page"] for release in releases}
    myanimelist.enrich(animes, changed, pages)
    store.save(DATA, animes)
    print(f"{len(changed)} anime(s) updated")


def explain(error):
    """Describe an error without repeating its message, which may come from the web."""
    if isinstance(error, Blocked):
        return str(error)
    if isinstance(error, urllib.error.HTTPError):
        return f"the site answered with status {error.code}"
    where = traceback.extract_tb(error.__traceback__)[-1]
    return f"{type(error).__name__} in {where.name}, line {where.lineno}"


def main(arguments):
    """Run the requested command and report any failure safely."""
    try:
        match arguments:
            case ["update"]:
                update()
            case ["validate", path]:
                store.load(Path(path))
                print("The data is valid")
            case _:
                sys.exit(__doc__)
    except Exception as error:  # Nothing may reach the default traceback printer.
        sys.exit(f"::error::Build blocked: {explain(error)}")


if __name__ == "__main__":
    main(sys.argv[1:])
