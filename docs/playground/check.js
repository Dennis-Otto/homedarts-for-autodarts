/*
 * "Check my skin": what a skin gets wrong that nobody sees at the own board. Each part draws
 * the skin on the stage and says what it finds; PLAN is the whole check, for the page and for
 * check-skin.mjs. The words for a finding are in texts.js, by its code.
 */

// The screens on which people have a scoreboard, in CSS pixels. `full` is a card at full
// height, as on a TV; on a phone and in a column, a scene has the shape that the skin gives it.
export const SIZES = {
  tv: { width: 1280, height: 720, full: true },
  tablet: { width: 800, height: 1180, full: true },
  phone: { width: 390, height: 780, full: false },
  column: { width: 500, height: 820, full: false },
};

// A drawing that takes longer is felt between the dart and the scoreboard.
const SLOW = 100;
// A text that is lower than this can't be read: on a phone in the hand, and on a TV from three
// metres.
const SMALL = { tv: 14, tablet: 10, phone: 8, column: 8 };
// What everybody looks for from three metres, the score of whoever throws and what to throw next,
// should be read at a glance: twice as large as what good eyes can just make out there. A party of
// more than so many sides has no room for it.
const GLANCE = 2 * SMALL.tv;
const PARTY = 4;
// Less than this of a text says nothing any more.
const HARDLY = 0.4;
// A picture of a game that is wider than this has more than any screen shows, on the new game screen
// of the card and on a page of the skin, and one whose sides differ by more than this part isn't square.
const LARGE_PICTURE = { card: 400, page: 1000 };
const SKEWED = 0.1;
// Pictures of so many bytes, a still one, a moving one and all that move, take long to load.
const LARGE_FILE = { still: 5e5, moving: 1e6, all: 10e6 };
// How loud a part of the music should be, in decibels, how far beside that is worth a word, and how many of its bars
// play (barsOf() in show/score.js of the integration): what is behind them only rings out.
const [LOUDNESS, BESIDE] = [-18, 6];
// So many seconds count together, and not at all where they are this much quieter than the whole: the rests of a
// melody and the end of a drum say nothing of how loud it is.
const [STRETCH, REST] = [0.4, 0.1];
const BARS = [32, 16, 8, 4, 2, 1];
const STEADY = ["calm", "grow", "full", "dark"];
// The contrast that WCAG 2.2 asks for, of a large text and of any other.
const [LARGE_CONTRAST, CONTRAST] = [3, 4.5];
const LARGE_TEXT = 24;
// How many findings of one kind say enough.
const ENOUGH = 3;
// A name that is HTML, and one that ends an attribute: where a skin puts it in as it is, an
// element with the mark is in the scene.
const MARK = "homedarts-check";
const HOSTILE = [`<b ${MARK}>B</b>`, `" ${MARK}="`, `' ${MARK}='`, "</div></section>", "<!--", "&lt;", "${1}", "\\u003cb"];

const BROKEN = /\b(?:undefined|NaN|Infinity)\b|\[object \w+\]/;

const SCROLLS = /^(?:auto|scroll)$/;

