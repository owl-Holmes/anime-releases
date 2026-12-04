/** Run with: node --test */

import assert from "node:assert/strict";
import { test } from "node:test";
import { groupByGenre, isAiring, isNew, PAGE_SIZE, paginate, selectView } from "../site/js/library.js";

const GENRES = { Action: "Action", "Slice of Life": "Tranche de vie" };
const FIELDS = { hash: "", query: "", genre: "", minRating: 0 };

function anime(title, daysAgo, genres = [], rating = null) {
  const date = new Date(Date.now() - daysAgo * 86400000).toISOString();
  return { title, season: "", rating, genres, episodes: [{ number: "1", date }] };
}

const ANIMES = [
  anime("Zed", 0, ["Action"], 4.5),
  anime("Bee", 10, ["Slice of Life"], 3),
  anime("Old", 90),
];
const titles = (fields) =>
  selectView(ANIMES, GENRES, { ...FIELDS, ...fields }).animes.map((item) => item.title);

test("badges depend on the latest release", () => {
  const now = Date.parse("2026-12-04T12:00:00Z");
  const released = (date) => ({ episodes: [{ date: "2020-01-01" }, { date }] });
  assert.equal(isNew(released("2026-12-01T12:01:00Z"), now), true);
  assert.equal(isNew(released("2026-12-01T12:00:00Z"), now), false);
  assert.equal(isAiring(released("2026-11-10"), now), true);
  assert.equal(isAiring(released("2026-10-01"), now), false);
});

test("each address shows its own animes", () => {
  assert.deepEqual(titles({}), ["Zed", "Bee"]);
  assert.deepEqual(titles({ hash: "#/nouveau" }), ["Zed"]);
  assert.deepEqual(titles({ hash: "#/genre/Slice%20of%20Life" }), ["Bee"]);
  assert.deepEqual(titles({ hash: "#/genre/%" }), []);
  assert.equal(selectView(ANIMES, GENRES, { ...FIELDS, hash: "#/genre/Action" }).genre, "Action");
});

test("search covers every anime and combines with filters", () => {
  assert.deepEqual(titles({ query: " OLD " }), ["Old"]);
  assert.deepEqual(titles({ hash: "#/recherche", minRating: 4 }), ["Zed"]);
  assert.deepEqual(titles({ hash: "#/recherche", genre: "Action", query: "bee" }), []);
});

test("the list groups animes by genre, without losing any", () => {
  const labels = groupByGenre(ANIMES, GENRES).map((group) => group.label);
  assert.deepEqual(labels, ["Action", "Tranche de vie", "Sans catégorie"]);
});

test("pages stay within bounds", () => {
  const items = Array.from({ length: PAGE_SIZE + 1 }, (_, index) => index);
  assert.equal(paginate(items, 1).items.length, 16);
  assert.deepEqual(paginate(items, 99), { page: 2, pages: 2, items: [PAGE_SIZE] });
  assert.deepEqual(paginate([], 0), { page: 1, pages: 1, items: [] });
});
