/*
 * 20, 5 and 1: whoever aims at the 20 knows the 26 as breakfast. It is served under a silver dome, and it is a 26, of
 * bacon and egg. The second time, the waiter knows what it will be. The third time, it is a buffet as long as the evening.
 */

import { HERO_HATS } from "./hero.js";
import { Sheet } from "./noises.js";
import { arms, at, BLUE, box, circle, dart, face, GOLD, INK, line, oval, path, PLAIN, RED, swing, text, times, WHITE } from "./parts.js";
import { drawing, layer, laid, safe } from "./scene-parts.js";
import { backdrop } from "./scene-ways.js";
import { says } from "./scene-words.js";

// The two digits as food: a way, and what lies on it, coat by coat: a color, how wide, and how it is cut.
const TWO = "M-28 -26C-30 -60 27 -62 27 -26C27 -2 -16 14 -28 44H30";
const SIX = "M17 -55C-12 -42 -28 -12 -28 15A28 28 0 1 0 28 15A28 28 0 0 0 -26 6";
const TAIL = "M21 -54C-10 -44 -29 -14 -28 12";
const cut = (dash, cap = "butt") => ` stroke-dasharray="${dash}" stroke-linecap="${cap}"`;
const coated = (way, coats) => coats.map(([color, wide, more = ""]) => `<path d="${way}" fill="none" stroke="${color}" stroke-width="${wide}"${more}/>`).join("");
const both = (two, six) => at(-38, -62, two) + at(37, -62, six);
const all = (coats) => both(coated(TWO, coats), coated(SIX, coats));
const BACON = [[INK, 37], ["#b8322f", 28], ["#f7c3ae", 18], ["#d04a42", 10], ["#f7c3ae", 3]];
const BANGER = [[INK, 30], ["#a94a34", 21], ["#e08a6c", 5]];
const FRIED = path("M-38 14C-42 -14 -16 -22 2 -18C28 -22 42 -2 37 20C38 44 14 52 -4 47C-28 50 -38 34 -38 14Z", WHITE, 'stroke-width="5"') + circle(0, 15, 16, GOLD, 'stroke-width="4"') + line("M-8 10Q-6 4 0 4", WHITE, 4);
const CROISSANT = [[INK, 40], ["#e5a549", 31], ["#b26c26", 31, cut("4 13")], ["#f8d596", 7]];
const BAGUETTE = [[INK, 32], ["#d68b38", 23], ["#f8dca6", 23, cut("5 13")]];
const ROLL = circle(0, 16, 33, "#e2a24c", 'stroke-width="5"') + line("M-19 10Q0 -4 19 10", "#a9662a", 5) + line("M-14 24h1M0 30h1M13 24h1M0 17h1", "#fff1cf", 5);
const PLATES = [
  () => both(coated(TWO, BACON), coated(TAIL, BANGER) + FRIED),
  () => both(coated(TWO, CROISSANT), coated(TAIL, BAGUETTE) + ROLL),
];
const BUFFET = [
  all([[INK, 38], ["#efb64c", 29], ["#b3712a", 29, cut("4 9")], ["#b3712a", 4]]),
  all([[INK, 38], ["#3f8f3c", 29], ["#9ad465", 21, cut("9 7")], [RED, 11, cut("0 27", "round")]]),
  all([[INK, 38], ["#a94a34", 29], ["#d9785a", 9], [INK, 29, cut("3 37")]]),
  all([[INK, 38], ["#d9974c", 29], ["#ff8fc0", 20], [WHITE, 5, cut("0 15", "round")], [BLUE, 5, cut("0 33", "round")]]),
];
// Whatever stands on something has its feet at 0, 0.
const FOOD = [-84, -132, 168, 134];
const plate = oval(0, 6, 140, 17, "#dfe6ef", 'stroke-width="5"') + oval(0, 2, 118, 10, WHITE, 'stroke-width="3"');
const dome =
  path("M-124 0C-124 -96 -66 -140 0 -140S124 -96 124 0Z", "#cfd8e6", 'stroke-width="6"') + path("M-100 -16C-98 -76 -62 -112 -26 -122C-56 -92 -72 -58 -74 -16Z", WHITE, `${PLAIN} opacity=".75"`) +
  path("M88 -12C88 -62 66 -96 44 -110C62 -80 66 -44 64 -12Z", "#a9b6ca", PLAIN) + circle(0, -150, 12, GOLD, 'stroke-width="5"') + box(-134, -9, 268, 15, 7, "#e8edf5", 'stroke-width="5"');

