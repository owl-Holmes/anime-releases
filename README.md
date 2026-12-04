# MyAnimes

[![MyAnimes - Open the site](.github/banner.svg)](https://owl-holmes.github.io/anime-releases/)

A static site that lists the latest anime episodes released with French subtitles (VOSTFR).
It hosts no video and links to no streaming site. GitHub Actions updates it every two hours.

## How it works

1. `fetch` runs the tests, checks the source site and reads the releases of the last four weeks.
   Covers, ratings and genres come from MyAnimeList, through the public [Tenrai](https://tenrai.org) API.
2. `save` validates the data again and commits it to `site/data.json`.
3. `deploy` publishes the `site` folder to GitHub Pages.

If any step fails, the next ones do not run and the previous version stays online.

A second workflow, `refresh.yml`, starts this one every two hours. To stop it, disable it in the
**Actions** tab.

## Layout

| Path | Role |
| --- | --- |
| `tracker/web.py` | Downloads text. The only module that uses the network |
| `tracker/source.py` | Checks the source site and reads its releases |
| `tracker/page.py` | Turns the source's HTML into plain text |
| `tracker/myanimelist.py` | Adds the cover, rating and genres |
| `tracker/tenrai.py` | Reads the MyAnimeList data and checks every value |
| `tracker/matching.py` | Finds the right season among the search results |
| `tracker/schema.py` | Rules that published data must follow |
| `tracker/store.py` | Reads, updates and writes the data file |
| `site/js/library.js` | Chooses which animes to show |
| `site/js/components.js` | Builds the page elements |
| `site/js/main.js` | Loads the data and handles clicks and searches |
| `site/js/theme.js` | Switches between the light and dark themes |
| `site/fonts/` | Fonts, so that visitors never contact a font provider |
| `site/css/` | Styles: fonts, theme, base layout, header, cards and other content |
| `site/genres.json` | Allowed genres and their French labels |
| `tests/` | Offline tests, including hostile pages |

There are no dependencies to install: only Python 3.12+ and Node 22+ (for the tests).

## Setup

1. In **Settings > Pages**, set the source to **GitHub Actions**.
2. Push to `main`.

No secret or API key is needed.

## Development

```sh
python -m unittest                      # Python tests
node --test                             # JavaScript tests
python -m http.server --directory site  # Preview at http://localhost:8000
```

## Security

- Web content is only read as text, over HTTPS, from two fixed sites. Redirects are refused.
- The build stops if the source's name, page format or known animes disappear.
- The MyAnimeList API is not trusted: one unexpected value stops the build, and none of its text
  is published.
- Data must match a strict allowlist, checked once after fetching and again before publishing.
- The job that reads external sites cannot write to the repository or the live site.
- The page only runs its own scripts, and data is never interpreted as HTML.

When the build stops because the source really changed, check the site by hand, then update
the expected format at the top of `tracker/source.py`, or the address in `tracker/web.py`.

## Disclaimer

MyAnimes is a personal, informational project. It only shows which episodes have been released:
titles, episode numbers and dates.

- It does not host, stream or download any video, and does not link to any.
- It is not affiliated with or endorsed by MyAnimeList, the source site or any rights holder.
- Titles and cover images belong to their respective owners. Covers are displayed from
  MyAnimeList's servers and are not stored here.

Rights holders can ask for content to be removed by opening an issue.
