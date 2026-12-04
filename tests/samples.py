"""Made-up data shared by the tests. Nothing here touches the network."""

from tracker.source import DAYS

ANIME = {
    "title": "A",
    "season": "Saison 1",
    "cover": "https://cdn.myanimelist.net/images/anime/1015/138006.jpg",
    "rating": 4.1,
    "genres": ["Action"],
    "episodes": [{"number": "1", "date": "2026-12-04T18:17:00Z"}],
}


def card(title, info="Saison 1 · Épisode 1", language="vostfr"):
    """Return the HTML of one anime card."""
    return (
        f'<div class="as-carte" data-url="/catalogue/x/" data-nom="{title}">'
        f'<a class="as-carte-lien" href="/catalogue/x/saison1/{language}/"><div><img src="x"></div>'
        f'<div><h3>{title}</h3><div class="as-carte-info"><svg><path d="M6"/></svg>'
        f'<span>{info}</span><span class="as-carte-temps">10h20</span></div></div></a></div>'
    )


def page(latest, heading="Anime-Sama : streaming", days=tuple(sorted(DAYS))):
    """Return a whole source page with the given latest releases."""
    planning = "".join(
        f'<div id="{day}">{"".join(card(f"{day} {i}") for i in range(4))}</div>' for day in days
    )
    # Like the real page, other sections hold cards without any episode.
    catalogue = card("Catalogue").replace("as-carte-info", "other") * 100
    return (
        f"<h1>{heading}</h1>{planning}"
        f'<div id="containerAjoutsAnimes"><script>"<div>"</script>{latest}</div>'
        f'<div id="containerAjoutsScans">{card("Scan")}</div>'
        f'<div id="containerClassiques">{catalogue}</div>'
    )
