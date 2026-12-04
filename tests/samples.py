"""Made-up data shared by the tests. Nothing here touches the network."""

ANIME = {
    "title": "A",
    "season": "S1",
    "cover": "https://cdn.myanimelist.net/images/anime/1015/138006.jpg",
    "rating": 4.1,
    "genres": ["Action"],
    "episodes": [{"number": "1", "date": "2026-12-04T18:17:00Z"}],
}


def card(title, info="S1 · Épisode 1", language="vostfr"):
    """Return the HTML of one anime card."""
    return (
        f'<div class="as-carte" data-url="/catalogue/x/" data-nom="{title}">'
        f'<a class="as-carte-lien" href="/catalogue/x/saison1/{language}/"><div><img src="x"></div>'
        f'<div><h3>{title}</h3><div class="as-carte-info"><svg><path d="M6"/></svg>'
        f'<span>{info}</span><span class="as-carte-temps">18:17</span></div></div></a></div>'
    )


def page(latest, title="Derniers épisodes ajoutés | Anime-Sama", day="Mercredi 2 décembre"):
    """Return a whole source page with the given latest releases, then older ones."""
    older = "".join(card(f"Dubbed {i}", language="vf") for i in range(20))
    return (
        f'<title>{title}</title><h2 class="nv-jour">{day}</h2>'
        f'<div><script>"<div>"</script>{latest}{older}</div>'
    )