// What comes along with the second one.
const juice = path("M-20 -62H20L15 0H-15Z", "#e9f6ff") + path("M-18 -46H18L14.5 -4H-14.500Z", "#ff9b2f", PLAIN) + line("M4 -10L20 -84L32 -88", RED, 6) + circle(-20, -60, 11, "#ffb84a", 'stroke-width="3.5"') + at(0, -28, face({ size: 5, mouth: "smile" }));
const eggCup = path("M-17 -34C-17 -72 17 -72 17 -34Z", "#ffe9cf") + path("M-20 -36H20Q18 -12 5 -10V-4H14V1H-14V-4H-5V-10Q-18 -12 -20 -36Z", "#4f9be8") + at(0, -48, face({ size: 4.5, mouth: "oh" }));
const jam = box(-19, -38, 38, 38, 7, "#d4294f") + box(-21, -48, 42, 13, 3, WHITE) + line("M-13 -42H13", RED, 3) + box(-13, -27, 26, 17, 2, "#fff4dc", 'stroke-width="2.5"') + circle(0, -18, 5, RED, 'stroke-width="2"');

// A pile that nobody needs.
const PORTION = [0, 1, 2].map((index) => all([[INK, 34], [["#ff8fc0", "#efb64c", "#9ad465"][index], 25], [WHITE, 5, cut("0 15", "round")]]));
const portion = (what) => oval(0, -5, 52, 7, "#dfe6ef", 'stroke-width="3.5"') + at(0, -5, what, 0, 0.4);

// A room in the morning, over the table.
const kitchen = (long, edge) =>
  times(Math.ceil(long / 90), (index) => {
    const x = 12 + index * 90;
    const y = Math.max(3, edge - 52);
    return `<g stroke="#a86f3a" stroke-width="1">${box(x, y, 30, 26, 1.5, "#8fd5ff")}${circle(x + 22, y + 9, 4, "#ffe36e", PLAIN)}${path(`M${x + 0.5} ${y + 25.5}V${y + 20}Q${x + 9} ${y + 13} ${x + 17} ${y + 19}T${x + 29.5} ${y + 18}V${y + 25.5}Z`, "#86cc6a", PLAIN)}${line(`M${x + 15} ${y}V${y + 26}M${x} ${y + 13}H${x + 30}`, "#fff7e6", 1.3)}${path(`M${x - 3} ${y - 2}H${x + 33}V${y + 3}Q${x + 27} ${y + 7} ${x + 21} ${y + 3}T${x + 9} ${y + 3}T${x - 3} ${y + 3}Z`, RED)}</g>`;
  });

// The sign of the buffet, on its stick.
const notes = (lines, wide) =>
  layer(
    drawing(box(-8, 40, 16, 190, 3, "#a86f3a") + box(-150, -52, 300, 104, 10, WHITE, 'stroke-width="7"') + box(-138, -40, 276, 80, 5, "none", `stroke="${RED}" stroke-width="5"`) + lines.map((one, index) => text(one, 0, -6 + index * 37, Math.min(37, 470 / Math.max(...lines.map((words) => words.length))).toFixed(1), INK, 'text-anchor="middle"')).join(""), [-156, -58, 312, 290]),
    { width: wide, height: (wide * 290) / 312 }
  );

// Something on the table, or somebody behind it, with its feet at x, y.
const stands = (what, [left, top, wide, high], k, x, y, name = "") => layer(drawing(what, [left, top, wide, high]), { width: wide * k, height: high * k, name, more: laid(x + left * k, y + top * k) });

