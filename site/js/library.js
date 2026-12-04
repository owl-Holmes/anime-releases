/** Chooses which animes to show. Pure functions, without any access to the page. */

const DAY = 24 * 60 * 60 * 1000;
const AIRING_DAYS = 8; // The home page shows a whole week, plus the rest of its first day.
const NEW_DAYS = 3; // The NEW badge stays for 72 hours after a release.
export const PAGE_SIZE = 16;

/** Tells whether the latest episode came out in the last given days. */
function releasedWithin(anime, days, now) {
  const latest = Math.max(...anime.episodes.map((episode) => Date.parse(episode.date)));
  return now - latest < days * DAY;
}

/** Both tell about the latest release. The time can be set by the tests. */
export const isAiring = (anime, now = Date.now()) => releasedWithin(anime, AIRING_DAYS, now);
export const isNew = (anime, now = Date.now()) => releasedWithin(anime, NEW_DAYS, now);

/** Returns [{ label, animes }] for every genre in use, sorted by title. */
export function groupByGenre(animes, genres) {
  const sorted = [...animes].sort((a, b) => a.title.localeCompare(b.title, "fr"));
  const groups = Object.entries(genres).map(([genre, label]) => ({
    label,
    animes: sorted.filter((anime) => anime.genres.includes(genre)),
  }));
  groups.push({ label: "Sans catégorie", animes: sorted.filter((anime) => !anime.genres.length) });
  return groups.filter((group) => group.animes.length);
}

/**
 * Returns the title and animes of the current view, and its genre if it has one.
 * The view comes from the address (#/liste, #/genre/Action...) and the search fields.
 */
export function selectView(animes, genres, { hash, query, genre, minRating }) {
  const [view, argument] = hash.replace(/^#\/?/, "").split("/");
  const text = query.trim().toLowerCase();
  const found = animes.filter((anime) => anime.title.toLowerCase().includes(text));

  if (view === "recherche") {
    const matches = (anime) =>
      (!genre || anime.genres.includes(genre)) && (anime.rating || 0) >= minRating;
    return { title: "Recherche avancée", animes: found.filter(matches), advanced: true };
  }
  if (text) return { title: "Recherche", animes: found };
  if (view === "liste") return { title: "Liste", animes, groups: groupByGenre(animes, genres) };
  if (view === "nouveau") {
    return { title: "Nouveau", animes: animes.filter((anime) => isNew(anime)) };
  }
  if (view === "genre") {
    const wanted = Object.keys(genres).find((name) => encodeURIComponent(name) === argument);
    return {
      genre: wanted,
      title: genres[wanted] || "Genre inconnu",
      animes: animes.filter((anime) => anime.genres.includes(wanted)),
    };
  }
  return { title: "En cours", animes: animes.filter((anime) => isAiring(anime)) };
}

/** Returns one page of items, keeping the page number within bounds. */
export function paginate(items, wantedPage) {
  const pages = Math.max(1, Math.ceil(items.length / PAGE_SIZE));
  const page = Math.min(Math.max(1, wantedPage), pages);
  return { page, pages, items: items.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE) };
}
