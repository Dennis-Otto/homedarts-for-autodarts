// The films of the user: which one a moment gets, and how the page has it ready before.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { loadCards } from "./dom.mjs";
import { asked, browser, say, settled } from "./show.mjs";
import { atHome, Films, playerKey, pointsOf } from "../../custom_components/homedarts/frontend/show/films.js";

const { nameKey } = await loadCards();
const FOLDER = "media-source://media_source/local/homedarts/films";

const fact = (type, more = {}) => ({ id: 1, type, seat: 1, ...more });
const visit = (points, more = {}) =>
  fact("visit", { beds: ["T20", "T20", "T20"], points, worth: { value: points, unit: "points" }, bust: false, ...more });
const film = (file, moment, more = {}) => ({
  ...{ file, moment, player: null, picture: false, size: 1000, changed: 1, url: `/media/${file}?authSig=x` },
  ...more,
});
const list = (films, problems = []) => ({ films, problems, folder: FOLDER });
const fileOf = (url) => /\/media\/(.+)\?/.exec(url)[1];

// The films of a page; `answers` are what the network says instead of a film.
function store(answers = {}) {
  const fetched = [];
  const made = new Films({
    nameKey,
    // One byte of a film only says whether it is there.
    fetch: async (url, { headers } = {}) => {
      fetched.push(`${headers ? "is there: " : ""}${fileOf(url)}`);
      const said = answers[fileOf(url)];
      if (said instanceof Error) throw said;
      return said ?? { ok: true, blob: async () => new Blob([fileOf(url)]) };
    },
  });
  return { made, fetched };
}

// Says for each film that the page asks about whether the browser can play it.
async function answer(count, plays = () => true) {
  for (let place = 0; place < count; place += 1) {
    while (asked.length <= place) await settled(1);
    const shown = asked[place];
    const yes = shown.localName === "img" ? "load" : "loadedmetadata";
    say(shown, plays(shown.src) ? yes : "error");
  }
}

test("the players of films are one where the integration takes them for one", () => {
  // The integration's test reads the same cases (tests/test_films.py).
  const cases = JSON.parse(readFileSync(new URL("../fixtures/film_names.json", import.meta.url), "utf8"));
  for (const names of cases.players) {
    assert.equal(new Set(names.map((name) => playerKey(name, nameKey))).size, 1, names.join(" | "));
  }
  assert.deepEqual(pointsOf("180"), { finish: false, points: 180, more: false });
  assert.deepEqual(pointsOf("checkout_100+"), { finish: true, points: 100, more: true });
  assert.equal(pointsOf("bust"), null);
});

test("a moment gets the film that says it best, by chance one of several, and a player's own", (t) => {
  const { made } = store();
  made.take(
    list([
      film("180.mp4", "180"),
      film("180+2.mp4", "180"),
      film("100+.mp4", "100+"),
      film("140+.mp4", "140+"),
      film("26-alex.mp4", "26", { player: "alex" }),
      film("26.mp4", "26"),
      film("0.gif", "0"),
      film("leg_won.mp4", "leg_won"),
      film("checkout_100+.mp4", "checkout_100+"),
      film("checkout_170.mp4", "checkout_170"),
      film("match_won-sam.mp4", "match_won", { player: "sam" }),
    ])
  );
  const names = { 1: "Alex", 2: "Sam", 3: null };
  const of = (what) => made.find(what, names)?.file ?? null;
  const chance = t.mock.method(Math, "random", () => 0);
  assert.equal(of(visit(180)), "180.mp4");
  chance.mock.mockImplementation(() => 0.99);
  assert.equal(of(visit(180)), "180+2.mp4");
  assert.deepEqual(
    [99, 100, 139, 140, 177].map((points) => of(visit(points))),
    [null, "100+.mp4", "100+.mp4", "140+.mp4", "140+.mp4"]
  );
  assert.deepEqual(
    [1, 2, 3].map((seat) => of(visit(26, { seat }))),
    ["26-alex.mp4", "26.mp4", "26.mp4"]
  );
  // What the game counts, where it counts points; a bust and a visit that ended early have none.
  assert.equal(of(visit(60, { worth: { value: 0, unit: "points" } })), "0.gif");
  assert.deepEqual(["marks", "strokes"].map((unit) => of(visit(180, { worth: { value: 26, unit } }))), [null, null]);
  assert.equal(of(visit(180, { worth: null })), null);
  assert.deepEqual([of(visit(180, { bust: true })), of(visit(0, { beds: ["MISS"] }))], [null, null]);
  assert.deepEqual(
    [40, 100, 170, null].map((checkout) => of(fact("leg_won", { checkout }))),
    ["leg_won.mp4", "checkout_100+.mp4", "checkout_170.mp4", "leg_won.mp4"]
  );
  // A team wins together: the film of one of them plays.
  assert.equal(of(fact("match_won", { winners: [1, 2] })), "match_won-sam.mp4");
  assert.equal(of(fact("match_won", { winners: [1] })), null);
});