export const breakfast = {
  name: "breakfast",
  suits: (fact, { points }) => points === 26,
  words: {
    breakfast_1: ["Ordered: 180.|Delivered: 26.", "Bestellt: 180.|Geliefert: 26.", "Pedido: 180.|Servido: 26.", "Commandé : 180.|Servi : 26.", "Besteld: 180.|Geleverd: 26.", "Zamówiono 180.|Podano 26."],
    breakfast_2: ["The usual?", "Das Übliche?", "¿Lo de siempre?", "Comme d’habitude ?", "Zoals altijd?", "To co zwykle?"],
    breakfast_3: ["Only 26|per person, please.", "Bitte nur 26|pro Person.", "Solo 26|por persona.", "26 par personne,|pas plus.", "Maar 26|per persoon, graag.", "Tylko 26|na osobę!"],
  },
  ms: 5800,
  punch: 2300,
  noises: {
    rolls_in: () => new Sheet(0.6, 191).hiss(0, 0.5, (gone) => 2300 - 900 * gone, (gone) => 0.6 * (1 - gone), 3).tone(0.44, 0.12, 1900, 1850, 0.4).tone(0.52, 0.08, 2500, 2450, 0.25),
    serves: () => new Sheet(1.3, 193).tone(0, 1.2, 2093, 2090, 0.7, { fall: 2.2 }).tone(0, 0.8, 4186, 4180, 0.25, { fall: 3 }).tone(0.16, 1, 2093, 2090, 0.5, { fall: 2.2 }),
    dome_up: () => new Sheet(1, 197).tone(0, 0.9, 1240, 1300, 0.4, { fall: 1.5 }).tone(0, 0.7, 1870, 1950, 0.25, { fall: 2 }).hiss(0, 0.35, (gone) => 700 + 2400 * gone, (gone) => 0.7 * gone, 2),
    plops: () => new Sheet(0.3, 199).tone(0, 0.12, 160, 420, 0.8).tone(0.1, 0.1, 200, 90, 0.6),
    clinks: () => new Sheet(0.3, 211).tone(0, 0.2, 2300, 2280, 0.5, { fall: 2 }).cracks(0, 0.03, 3, 0.5),
    topples: () => new Sheet(1.6, 223).glass(0, 0.9, 60, 0.16, 1.5).cracks(0, 0.7, 40, 1).tone(0, 0.2, 180, 60, 0.7).tone(0.7, 0.6, 900, 1400, 0.12, { shape: (turn) => Math.sin(turn) * Math.sin(turn / 40) }),
  },
  css: `
    .breakfast .cloth { background: repeating-linear-gradient(90deg, #e5383b 0 calc(var(--u) * 4), #fff6ea 0 calc(var(--u) * 8)); border-top: calc(var(--u) * .5) solid #1d2433; }
    .breakfast .front { background: rgba(60,20,20,.16); }
    .breakfast .says, .breakfast .food, .breakfast .extra, .breakfast .portion, .breakfast .sign { opacity: 0; }
    .breakfast .says { transform-origin: 60% 100%; }
    .breakfast .food, .breakfast .pile, .breakfast .waiter { transform-origin: 50% 100%; }
  `,
  play(place, _fact, { t, round }) {
    const { height, upright, u } = place;
    // The food stands on `base`; behind it the table ends, and below it the cloth hangs down.
    const base = upright ? height * 0.67 : height - 20;
    const table = (long) => `<div class="part cloth" style="left:0;top:calc(var(--u) * ${base - 9});width:calc(var(--u) * ${long});height:calc(var(--u) * ${height - base + 10})"></div><div class="part front" style="left:0;top:calc(var(--u) * ${base + 12});width:calc(var(--u) * ${long});height:calc(var(--u) * ${height - base})"></div>`;
    const wall = (long) => `<div class="part" style="left:0;top:0;width:calc(var(--u) * ${long});height:calc(var(--u) * ${height});background:linear-gradient(#fff3d3, #ffd998)">${backdrop({ width: long, height }, kitchen(long, base - 9))}</div>`;
    const setting = { base, table, wall, lines: t(`scene_breakfast_${round}`).split("|").map(safe), up: (much) => `translateY(${-much * u}px)`, aside: (much) => `translateX(${much * u}px)` };
    return round > 2 ? this.feeds(place, setting) : this.serves(place, setting, round);
  },

  serves({ stage, width, upright, u, hero, find, later, move, sound }, { base, table, wall, lines, up, aside }, round) {
    const again = round > 1;
    const x = upright ? 37 : 44;
    const [waits, wide] = upright ? [86, 60] : [width - 27, 56];
    const steam = [-44, 0, 44].map((left, index) => at(left, -4, swing(line("M-5 0Q-13 -12 -5 -22T-5 -44", WHITE, 7), { y: -12, o: 0.2, takes: 0.9, after: index * 0.2 }))).join("");
    const extras = again ? [[juice, [-34, -92, 70, 96], x - (upright ? 26 : 33)], [eggCup, [-24, -66, 48, 70], x + 25], [jam, [-24, -52, 48, 56], x + 41]] : [];
    const waiter = hero("#3a86ff", { hat: HERO_HATS.chef, mouth: "smile", arms: arms([-30, -56], [22, -24]) });
    stage.innerHTML =
      `<div class="full fades">${wall(width)}</div>` + stands(waiter, [-46, -104, 92, 108], 0.3, waits, base - 3, "waiter") + `<div class="full fades">${table(width)}</div>` +
      `<div class="part served" style="${laid(x, base)}">${stands(plate, [-146, -16, 292, 42], 0.25, 0, 0)}${stands(steam, [-60, -52, 120, 56], 0.3, 0, -43, "extra steam")}${stands(PLATES[round - 1](), FOOD, 0.34, 0, 1, "food")}${stands(dome, [-138, -166, 276, 174], 0.25, 0, 0, "dome")}</div>` +
      extras.map(([what, view, left], index) => stands(what, view, 0.32, left, base + 10 + (index % 2), `extra e${index}`)).join("") +
      `<div class="part" style="${laid(width - wide - 1, base - (upright ? 42 : 34) - (wide * 144) / 300)}">${says(lines, wide, 44)}</div>`;
    move(find(".served"), [{ transform: aside(-x - 45) }, { transform: `${aside(5)} rotate(3deg)`, offset: 0.7, easing: "ease-in-out" }, { transform: `${aside(-1)} rotate(-1.5deg)`, offset: 0.87 }, { transform: "none" }], { duration: 620, delay: 200, easing: "cubic-bezier(.2,.7,.5,1)" });
    move(find(".waiter"), [{ transform: up(-42) }, { transform: up(4), offset: 0.6 }, { transform: up(-1), offset: 0.85 }, { transform: "none" }], { duration: 380, delay: 700, easing: "ease-out" });
    // Something under there wants to come out.
    move(find(".dome"), [{ transform: "none" }, { transform: `${up(1.6)} rotate(2deg)`, offset: 0.15 }, { transform: "none", offset: 0.3 }, { transform: "none", offset: 0.62 }, { transform: `${up(2)} rotate(-3deg)`, offset: 0.75 }, { transform: "none", offset: 0.88 }, { transform: "none" }], { duration: 900, delay: 1250 });
    const opens = (after) => {
      move(find(".says"), [{ opacity: 0, transform: "scale(.2)" }, { opacity: 1, transform: "scale(1.12)", offset: 0.6 }, { opacity: 1, transform: "none" }], { duration: 260, delay: after });
      later(after, () => sound("plops", 0.8));
    };
    if (again) opens(1150);
    later(200, () => sound("rolls_in", 0.8));
    later(1080, () => sound("serves", 0.7));
    return () => {
      move(find(".dome"), [{ transform: "none" }, { transform: `${up(3)} rotate(-4deg)`, offset: 0.25 }, { transform: `translate(${20 * u}px, ${-(base + 25) * u}px) rotate(38deg)` }], { duration: 420, easing: "ease-in" });
      move(find(".food"), [{ opacity: 1, transform: "scale(1.1, .3)" }, { opacity: 1, transform: "scale(.9, 1.16)", offset: 0.45 }, { opacity: 1, transform: "scale(1.05, .93)", offset: 0.7 }, { opacity: 1, transform: "none" }], { duration: 460, delay: 150 });
      move(find(".steam"), [{ opacity: 0 }, { opacity: 1 }], { duration: 300, delay: 450 });
      extras.forEach((_, index) => {
        const from = index ? width - x : -x - 10;
        move(find(`.e${index}`), [{ opacity: 1, transform: aside(from) }, { opacity: 1, transform: `${aside(from < 0 ? 3 : -3)} rotate(${from < 0 ? 9 : -9}deg)`, offset: 0.7 }, { opacity: 1, transform: "none" }], { duration: 420, delay: 550 + index * 190, easing: "ease-out" });
        later(850 + index * 190, () => sound("clinks", 0.6));
      });
      later(0, () => sound("dome_up", 0.8));
      if (!again) opens(1000);
      // It is proud of it, too.
      move(find(".waiter"), [{ transform: "none" }, { transform: "rotate(-16deg)", offset: 0.35 }, { transform: "rotate(-16deg)", offset: 0.6 }, { transform: "none" }], { duration: 700, delay: 1500 });
      later(again ? 1100 : 1350, () => sound("crowd-laugh.mp3", 0.8));
    };
  },

  // Along the buffet, to somebody who takes too much.
  feeds({ stage, width, height, upright, u, still, hero, find, later, move, sound }, { base, table, wall, lines, up, aside }) {
    const [apart, first, k, wide] = upright ? [52, 23, 0.26, 62] : [58, 30, 0.29, 57];
    const goes = apart * 3;
    const long = goes + width + 6;
    const taker = goes + (upright ? 70 : 88);
    const queue = [first + apart * 0.5, first + apart * 1.5, taker + 19, taker + 36].map((x, index) => stands(dart(["#9b5de5", "#2a9d5b", "#ffc21a", "#3a86ff"][index], { eyes: ["happy", "open", "open", "open"][index], look: [-1, 0], mouth: ["grin", "smile", "oh", "flat"][index], arms: arms([-24, -26], [24, -26]) }), [-46, -112, 92, 116], 0.27, x, base - 3, "eats")).join("");
    const pile = [0, 1, 2].map((index) => stands(portion(PORTION[index]), [-56, -64, 112, 68], 0.23, 0, -index * 12.5, `portion p${index}`)).join("");
    stage.innerHTML =
      `<div class="part world">${wall(long)}<div class="part sign" style="${laid(goes + first - wide / 2 + (upright ? 10 : 0), base - 134 * k - (wide * 104) / 312 - 2)}">${notes(lines, wide)}</div>` +
      queue + stands(hero("#e5383b", { mouth: "grin", look: [-1, 0], arms: arms([-30, -40], [22, -30]) }), [-46, -124, 92, 128], 0.29, taker, base - 3, "taker") + table(long) +
      BUFFET.map((what, index) => stands(plate, [-146, -16, 292, 42], k * 0.62, first + index * apart, base) + stands(what, FOOD, k, first + index * apart, base + 1)).join("") +
      `<div class="part pile" style="${laid(taker - (upright ? 13 : 19), base + 6)}">${pile}</div></div>`;
    move(find(".world"), [{ transform: "none" }, { transform: aside(-goes) }], { duration: 1650, delay: 250, easing: "cubic-bezier(.45,0,.3,1)" });
    const takes = (index, after) => {
      move(find(`.p${index}`), [{ opacity: 0, transform: `translate(${-26 * u}px, ${(-14 - index * 6) * u}px) rotate(-24deg)` }, { opacity: 1, offset: 0.1 }, { opacity: 1, transform: up(-1), offset: 0.8 }, { opacity: 1, transform: "none" }], { duration: 260, delay: after, easing: "ease-in" });
      later(after + 210, () => sound("clinks", 0.7));
    };
    takes(0, 1950);
    takes(1, 2250);
    later(300, () => sound("rolls_in", 0.5));
    return () => {
      takes(2, 280);
      const rises = 1050;
      move(find(".sign"), [{ opacity: 1, transform: up(-70) }, { opacity: 1, transform: `${up(4)} rotate(3deg)`, offset: 0.55 }, { opacity: 1, transform: `${up(-1)} rotate(-2deg)`, offset: 0.8 }, { opacity: 1, transform: "none" }], { duration: 480, delay: rises, easing: "ease-out" });
      later(rises, () => sound("serves"));
      if (still) return;
      // It looks at the sign, and at what it has, and nobody has moved.
      move(find(".pile"), [{ transform: "none" }, { transform: "rotate(-5deg)", offset: 0.2 }, { transform: "rotate(7deg)", offset: 0.42 }, { transform: "rotate(-3deg)", offset: 0.55 }, { transform: `translate(${6 * u}px, 0) rotate(38deg)`, offset: 0.78 }, { transform: `translate(${20 * u}px, ${(height + 20) * u}px) rotate(130deg)` }], { duration: 1100, delay: rises + 480, easing: "ease-in" });
      later(rises + 1400, () => sound("topples"));
      for (const part of stage.querySelectorAll(".eats, .taker")) move(part, [{ transform: "none" }, { transform: up(6), offset: 0.4 }, { transform: "none", offset: 0.8 }, { transform: up(1), offset: 0.9 }, { transform: "none" }], { duration: 420, delay: rises + 1450 });
      later(rises + 1750, () => sound("crowd-laugh.mp3", 0.8));
    };
  },
};
