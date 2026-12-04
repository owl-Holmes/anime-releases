# MyAnimes

[![MyAnimes - Open the site](.github/banner.svg)](https://owl-holmes.github.io/anime-releases/)

A static site that lists the latest anime episodes released with French subtitles (VOSTFR).
It hosts no video and links to no streaming site. GitHub Actions updates it every hour.

## How it works

1. `fetch` runs the tests, checks the source page and reads the new releases.
   Covers, ratings and genres come from the official MyAnimeList API.
2. `save` validates the data again and commits it to `site/data.json`.
3. `deploy` publishes the `site` folder to GitHub Pages.

If any step fails, the next ones do not run and the previous version stays online.

## Layout

| Path | Role |
| --- | --- |
| `tracker/web.py` | Downloads text. The only module that uses the network |
| `tracker/source.py` | Checks and reads the source page |
| `tracker/myanimelist.py` | Finds the cover, rating and genres of each season |
| `tracker/schema.py` | Rules that published data must follow |
| `tracker/store.py` | Reads, updates and writes the data file |
| `site/js/library.js` | Chooses which animes to show |
| `site/js/components.js` | Builds the page elements |
| `site/js/main.js` | Loads the data and handles clicks and searches |
| `site/js/theme.js` | Switches between the light and dark themes |
| `site/genres.json` | Allowed genres and their French labels |
| `tests/` | Offline tests, including hostile pages |

There are no dependencies to install: only Python 3.12+ and Node 22+ (for the tests).

## Setup

1. Create a client ID at <https://myanimelist.net/apiconfig>. In **Settings > Secrets and
   variables > Actions**, save it as `MAL_CLIENT_ID`.
   Without it, the site has no covers, ratings or genres.
2. In **Settings > Pages**, set the source to **GitHub Actions**.
3. Push to `main`.

## Development

```sh
python -m unittest                      # Python tests
node --test                             # JavaScript tests
python -m http.server --directory site  # Preview at http://localhost:8000
```

## Security

- Web content is only read as text, over HTTPS, from two fixed addresses. Redirects are refused.
- The build stops if the source's name, page format or known animes disappear.
- Data must match a strict allowlist, checked once after fetching and again before publishing.
- The job that reads external sites cannot write to the repository or the live site.
- The page only runs its own scripts, and data is never interpreted as HTML.

When the build stops because the source really changed, check the site by hand, then update
the expected format at the top of `tracker/source.py`.

## Disclaimer

MyAnimes is a personal, informational project. It only shows which episodes have been released:
titles, episode numbers and dates.

- It does not host, stream or download any video, and does not link to any.
- It is not affiliated with or endorsed by MyAnimeList, the source site or any rights holder.
- Titles and cover images belong to their respective owners. Covers are displayed from
  MyAnimeList's servers and are not stored here.

Rights holders can ask for content to be removed by opening an issue.