test("the page gets the films ahead of time, the greatest moments first, as many as fit", async (t) => {
  browser(t);
  const { made, fetched } = store({ "gone.mp4": { ok: false, status: 404 } });
  const heard = [];
  made.watchers.add(() => heard.push(made.problems.map(({ file, problem }) => `${file}: ${problem}`)));
  made.take(
    list(
      [
        film("0.gif", "0", { picture: true }),
        film("180.mp4", "180", { size: 30_000_000 }),
        film("huge.mp4", "leg_won", { size: 90_000_000 }),
        film("170.mp4", "checkout_170", { size: 30_000_000 }),
        film("won.mp4", "match_won"),
        film("gone.mp4", "bust"),
      ],
      [{ file: "winner.mp4", problem: "name" }]
    )
  );
  // The browser can't play the large one, which is too large to keep.
  await Promise.all([made.keep(), made.keep(), answer(5, (src) => !/huge/.test(src))]);
  assert.deepEqual(fetched, ["won.mp4", "170.mp4", "is there: huge.mp4", "gone.mp4", "0.gif", "180.mp4"]);
  assert.deepEqual(
    made.all.filter((one) => one.kept).map((one) => one.file),
    ["0.gif", "180.mp4", "170.mp4", "won.mp4"]
  );
  assert.deepEqual(heard, [["winner.mp4: name"], ["winner.mp4: name", "huge.mp4: play"]]);
  assert.equal(made.find(fact("leg_won"), {}), null);
  // The next time only what is missing: nothing is fetched twice, and nothing asked twice.
  const before = asked.length;
  await made.keep();
  assert.deepEqual([fetched.length, asked.length], [7, before]);
});

test("a film that didn't come is no film that doesn't play, and each new list gives it another chance", async (t) => {
  browser(t);
  const answers = { "180.mp4": new Error("offline"), "0.gif": { ok: false, status: 503 } };
  const { made } = store(answers);
  const films = [film("180.mp4", "180", { size: 90_000_000 }), film("0.gif", "0", { picture: true, size: 90_000_000 })];
  made.take(list(films));
  await Promise.all([made.keep(), answer(2, () => false)]);
  assert.deepEqual([made.all.map(({ plays }) => plays), made.problems], [[true, true], []]);
  // Somebody tries it: only what the browser can't read is the film's own fault.
  const [first, second] = made.all;
  assert.deepEqual([await made.failed(first, { unreadable: true }), await made.failed(first, {})], [false, false]);
  delete answers["180.mp4"];
  answers["0.gif"] = { ok: true, body: { cancel: async () => Promise.reject(new Error("over already")) } };
  assert.deepEqual([await made.failed(first, { unreadable: false }), first.plays], [false, true]);
  assert.deepEqual([await made.failed(first, { unreadable: true }), await made.failed(second, { unreadable: true })], [true, true]);
  assert.equal(made.problems.length, 2);
  made.take(list(films));
  assert.deepEqual([made.all[0] === first, first.plays, first.checked, made.problems], [true, true, false, []]);
});

test("a page knows by its address whether it is at home", () => {
  const home = ["/media/x.mp4", "http://homeassistant:8123/", "http://homeassistant.local:8123/", "http://10.0.0.5/", "http://192.168.178.20:8123/", "http://172.20.1.2/", "http://ha.fritz.box/", "http://[fd00::1]:8123/", "http://127.0.0.1/"];
  assert.deepEqual(home.filter((address) => !atHome(address)), []);
  const away = ["https://abc.ui.nabu.casa/", "https://home.example.com/", "http://172.40.1.2/", "http://1.2.3.4/", "https://10.example.com/"];
  assert.deepEqual(away.filter(atHome), []);
});

test("a film stays in memory while its file is the same, and leaves it with the file", async (t) => {
  browser(t);
  const freed = t.mock.method(URL, "revokeObjectURL", () => {});
  const { made } = store();
  made.take(list([film("180.mp4", "180"), film("bust.mp4", "bust")]));
  await Promise.all([made.keep(), answer(2)]);
  const [first, second] = made.all;
  const address = "/media/180.mp4?authSig=new";
  made.take(list([film("180.mp4", "180", { url: address }), film("bust.mp4", "bust", { changed: 2 })]));
  assert.equal(made.all[0], first);
  assert.deepEqual(made.source(first).addresses, [first.kept.address, address]);
  assert.deepEqual(
    freed.mock.calls.map((call) => call.arguments[0]),
    [second.kept.address]
  );
  assert.deepEqual([made.all[1].kept, made.all[1].checked], [null, false]);
});

test("the sound of a film comes from memory, or over the network where it is small enough", async () => {
  const { made, fetched } = store({ "lost.mp4": { ok: false, status: 404 } });
  made.take(
    list([
      film("180.mp4", "180"),
      film("long.mp4", "bust", { size: 30_000_000 }),
      film("0.gif", "0", { picture: true }),
      film("lost.mp4", "leg_won"),
    ])
  );
  const [short, long, picture, lost] = made.all;
  const read = async (one) => new TextDecoder().decode(await made.source(one).sound());
  assert.equal(await read(short), "180.mp4");
  short.kept = { blob: new Blob(["from memory"]), address: "blob:1" };
  assert.equal(await read(short), "from memory");
  assert.deepEqual(fetched, ["180.mp4"]);
  assert.deepEqual([made.source(long).sound, made.source(picture).sound], [null, null]);
  await assert.rejects(read(lost), /404/);
  // Where the network costs money, a film is read once: it brings its own sound.
  await assert.rejects(made.source(lost, true).sound(), /its own sound/);
  assert.equal(new TextDecoder().decode(await made.source(short, true).sound()), "from memory");
});

test("a browser that says nothing about a film may play it all the same", async (t) => {
  browser(t);
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const { made } = store();
  made.take(list([film("180.mp4", "180")]));
  const kept = made.keep();
  while (!asked.length) await settled(1);
  t.mock.timers.tick(8000);
  await kept;
  assert.deepEqual([made.all[0].plays, made.problems], [true, []]);
});