const ADDRESSES = /\bhttps?:\/\/[^\s"'`)]+/g;

// What each finding is worth: an error shows on somebody's scoreboard, a warning may, and a
// hint is for the author to decide.
const finding = (level, code, values = {}, at = {}) => ({ level, code, ...values, ...at });

const skewed = (size) => size !== null && Math.abs(size.width - size.height) > SKEWED * size.width;
const megabytes = (bytes) => Math.max(Math.round(bytes / 1e5) / 10, 0.1);

// The width and the height of a picture or a film; null for one that doesn't load.
async function sizeOf({ window: { document } }, address, film = false) {
  if (!film) {
    const image = Object.assign(document.createElement("img"), { src: address });
    return image.decode().then(() => ({ width: image.naturalWidth, height: image.naturalHeight }), () => null);
  }
  const video = Object.assign(document.createElement("video"), { preload: "metadata" });
  const size = await new Promise((resolve) => {
    video.addEventListener("loadedmetadata", () => resolve({ width: video.videoWidth, height: video.videoHeight }));
    video.addEventListener("error", () => resolve(null));
    video.src = address;
  });
  video.removeAttribute("src");
  video.load();
  return size;
}

// A file, or null where another address doesn't hand it out, which shows it all the same.
const fileOf = ({ window }, address) => window.fetch(address).then((answer) => answer.blob(), () => null);

const average = (list) => list.reduce((sum, value) => sum + value, 0) / list.length;

// How long a sound is, in seconds, and how loud where it plays, both channels together as for LUFS; null for one
// that no browser plays.
async function soundOf({ window }, bring) {
  try {
    const buffer = await new window.OfflineAudioContext(1, 1, 44100).decodeAudioData(await bring());
    const { duration, length, numberOfChannels } = buffer;
    const long = Math.ceil((length * STRETCH) / duration);
    const powers = new Array(Math.ceil(length / long)).fill(0);
    for (let channel = 0; channel < numberOfChannels; channel += 1)
      buffer.getChannelData(channel).forEach((value, at) => (powers[Math.floor(at / long)] += (value * value) / long));
    const all = average(powers);
    return { duration, loud: 10 * Math.log10(average(powers.filter((power) => power >= REST * all))) };
  } catch {
    return null;
  }
}

// Whether a drawing moves by itself, which nothing stops then.
const MOVES = /<(?:animate|set)|@keyframes/;

// The texts of a scene with their places on the screen, as somebody sees them.
export function* textsOf(room, window) {
  const walker = window.document.createTreeWalker(room, window.NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const text = node.data.trim();
    const parent = node.parentElement;
    if (!text || parent.closest("style, title, desc")) continue;
    const range = window.document.createRange();
    range.selectNodeContents(node);
    // Chrome and Firefox measure the letters of an SVG as they were before `textLength` pressed
    // them together: only the element says how wide they are.
    const pressed = parent.hasAttribute("textLength") && parent.childNodes.length === 1;
    const box = (pressed ? parent : range).getBoundingClientRect();
    if (box.width && box.height && opacityOf(parent, room, window) > 0.05) yield { text, parent, box };
  }
}

function opacityOf(element, room, window) {
  let opacity = 1;
  for (let at = element; at && at !== room.parentNode; at = at.parentElement) {
    const style = window.getComputedStyle(at);
    if (style.visibility === "hidden") return 0;
    opacity *= Number(style.opacity);
  }
  return opacity;
}

// The side on which a text is cut off, by the scene or by something in it that hides what is
// beyond it; null where all of it shows, or where it ends in dots on purpose. A browser makes
// dots only in the block that the text stands in, not in one around it. In a page, somebody can
// scroll to what is further down, and sideways in a part of it.
function cutOff({ parent, box }, room, window, scrolls) {
  let block = null;
  // Dots say that a text goes on, and nothing about half a line.
  let dots = false;
  let [wide, high] = [false, false];
  for (let at = parent; at; at = at === room ? null : at.parentElement) {
    const style = window.getComputedStyle(at);
    if (style.display !== "inline") block ??= at;
    if (at !== room && (style.overflow === "visible" || style.display === "inline")) continue;
    dots ||= style.textOverflow === "ellipsis" && at === block;
    high ||= scrolls && SCROLLS.test(style.overflowY);
    wide ||= dots || (scrolls && at !== room && SCROLLS.test(style.overflowX));
    const edge = at.getBoundingClientRect();
    // A letter may be a little lower than its line.
    const slack = Math.max(2, box.height * 0.25);
    // The side at which it goes on, and how much of it is there to be seen.
    const across = (Math.min(box.right, edge.right) - Math.max(box.left, edge.left)) / box.width;
    const down = (Math.min(box.bottom, edge.bottom) - Math.max(box.top, edge.top)) / box.height;
    if (!wide && box.right > edge.right + 2) return { side: "right", seen: across };
    if (!wide && box.left < edge.left - 2) return { side: "left", seen: across };
    if (!high && box.bottom > edge.bottom + slack) return { side: "bottom", seen: down };
    if (!high && box.top < edge.top - slack) return { side: "top", seen: down };
  }
  return null;
}

// Colors ------------------------------------------------------------------------------------

// A color of the browser as its parts from 0 to 255 and how solid it is; null for one that it
// writes in another way.
export function partsOf(color) {
  const found = /^rgba?\(([\d.]+),? ([\d.]+),? ([\d.]+)(?:,? ?\/? ?([\d.]+))?\)$/.exec(color ?? "");
  return found ? [Number(found[1]), Number(found[2]), Number(found[3]), found[4] === undefined ? 1 : Number(found[4])] : null;
}

const over = (top, ground) => [0, 1, 2].map((part) => top[part] * top[3] + ground[part] * (1 - top[3])).concat(1);

function lightOf(color) {
  const [red, green, blue] = color.map((part) => (part / 255 <= 0.04045 ? part / 255 / 12.92 : ((part / 255 + 0.055) / 1.055) ** 2.4));
  return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
}

export function contrastOf(one, other) {
  const [light, dark] = [lightOf(one), lightOf(other)].sort((a, b) => b - a);
  return (light + 0.05) / (dark + 0.05);
}

// The color behind a text, from the element outwards through the scene to the card; null where
// a picture or a gradient lies there, of which nobody can tell.
function groundOf(element, window) {
  const layers = [];
  for (let at = element; at; at = at.parentElement ?? at.getRootNode().host) {
    const style = window.getComputedStyle(at);
    if (style.backgroundImage !== "none") return null;
    const color = partsOf(style.backgroundColor);
    if (!color) return null;
    layers.push(color);
    if (color[3] === 1) return layers.reduceRight((ground, layer) => over(layer, ground));
  }
  return null;
}

function contrastIn({ parent }, room, window) {
  const style = window.getComputedStyle(parent);
  const ground = groundOf(parent, window);
  const color = partsOf(style.color);
  if (!ground || !color) return null;
  // What fades fades towards its ground.
  const seen = over([color[0], color[1], color[2], color[3] * opacityOf(parent, room, window)], ground);
  const large = parseFloat(style.fontSize) >= LARGE_TEXT;
  const contrast = contrastOf(seen, ground);
  return contrast < (large ? LARGE_CONTRAST : CONTRAST) ? Math.round(contrast * 10) / 10 : null;
}

// Drawing -----------------------------------------------------------------------------------

// Shows a view on the first card, which it gives. A card with another setting or language takes
// its look anew, a moment later.
async function shown(stage, view) {
  stage.show({ ...stage.view, second: null, names: null, dark: true, choosing: false, page: null, ...view });
  const [card] = stage.cards;
  while (card._look && !card._look.settle) await null;
  return card;
}

// Draws a view at once, without the frame that the card waits for, and says how long the skin took.
async function draw(stage, view) {
  const card = await shown(stage, view);
  const began = performance.now();
  card._look?.settle();
  return performance.now() - began;
}

const pagesOf = (stage) => Object.keys(stage.registry.known.get(stage.view.skin)?.parts?.pages ?? {});

// Opens a page of the skin anew and gives its room, once it had a moment; null where it failed.
async function turned(stage, view) {
  await shown(stage, view);
  stage.cards[0]._look.pages.close();
  stage.cover(stage.view);
  await soon(stage);
  await soon(stage);
  return stage.page();
}

const soon = (stage) => new Promise((resolve) => stage.window.requestAnimationFrame(() => resolve()));

// Whether the scene says what to throw at in a game that has one target after the other, such as
// Bob's 27: without it, nobody can play. It counts how often it could and how often it does, as
// the number of a target can also be a score. What a canvas shows, nobody can read here.
function aimed(stage, move, aims) {
  const room = stage.scene();
  const { target, note, shortNote, noteKind, mode } = (room && stage.cards[0]._look.shown.state.game) || {};
  if (noteKind !== "aim" || (!target && mode !== "bull_off")) return;
  const texts = [...textsOf(room, stage.window)].map(({ text }) => text);
  const words = [note, shortNote, ...(/\d+/.exec(target) ?? [])].map((one) => new RegExp(`(?<!\\w)${one.replace(/[^\w ]/g, "\\$&")}(?!\\w)`));
  aims.first ??= { value: note, move };
  aims.wanted += 1;
  if (room.querySelector("canvas") || texts.some((text) => words.some((word) => word.test(text)))) aims.shown += 1;
}

// The moves of a game that differ most: its start, its middle, its last darts and its end.
export function keyMoves(count) {
  return [...new Set([0, 2, Math.floor(count / 2), count - 2, count - 1])].filter((move) => move >= 0 && move < count);
}

// What fades or flies counts where it ends, or the speed of the computer would decide what is
// found.
function arrive(room) {
  for (const animation of room.getAnimations({ subtree: true })) {
    try {
      animation.finish();
    } catch {
      // One without an end.
    }
  }
}

// The element of a text as its author wrote it, without what changes, such as a second class.
const tagOf = ({ localName, classList }) => `<${localName}${classList.length ? ` class="${classList[0]}"` : ""}>`;

// What everybody looks for on the TV, where a scene writes it smaller than a glance needs; where it
// stands in several places, the largest counts.
function* faint(stage, texts) {
  const { game } = stage.cards[0]._look.shown.state;
  // What a training plan brought is no game.
  if (!game || game.sides.length > PARTY) return;
  const { up, note } = game;
  for (const wanted of [up?.score, note].filter((one) => one !== null && one !== undefined)) {
    const found = texts.filter(({ text }) => text === String(wanted)).sort((one, other) => other.box.height - one.box.height);
    if (found.length && found[0].box.height >= SMALL.tv && found[0].box.height < GLANCE) yield found[0];
  }
}

// What a drawing shows that it shouldn't.
function look(stage, at, { size, contrast = false, room = stage.scene() }) {
  const { window } = stage;
  if (!room) return [];
  arrive(room);
  const found = [];
  const where = { ...at, size };
  const texts = [...textsOf(room, window)];
  if (size === "tv" && !at.page) {
    for (const text of faint(stage, texts)) {
      found.push(finding("hint", "faint", { value: text.text.slice(0, 40), tag: tagOf(text.parent), pixels: Math.round(text.box.height), least: GLANCE }, where));
    }
  }
  for (const text of texts) {
    const said = { value: text.text.slice(0, 40), tag: tagOf(text.parent) };
    const broken = BROKEN.exec(text.text);
    if (broken) found.push(finding("error", "broken", { value: broken[0], around: said.value }, where));
    const { side, seen } = cutOff(text, room, window, Boolean(at.page)) ?? {};
    if (seen < HARDLY) found.push(finding("error", "hidden", { ...said, side }, where));
    else if (side === "top" || side === "bottom") found.push(finding("warning", "cut_low", { ...said, side }, where));
    else if (side) found.push(finding("warning", "cut_off", { ...said, side }, where));
    else if (text.box.height < SMALL[size]) found.push(finding("warning", "small", { ...said, pixels: Math.round(text.box.height), least: SMALL[size] }, where));
    const weak = contrast ? contrastIn(text, room, window) : null;
    if (weak) found.push(finding("hint", "contrast", { ...said, contrast: weak }, where));
  }
  return found;
}

// The parts ---------------------------------------------------------------------------------

export const CHECKS = {
  // What the files say, without a drawing.
  async files(stage, { texts }) {
    const found = [];
    const skins = stage.skins();
    if (!skins.length) found.push(finding("error", "nothing"));
    if (skins.length > 1) found.push(finding("hint", "many", { value: skins.map(({ id }) => id).join(", ") }));
    for (const [file, text] of Object.entries(texts)) {
      if (file.includes("/")) found.push(finding("warning", "folder", { file }));
      // A readme or a licence loads nothing.
      if (!/\.(?:m?js|css|svg)$/.test(file)) continue;
      const code = text.replace(/\/\*[\s\S]*?\*\/|^\s*\/\/.*$/gm, "");
      for (const [address] of code.replace(/\bissues:\s*(["'`]).*?\1/g, "").matchAll(ADDRESSES)) {
        if (/^https?:\/\/(?:www\.w3\.org|localhost|127\.0\.0\.1)\b/.test(address)) continue;
        found.push(finding("warning", "internet", { file, value: address }));
      }
      if (/^\s*import\s[^(]*from\s*["']\.\//m.test(code)) found.push(finding("warning", "import", { file }));
    }
    return found;
  },

  // Every move of a game, as somebody plays it.
  async game(stage, { name, size = "tv" }) {
    const found = [];
    const moves = stage.games.moves(name);
    let [scenes, slowest] = [0, 0];
    const aims = { first: null, wanted: 0, shown: 0 };
    for (const move of moves.keys()) {
      const at = { name, full: SIZES[size].full };
      const took = await draw(stage, { ...at, move });
      if (stage.scene()) scenes += 1;
      // The first drawing also makes the card. One that takes long is drawn again: a busy moment
      // of the computer isn't the skin's.
      if (move && took > SLOW) {
        await draw(stage, { ...at, move: move - 1 });
        slowest = Math.max(slowest, Math.min(took, await draw(stage, { ...at, move })));
      }
      found.push(...look(stage, { name, move }, { size, contrast: move === 4 }));
      aimed(stage, move, aims);
      // Something that moves gets a frame now and then.
      if (move % 8 === 1) await soon(stage);
    }
    if (aims.shown < aims.wanted / 2) found.push(finding("warning", "no_target", aims.first, { name }));
    if (slowest > SLOW) found.push(finding("warning", "slow", { ms: Math.round(slowest) }, { name }));
    // The registry says the same failure only once, though it keeps every game from being drawn.
    const failed = stage.heard.some(({ level }) => level === "error") || stage.registry.known.get(stage.view.skin)?.failures.size;
    if (!scenes && !failed) found.push(finding("hint", "standard", {}, { name }));
    return found;
  },

  // The moves that differ most, on a screen of another size, with long names.
  async size(stage, { name, size }) {
    const found = [];
    for (const move of keyMoves(stage.games.moves(name).length)) {
      await draw(stage, { name, move, names: "long", full: SIZES[size].full });
      // The card learns its new size with the next frame.
      await soon(stage);
      await draw(stage, { name, move, names: "long", full: SIZES[size].full });
      found.push(...look(stage, { name, move, long: true }, { size }));
    }
    return found;
  },

  // The pictures of the games, on the new game screen. The skin says itself which still one didn't load.
  async pictures(stage) {
    const found = [];
    const card = await shown(stage, { name: "501", move: 4, full: true });
    // Also where the skin has a page for a new game, which leads there.
    card._openNewGame(false);
    const { skin } = card._look;
    const most = LARGE_PICTURE[Object.values(skin?.parts?.pages ?? {}).some((page) => page?.newGame) ? "page" : "card"];
    const moving = [];
    for (const { dataset } of card.shadowRoot.querySelectorAll("homedarts-picture")) {
      const { picture: value } = dataset;
      const own = card._look.picture(value);
      const still = own && (await sizeOf(stage, own.still));
      if (!still) {
        // The card has given it up, or will in a moment. Of an address that can't be one, the skin hears.
        if (own || card._look.unseen.has(value)) found.push(finding("warning", "picture_broken", { value }));
        continue;
      }
      if (skewed(still)) found.push(finding("warning", "picture_shape", { value, ...still }));
      if (still.width > most) found.push(finding("hint", "picture_large", { value, ...still, least: most / 2 }));
      const file = await fileOf(stage, own.still);
      const pair = own.moving && own.moving !== own.still;
      const alone = !pair && (own.moving || (own.loose ? await card._look.movesAlone(own.still) : MOVES.test(await file?.text())));
      if (alone) found.push(finding("hint", "moving_alone", { value }));
      else if (file?.size > LARGE_FILE.still) found.push(finding("hint", "picture_heavy", { value, megabytes: megabytes(file.size) }));
      if (!pair && !alone) continue;
      if (pair) {
        const size = await sizeOf(stage, own.moving, own.film);
        if (!size) {
          found.push(finding("warning", "moving_broken", { value }));
          continue;
        }
        if (skewed({ width: size.width / still.width, height: size.height / still.height })) found.push(finding("warning", "moving_shape", { value, ...size }));
      }
      const bytes = (pair ? await fileOf(stage, own.moving) : file)?.size;
      if (bytes === undefined) {
        found.push(finding("hint", "moving_far", { value }));
        continue;
      }
      moving.push({ value, bytes });
      if (bytes > LARGE_FILE.moving) found.push(finding("hint", "moving_large", { value, megabytes: megabytes(bytes) }));
    }
    if (!moving.length) return found;
    const all = moving.reduce((sum, { bytes }) => sum + bytes, 0);
    const [largest] = moving.sort((one, other) => other.bytes - one.bytes);
    const sums = { count: moving.length, all: megabytes(all), value: largest.value, megabytes: megabytes(largest.bytes) };
    return [...found, all > LARGE_FILE.all ? finding("hint", "moving_heavy", sums) : finding("note", "moving_size", sums)];
  },

  // Every file of its music: whether it plays, fits into its bars and is as loud as the others. What answers a dart is short, so
  // that it plays is all that anybody can say of it.
  async music(stage) {
    const found = [];
    await shown(stage, { name: "501", move: 4, full: true });
    const { music } = stage.registry.known.get(stage.view.skin) ?? {};
    for (const [place, { bpm, beats, bars, parts, hooks, answers }] of (music?.pieces ?? []).entries()) {
      const all = [...Object.entries(parts).map(([part, sounds]) => [part, `parts.${part}`, sounds]), ["hooks", "hooks", hooks]];
      for (const name of ["note", "roll"]) if (answers?.[name]) all.push([name, `answers.${name}`, [answers[name]]]);
      for (const [part, name, sounds] of all) {
        for (const [index, bring] of sounds.entries()) {
          const value = `music.pieces[${place}].${name}${sounds.length > 1 ? `[${index}]` : ""}`;
          const sound = await soundOf(stage, bring);
          if (!sound) {
            found.push(finding("warning", "music_broken", { value }));
            continue;
          }
          if (["note", "roll"].includes(part)) continue;
          const count = Math.round((sound.duration * bpm * 10) / beats / 60) / 10;
          const least = bars ?? BARS.find((most) => most <= count) ?? 1;
          if (STEADY.includes(part) && count < least) found.push(finding("warning", "music_short", { value, count, least }));
          else if (STEADY.includes(part) && count - least > 1) found.push(finding("hint", "music_bars", { value, count, least }));
          const beside = Math.round(sound.loud - LOUDNESS);
          if (beside > BESIDE) found.push(finding("hint", "music_loud", { value, count: beside }));
          else if (beside < -BESIDE) found.push(finding("hint", "music_quiet", { value, count: Math.min(99, -beside) }));
        }
      }
    }
    return found;
  },

  // Every page of the skin over a game, with long names and with names that are HTML. One that
  // fails says so itself.
  async pages(stage, { size }) {
    const found = [];
    const at = { name: "501", move: 4, full: SIZES[size].full };
    for (const page of pagesOf(stage)) {
      let room = await turned(stage, { ...at, names: "long", page });
      if (!room) continue;
      const where = { name: at.name, move: at.move, long: true, page };
      found.push(...look(stage, where, { size, contrast: size === "tv", room }));
      // Escape closes a page as well, and a touch screen has none. Of another button, nobody knows
      // from outside whether it closes the page. An introduction goes with the first dart.
      const { pages } = stage.cards[0]._look;
      const { closing, others } = pages.ways(pages.open);
      if (!closing.length && !pages.known[page].intro) {
        found.push(others.length ? finding("hint", "no_close", { value: page }) : finding("warning", "no_button", {}, { ...where, size }));
      }
      room = await turned(stage, { ...at, names: HOSTILE, page });
      stage.heard = stage.heard.filter(({ level }) => level === "error");
      if (room?.querySelector(`[${MARK}]`)) found.push(finding("error", "unsafe", {}, { name: at.name, move: at.move, page }));
    }
    return found;
  },

  // Names that are HTML. That they show as text is right here, so no hint about it counts.
  async names(stage) {
    for (const [name, move] of [["501", 4], ["cricket", 4], ["count-up-eight", 4], ["301-teams", 4]]) {
      await draw(stage, { name, move, names: HOSTILE, full: true });
      stage.heard = stage.heard.filter(({ level }) => level === "error");
      if (stage.scene()?.querySelector(`[${MARK}]`)) return [finding("error", "unsafe", {}, { name, move })];
    }
    return [];
  },

  // A game, an event and a status that no skin of today can know.
  async future(stage) {
    await draw(stage, { name: "501", move: 4, full: true });
    const skin = stage.registry.known.get(stage.view.skin);
    const drawer = stage.cards[0]._look;
    if (!stage.scene() || !skin?.parts) return [];
    const { state } = drawer.shown;
    const known = ["key", "name", "up", "won", "out", "score", "legs", "sets", "seat", "named", "bot", "avatar", "team"];
    const plain = (one) => Object.fromEntries(known.filter((key) => key in one).map((key) => [key, one[key]]));
    const players = state.game.players.map(plain);
    const sides = state.game.sides.map((side, place) => ({ ...plain(side), players: [players[place]] }));
    const { id, name, up, note, aim } = state.game;
    const event = { type: "a_new_event", id: 1, visit: 1, dart: null, player: players[0] };
    const next = {
      ...state,
      game: { id, name, kind: "a_new_game", mode: "a_new_mode", sides, players, up: up && players[0], note, aim, over: false },
      visit: { ...state.visit, events: [event] },
      board: { ...state.board, status: "a_new_status" },
    };
    try {
      const ui = drawer.helpers(skin);
      drawer.scene(skin, skin.parts.scenes.game, { state: next, told: [] }, ui, "future");
    } catch (error) {
      return [finding("error", "future", { value: String(error?.message ?? error) })];
    }
    return look(stage, {}, { size: "tv" }).filter(({ code }) => code === "broken");
  },

  // Every value that somebody can choose, and nonsense in its place.
  async settings(stage) {
    const [skin] = stage.skins();
    const found = [];
    for (const setting of skin?.settings ?? []) {
      const { id, type, min, max, values } = setting;
      const all = { select: () => values.map(({ value }) => value), switch: () => [true, false], number: () => [min, max] };
      for (const value of all[type]?.() ?? ["", "#00ff00"]) {
        await draw(stage, { name: "501", move: 4, full: true, settings: { [id]: value } });
        const wrong = look(stage, { name: "501", move: 4 }, { size: "tv" });
        found.push(...wrong.map((one) => ({ ...one, setting: `${id}: ${value}`, settings: { [id]: value } })));
      }
    }
    return found;
  },

  // Light and dark, and every language of the cards.
  async looks(stage) {
    const found = [];
    for (const language of ["de", "nl", "fr", "es"]) {
      for (const name of ["501", "killer", "around-the-clock"]) {
        const move = 5;
        await draw(stage, { name, move, language, dark: language === "de" || language === "fr", full: true });
        found.push(...look(stage, { name, move, language }, { size: "tv", contrast: true }));
      }
    }
    return found;
  },

  // Two scoreboards on a page, then a page where they are gone, and what the skin loaded.
  async leaving(stage) {
    await draw(stage, { name: "501", move: 4, full: true, second: { name: "cricket", move: 9 } });
    for (const page of pagesOf(stage)) {
      stage.cards[0]._look.pages.show(page);
      await soon(stage);
    }
    await soon(stage);
    await soon(stage);
    const { view } = stage;
    stage.show({ ...view, second: null, skin: "standard" });
    // A frame that was asked for before is no fault: only one that asks for the next goes on.
    for (let frames = 0; frames < 3; frames += 1) await soon(stage);
    const home = new URL(stage.window.document.baseURI).origin;
    const never = stage.blanks.list().map((tag) => finding("warning", "never_filled", { value: "undefined", tag }));
    const away = stage.window.performance.getEntriesByType("resource").filter(({ name }) => /^https?:/.test(name) && new URL(name).origin !== home);
    return [
      ...never,
      ...stage.leaks.left().map((what) => finding("warning", "left", { what })),
      ...[...new Set(away.map(({ name }) => name))].map((value) => finding("warning", "loaded", { value })),
    ];
  },
};

// The whole check, part by part, each with the size of the screen that it needs.
export function planOf(names) {
  return [
    { size: "tv", part: "files" },
    ...names.map((name) => ({ size: "tv", part: "game", name })),
    { size: "tv", part: "pictures" },
    { size: "tv", part: "music" },
    { size: "tv", part: "pages" },
    { size: "tv", part: "names" },
    { size: "tv", part: "future" },
    { size: "tv", part: "settings" },
    { size: "tv", part: "looks" },
    ...["tablet", "phone", "column"].flatMap((size) => [...names.map((name) => ({ size, part: "size", name })), { size, part: "pages" }]),
    { size: "tv", part: "leaving" },
  ];
}

// What the card says about `undefined` or `NaN` in the HTML of a scene. The first can be a field
// that only other games have, which nobody knows yet: see probe() of the stage.
export function emptyField(text) {
  const [, value, tag] = /^(undefined|NaN) was put into HTML, after: (.*)$/s.exec(text) ?? [];
  if (!value) return null;
  return value === "NaN" ? finding("warning", "no_number", { value, tag }) : { unsure: true };
}

// A note only tells what is good to know, and complains about nothing.
const LEVELS = ["error", "warning", "hint", "note"];

// The findings as somebody reads them: the worst first, and what shows in many places once,
// with the first place and the number of all.
export function summed(findings) {
  const kinds = new Map();
  for (const found of findings) {
    const { level, code, text, value, tag, file, line, side, name, page } = found;
    // One mistake in a line often fails in every game.
    const key = JSON.stringify([level, code, line ? text.replace(/^failed in \w+/, "") : text, value, tag, file, line, side, page]);
    const kind = kinds.get(key) ?? { ...found, times: 0, names: [] };
    kind.times += 1;
    if (name && !kind.names.includes(name)) kind.names.push(name);
    kinds.set(key, kind);
  }
  const seen = new Map();
  return [...kinds.values()]
    .sort((one, other) => LEVELS.indexOf(one.level) - LEVELS.indexOf(other.level))
    .filter(({ code, side }) => {
      if (!code || code === "internet") return true;
      const kind = `${code} ${side ?? ""}`;
      seen.set(kind, (seen.get(kind) ?? 0) + 1);
      return seen.get(kind) <= ENOUGH;
    });
}
