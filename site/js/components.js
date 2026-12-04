/** Builds page elements. Data is only ever set as text, never parsed as HTML. */

import { isNew } from "./library.js";

const SHOWN_EPISODES = 2;
const DATE_FORMAT = { month: "long", day: "numeric", year: "numeric" };

/** Creates an element. Strings among the children are added as text. */
export function element(tag, className = "", ...children) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  node.append(...children);
  return node;
}

/** The cover image, with the NEW badge after a recent release. */
function cover(anime) {
  const node = element("div", "cover");
  if (anime.cover) {
    const image = element("img");
    image.loading = "lazy";
    image.alt = "";
    image.src = anime.cover;
    node.append(image);
  }
  if (isNew(anime)) node.append(element("span", "new", "NEW"));
  return node;
}

/** The title, followed by the season from the second one on. */
function heading(anime) {
  const isFirstSeason = /^(s(aison )?1)?$/i.test(anime.season);
  const text = isFirstSeason ? anime.title : `${anime.title} - ${anime.season}`;
  const node = element("h2", "", text);
  node.title = text; // Long titles are cut, so the full one shows on hover.
  return node;
}

/** Five stars, filled up to the rating. */
function rating(anime) {
  const filled = element("span", "", "★★★★★");
  filled.style.width = `${Math.round((anime.rating || 0) * 2) * 10}%`; // Half-star steps.
  const stars = element("span", "stars", "★★★★★", filled);
  stars.setAttribute("aria-hidden", "true");
  return element("div", "rating", stars, anime.rating ? anime.rating.toFixed(1) : "-");
}

/** One episode number and its release date. Estimated dates start with "~". */
function episode({ number, date, estimated }) {
  const day = new Date(date).toLocaleDateString("en-US", DATE_FORMAT);
  return element("div", "episode", element("b", "", number.padStart(2, "0")), estimated ? `~${day}` : day);
}

/** An anime with its cover, rating and latest episodes. */
export function animeCard(anime) {
  const episodes = anime.episodes.slice(0, SHOWN_EPISODES).map(episode);
  const info = element("div", "info", heading(anime), rating(anime), ...episodes);
  return element("article", "anime", cover(anime), info);
}

/** A row of the list page, which opens on the animes of one genre. */
export function genreSection({ label, animes }) {
  const summary = element("summary", "", element("b", "", label));
  const newCount = animes.filter((anime) => isNew(anime)).length;
  if (newCount) summary.append(element("span", "new", `${newCount} NEW`));
  summary.append(element("span", "count", `${animes.length} anime${animes.length > 1 ? "s" : ""}`));

  const section = element("details", "", summary);
  const fill = () => section.append(element("div", "grid", ...animes.map(animeCard)));
  section.addEventListener("toggle", fill, { once: true });
  return section;
}
