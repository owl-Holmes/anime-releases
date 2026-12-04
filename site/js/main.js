/** Loads the data, reacts to the visitor and draws the current view. */

import { animeCard, element, genreSection } from "./components.js";
import { paginate, selectView } from "./library.js";

const MAIN_GENRES = 6; // Genres always visible in the bar. The others are under "Plus".

const $ = (id) => document.getElementById(id);
const state = { animes: [], genres: {}, page: 1, emptyMessage: "Aucun anime à afficher." };

/** Highlights the active genre. Clicking it again goes back to the home page. */
function markGenre(active) {
  for (const link of document.querySelectorAll("[data-genre]")) {
    const { genre } = link.dataset;
    const isActive = genre === active;
    link.href = isActive ? "#/" : `#/genre/${encodeURIComponent(genre)}`;
    link.ariaCurrent = isActive ? "page" : null;
  }
}

/** Draws the view that matches the address and the search fields. */
function render() {
  const view = selectView(state.animes, state.genres, {
    hash: location.hash,
    query: $("search").value,
    genre: $("genre").value,
    minRating: Number($("rating").value),
  });
  const { page, pages, items } = paginate(view.animes, state.page);
  state.page = page;

  markGenre(view.genre);
  $("title").textContent = view.title;
  $("filters").hidden = !view.advanced;
  $("list").className = view.groups ? "" : "grid";
  $("list").replaceChildren(...(view.groups?.map(genreSection) ?? items.map(animeCard)));
  $("pages").hidden = Boolean(view.groups) || pages === 1;
  $("page").textContent = `Page ${page} / ${pages}`;
  $("previous").disabled = page === 1;
  $("next").disabled = page === pages;
  $("empty").hidden = view.animes.length > 0;
  $("empty").textContent = state.emptyMessage;
}

/** Draws the first page, after the visitor changed the view. */
function showFirstPage() {
  state.page = 1;
  render();
}

/** Moves by the given number of pages and scrolls back to the title. */
function turnPage(step) {
  state.page += step;
  render();
  $("title").scrollIntoView({ block: "center" });
}

/** Shows or hides the extra rows of genres. */
function toggleGenres() {
  const open = $("more-genres").hidden;
  $("more-genres").hidden = !open;
  $("more").setAttribute("aria-expanded", open);
  $("more").textContent = open ? "Moins" : "Plus";
}

/** Fills the genre bar and the genre filter. */
function showGenres() {
  Object.entries(state.genres).forEach(([genre, label], index) => {
    const link = element("a", "", label);
    link.dataset.genre = genre;
    $(index < MAIN_GENRES ? "genres" : "more-genres").append(link);
    $("genre").append(new Option(label, genre));
  });
}

/** Reads a JSON file of this site. */
async function loadJson(file) {
  const response = await fetch(file, { cache: "no-cache" });
  if (!response.ok) throw new Error(`${file}: HTTP ${response.status}`);
  return response.json();
}

/** Loads the data, then draws the page. A failure shows a message instead. */
async function start() {
  try {
    [state.genres, state.animes] = await Promise.all([loadJson("genres.json"), loadJson("data.json")]);
    showGenres();
  } catch (error) {
    console.error(error);
    state.emptyMessage = "Impossible de charger les sorties.";
  }
  render();
}

$("search").addEventListener("input", showFirstPage);
$("filters").addEventListener("change", showFirstPage);
$("previous").addEventListener("click", () => turnPage(-1));
$("next").addEventListener("click", () => turnPage(1));
$("search-button").addEventListener("click", () => $("search").focus());
$("more").addEventListener("click", toggleGenres);
addEventListener("hashchange", () => {
  $("search").value = "";
  showFirstPage();
});

start();
