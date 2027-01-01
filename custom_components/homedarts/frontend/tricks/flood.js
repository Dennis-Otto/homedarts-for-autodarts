/*
 * Busted twice in a row: too much is too much, and the water rises over the scoreboard. A fish with glasses has a look at
 * the score, and finds it too deep there. The second time a duck comes up, which is larger than expected. The third time
 * everything is on the ground of the sea, and a submarine looks for the points.
 */

import { dies, Sheet } from "./noises.js";
import { at, box, CHEERING, circle, GOLD, GREY, INK, line, ORANGE, oval, path, PLAIN, RED, SHRUG, SKY, swing, text, times, WHITE } from "./parts.js";
import { chanceOf, drawing, layer, laid } from "./scene-parts.js";
import { drawnTable } from "./table.js";

// When the water has its height, and when the fish pulls the plug after what it says, in milliseconds.
const [HIGH, PLUG] = [1500, 1900];

// The swim ring round the dart, which floats at 0, -26.
const RING_VIEW = [-46, -122, 92, 130];
const RING_BACK = oval(0, -26, 38, 13, WHITE) + oval(0, -28, 19, 5, "#b9c6d8");
const RING_FRONT = path("M-38 -26A38 13 0 0 0 38 -26L19 -28A19 5 0 0 1 -19 -28Z", WHITE) + path("M-38 -26A38 13 0 0 0 -25 -16L-13 -24A19 5 0 0 1 -19 -28ZM38 -26A38 13 0 0 1 25 -16L13 -24A19 5 0 0 0 19 -28ZM-9 -13.4A38 13 0 0 0 9 -13.4L5 -23.2A19 5 0 0 1 -5 -23.2Z", RED, 'stroke-width="3"');
const floating = (dart) => RING_BACK + dart + RING_FRONT;

// A fish with glasses, which looks to the right, or at whoever sits in front of the screen.
const FISH_VIEW = [-74, -46, 128, 88];
const fish = ([x, y], bored) =>
  swing(path("M-34 0L-70 -26Q-60 0 -70 26Z", ORANGE), { r: 9, takes: 0.5 }) + path("M-6 -28Q6 -46 22 -26ZM-4 28Q4 42 16 26Z", "#e4572e") + path("M48 2C36 -30 -8 -38 -42 0C-8 38 36 34 48 2Z", ORANGE) + path("M-14 -25Q-4 0 -14 25Q-24 20 -29 13Q-22 0 -29 -13Q-24 -20 -14 -25Z", WHITE, 'stroke-width="3"') +
  swing(path("M-4 8Q-18 10 -20 22Q-6 24 4 14Z", "#e4572e", 'stroke-width="3"'), { r: 14, takes: 0.45 }) +
  [10, 33].map((middle) => circle(middle, -7, 10.5, WHITE, 'stroke-width="3.5"') + circle(middle + x * 5, -7 + y * 5, 4.4, INK, PLAIN)).join("") + (bored ? line("M0 -12H20M23 -12H43", INK, 4) : "") + line("M20.5 -8H22.5M0 -8L-12 -12", INK, 3.5) + line(bored ? "M20 17H36" : "M22 18Q30 12 37 17", INK, 4);

const GIANT_VIEW = [-126, -112, 252, 450];
const GIANT = path("M-114 334C-134 60 -104 -6 -52 -6C-84 -44 -62 -104 2 -104C66 -104 86 -44 54 -6C106 -6 136 60 116 334Z", GOLD) + path("M-104 34Q-84 20 -76 48T-46 64M104 34Q84 20 76 48T46 64", "none", 'stroke-width="5"');
const LIDS = path("M-47 -56A19 19 0 0 1 -9 -56ZM13 -56A19 19 0 0 1 51 -56Z", "#e8a90c");
const BEAK = (open) => (open ? path("M-34 -26Q0 10 38 -26Q26 12 2 12T-34 -26Z", "#8c1f33") : "") + path("M-38 -28Q0 -50 42 -28Q24 -14 2 -14T-38 -28Z", ORANGE) + line("M-6 -34H-4M10 -34H12", INK, 4);
const giant = (open) => GIANT + [-28, 32].map((x) => circle(x, -56, 17, WHITE) + circle(x + (x < 0 ? 5 : -5), -54, 7, INK, PLAIN) + circle(x + (x < 0 ? 7 : -3), -57, 2.4, WHITE, PLAIN)).join("") + BEAK(open);

// What somebody says; the tip of it is at 0, 0, and the rest above it.
const saying = (words, wide, tip, under) => {
  const lines = words.split("|");
  const size = Math.min(34, (wide * 1.6) / Math.max(...lines.map((one) => one.length)));
  const high = lines.length * size * 1.2 + 24;
  const left = tip * wide - wide / 2;
  const top = under ? 26 : -high - 26;
  const points = at(0, 0, path("M-8 -30L0 0L20 -30Z", WHITE), 0, under ? "1 -1" : 1);
  const joins = at(0, 0, path("M-5.5 -31L16.5 -31L10 -20L-3 -22Z", WHITE, PLAIN), 0, under ? "1 -1" : 1);
  return [
    [left - 4, Math.min(0, top) - 4, wide + 8, high + 34],
    points + box(left, top, wide, high, 22, WHITE) + joins + lines.map((one, index) => text(one, left + wide / 2, top + 12 + size * (0.88 + index * 1.2), size.toFixed(1), INK, 'text-anchor="middle"')).join(""),
  ];
};
const WEED = (x, long, after) => at(x, 0, swing(line(`M0 0q-5 ${long / 4} 0 ${long / 2}t0 ${long / 2}M-2 ${long * 0.2}l-5 4M-2 ${long * 0.36}l6 4M1 ${long * 0.6}l-5 4M2 ${long * 0.74}l5 4M1 ${long * 0.9}l-4 3`, "#15603a", 2.8) + line(`M0 0q-5 ${long / 4} 0 ${long / 2}t0 ${long / 2}M-2 ${long * 0.2}l-5 4M-2 ${long * 0.36}l6 4M1 ${long * 0.6}l-5 4M2 ${long * 0.74}l5 4M1 ${long * 0.9}l-4 3`, "#35b56d", 1.7), { r: 7, takes: 1.6, after }));
const weeds = (seed) => {
  const chance = chanceOf(seed);
  return times(6, (index) => WEED(8 + index * 17 + chance(-3, 3), chance(20, 46), -index * 0.3));
};
const STOPPER = line("M0 -60V-12", GREY, 4) + times(4, (index) => circle(0, -56 + index * 11, 4, "none", 'stroke-width="3"')) + path("M-22 -12H22L16 8H-16Z", "#3b4354");

const SUB_VIEW = [-112, -84, 224, 136];
const HULL = path("M-94 -10L-110 -24V26L-94 12Z", "#c9402a") + box(-22, -62, 56, 34, 8, "#e4572e") + line("M20 -62V-78H38", INK, 11) + line("M20 -62V-78H38", GREY, 5) + path("M-98 2C-98 -44 60 -48 96 -22Q110 2 96 24C60 50 -98 46 -98 2Z", "#ff8a3d") + path("M-96 14C-80 44 60 48 98 20Q88 28 60 26H-50Q-80 26 -96 14Z", "#c9402a", PLAIN) + circle(-52, 0, 14, SKY) + line("M-58 -4L-50 -8", WHITE, 4) + circle(54, 0, 14, SKY) + line("M48 -4L56 -8", WHITE, 4) + path("M94 -14L110 -22V22L94 14Z", GOLD) + circle(0, 0, 32, "#8b93a1");
const RIM = circle(0, 0, 28, "none", 'stroke-width="6"') + times(8, (index) => circle((32 * Math.cos((index * Math.PI) / 4)).toFixed(1), (32 * Math.sin((index * Math.PI) / 4)).toFixed(1), 1.8, INK, PLAIN)) + line("M-16 -14Q-10 -22 0 -22", WHITE, 4);

export const flood = {
  name: "flood",
  suits: () => true,
  words: {
    flood_1: ["Too deep|for me.", "Mir ist das|zu tief.", "Esto me|cubre.", "Trop profond|pour moi.", "Te diep|voor mij.", "Za głęboko|jak dla mnie."],
    flood_2: ["Quack.", "Quak.", "Cuac.", "Coin.", "Kwak.", "Kwa."],
    flood_2_too: ["That means:|too much|again.", "Das heißt:|schon wieder|zu viel.", "Traducción:|otra vez|de más.", "Traduction\u00a0:|encore|trop.", "Vertaling:|alweer|te veel.", "Czyli|znów|za dużo."],
    flood_3: ["Looking for points …", "Suche Punkte …", "Buscando puntos …", "Cherche points …", "Zoekt punten …", "Szukam punktów…"],
    flood_3_none: ["None found.", "Keine gefunden.", "Ninguno.", "Aucun.", "Niets gevonden.", "Brak wyników."],
  },
  ms: 6600,
  punch: 3150,
  noises: {
    rises: () => {
      const sheet = new Sheet(1.7, 3).hiss(0, 1.6, (gone) => 300 + 900 * gone, (gone) => 0.6 * Math.min(1, 6 * gone) * (1 - gone) ** 0.4, 1.4);
      for (let index = 0; index < 9; index += 1) {
        const pitch = 220 + 45 * index + sheet.chance(-20, 20);
        sheet.tone(0.1 + index * 0.16, 0.09, pitch, pitch * 1.7, 0.35);
      }
      return sheet;
    },
    blubs: () => new Sheet(0.6, 7).tone(0, 0.09, 260, 480, 0.6).tone(0.16, 0.08, 320, 590, 0.5).tone(0.29, 0.07, 400, 720, 0.4),
    unplugs: () => new Sheet(0.3, 11).tone(0, 0.06, 190, 760, 1).hiss(0.02, 0.08, () => 1300, dies(0.8)),
    gurgle: () => {
      const sheet = new Sheet(1.2, 13).hiss(0, 1.1, (gone) => 900 - 500 * gone, (gone) => 0.5 * (1 - gone), 2);
      for (let start = 0; start < 1.05; start += sheet.chance(0.05, 0.1)) sheet.tone(start, 0.07, 420 - 230 * start, 620 - 300 * start, 0.6);
      return sheet.tone(1, 0.16, 140, 420, 0.8);
    },
    squeaks: () => new Sheet(0.4, 17).tone(0, 0.12, 900, 1350, 0.6, { fall: 1 }).tone(0.17, 0.14, 1250, 820, 0.45, { fall: 1 }),
    quack: () => new Sheet(0.35, 19).tone(0, 0.24, 360, 270, 0.7, { fall: 0.8, shape: (turn) => Math.sin(turn) + 0.8 * Math.sin(2 * turn) + 0.7 * Math.sin(3 * turn) + 0.5 * Math.sin(5 * turn) + 0.3 * Math.sin(7 * turn) }).hiss(0, 0.2, () => 1500, dies(0.35), 5),
    swells: () => new Sheet(1.2, 23).tone(0, 1.1, 48, 120, 0.9, { fall: -0.3, shape: (turn) => Math.sin(turn) + 0.4 * Math.sin(2 * turn) }).hiss(0, 1.1, (gone) => 200 + 700 * gone, (gone) => 0.7 * gone * (1.05 - gone) * 3, 1.5),
    sonar: () => new Sheet(1.1, 27).tone(0, 1, 1180, 1174, 0.7, { fall: 3.4 }).tone(0.34, 0.7, 1180, 1174, 0.2, { fall: 3.4 }),
    motor: () => {
      const sheet = new Sheet(1.9, 31);
      for (let beat = 0; beat < 1.8; beat += 0.11) sheet.tone(beat, 0.09, 88, 66, 0.7 * Math.min(1, beat * 3 + 0.3) * Math.min(1, 2.1 - beat));
      return sheet;
    },
    nope: () => new Sheet(0.75, 37).tone(0, 0.2, 196, 190, 0.7, { fall: 0.6, shape: (turn) => Math.sin(turn) + 0.5 * Math.sin(3 * turn) }).tone(0.27, 0.42, 147, 138, 0.7, { fall: 0.8, shape: (turn) => Math.sin(turn) + 0.5 * Math.sin(3 * turn) }),
  },
  css: `
    .flood .front { animation: waves-on 1.9s ease-in-out infinite alternate; }
    .flood .behind { animation: waves-on 2.3s ease-in-out infinite alternate-reverse; }
    @keyframes waves-on { from { transform: translateX(-7%); } to { transform: translateX(0); } }
    .flood .bobs { animation: bobs 1.3s ease-in-out infinite alternate; transform-origin: 50% 90%; }
    @keyframes bobs { from { transform: translateY(-3%) rotate(-5deg); } to { transform: translateY(3%) rotate(5deg); } }
    .flood .deepest { background: linear-gradient(#1a7aac, #08305f 60%, #061f45); }
    .flood .hovers { animation: hovers 1.6s ease-in-out infinite alternate; }
    @keyframes hovers { from { transform: translateY(calc(var(--u) * -1.2)) rotate(-2deg); } to { transform: translateY(calc(var(--u) * 1.2)) rotate(2deg); } }
    .flood .grows { transform-origin: 0 0; transform: translateY(100%) scaleY(-.38); }
    .flood .none { color: #ffd166; }
    .flood .beam { background: linear-gradient(90deg, rgba(255, 236, 150, .75), rgba(255, 236, 150, .12)); clip-path: polygon(0 46%, 100% 0, 100% 100%, 0 54%); transform-origin: 0 50%; }
    .flood .glass { overflow: hidden; border-radius: 50%; background: #bfeaff; }
    .flood .screw { transform-origin: 50% 50%; animation: screw .22s linear infinite; }
    @keyframes screw { 50% { transform: scaleY(.15); } }
    .flood .screen { border-radius: calc(var(--u) * 2.4); background: #0c2b22; border: calc(var(--u) * 1) solid #8b93a1; box-shadow: 0 0 0 calc(var(--u) * .5) ${INK}; color: #7dffb0; display: flex; flex-direction: column; align-items: center; justify-content: center; line-height: 1.35; text-align: center; white-space: nowrap; box-sizing: border-box; }
  `,
  play(place, { visit, seat }, { t, round, table }) {
    const { width, height, u, find, move } = place;
    // A drawing with its 0, 0 at this place, about which it turns.
    const put = (what, view, x, y, scale, name = "", more = "") =>
      layer(drawing(what, view), { width: view[2] * scale, height: view[3] * scale, name, more: `${laid(x + view[0] * scale, y + view[1] * scale)}transform-origin:${((-view[0] / view[2]) * 100).toFixed(1)}% ${((-view[1] / view[3]) * 100).toFixed(1)}%;${more}` });
    const board = `<svg viewBox="0 0 ${width.toFixed(1)} ${height.toFixed(1)}">${drawnTable(place, table())}</svg>`;
    // The water, with its surface at 0 of its own.
    const wave = (name, color, crest) => {
      const [wide, deep] = [width * 1.12, height * 1.25];
      const surface = `M-4 3${times(Math.ceil(wide / 16) + 1, () => "q4 -5 8 0t8 0")}`;
      return layer(drawing(path(`${surface}V${deep}H-4Z`, color, PLAIN) + line(surface, crest, 1.2), [0, 0, wide, deep]), { width: wide, height: deep, name, more: laid(0, -2) });
    };
    const rises = (level, inside) => `<div class="part water" style="width:100%;height:100%;${laid(0, level)}">${wave("behind", "rgba(20, 95, 143, .62)", "#9fdcf7")}${inside}${wave("front", "rgba(47, 159, 214, .3)", "#e3f7ff")}</div>`;
    const comes = (level, further = [{ transform: "none" }]) => move(find(".water"), [{ transform: `translateY(${(height - level + 6) * u}px)`, easing: "cubic-bezier(.3,.1,.5,1)" }, ...further], { duration: further.length > 1 ? 2350 : HIGH, delay: 0 });
    const seaweed = `<div class="full"><svg viewBox="0 0 110 ${((110 * height) / width).toFixed(1)}" preserveAspectRatio="xMidYMin slice" stroke-linecap="round">${at(0, 6, weeds(visit * 31 + seat))}</svg></div>`;
    return [this.dives, this.quacks, this.seeks][round - 1](place, { put, board, rises, comes, seaweed }, t, drawnTable({ width: 100, height: 61, upright: false }, table()));
  },

  // The fish looks at the score, says what it thinks, and pulls the plug.
  dives({ stage, width, height, upright, u, still, hero, find, later, move, sound }, { put, board, rises, comes, seaweed }, t) {
    const level = height * (upright ? 0.34 : 0.42);
    const size = upright ? Math.min(0.5, height * 0.003) : height * 0.0046;
    const [x, y] = upright ? [40, height * 0.35] : [32, height * 0.31];
    const [view, says] = saying(t("scene_flood_1"), 200, upright ? -0.14 : 0.3, false);
    const drawn = floating(hero(RED, { mouth: "oh", arms: SHRUG }));
    stage.innerHTML =
      `<div class="full">${board}</div><div class="full weed" style="opacity:0">${seaweed}</div>` +
      rises(level, `<div class="part swims" style="width:100%;height:100%">${put(fish([0.8, -0.7]), FISH_VIEW, x, y, size, "looks")}${put(fish([0, 0.4], true), FISH_VIEW, x, y, size, "bored", "opacity:0;")}</div><div class="part raft" style="width:100%;height:100%">${put(drawn, RING_VIEW, width * (upright ? 0.7 : 0.88), 26 * size, size, "bobs")}</div>`) +
      put(says, view, x + 40 * size, level + y - 30 * size, upright ? Math.min(0.42, height * 0.0024) : 0.34, "says", "opacity:0;") + put(STOPPER, [-26, -64, 52, 76], width * (upright ? 0.8 : 0.56), height * 0.78, upright ? 0.36 : 0.3, "plug", "opacity:0;");
    comes(level);
    sound("rises", 0.7);
    // It swims in, to the front of the score, and has a close look.
    move(find(".swims"), [{ transform: `translateX(${-(x + 40) * u}px)` }, { transform: `translate(${-14 * u}px, ${-3 * u}px)`, offset: 0.55 }, { transform: `translate(${2 * u}px, ${u}px)`, offset: 0.85 }, { transform: "none" }], { duration: 1250, delay: 950, easing: "ease-out" });
    move(find(".raft"), [{ transform: `translateX(${-9 * u}px)` }, { transform: `translateX(${3 * u}px)` }, { transform: "none" }], { duration: 2600, delay: 200, easing: "ease-in-out" });
    move(find(".weed"), [{ opacity: 0 }, { opacity: 1 }], { duration: 300, delay: 1900 });
    later(2100, () => sound("blubs", 0.5));
    const turns = { duration: 60, delay: still ? 0 : 2750 };
    move(find(".looks"), [{ opacity: 1 }, { opacity: 0 }], turns);
    move(find(".bored"), [{ opacity: 0 }, { opacity: 1 }], turns);
    return () => {
      sound("blubs", 0.9);
      move(find(".says"), [{ opacity: 0, transform: "scale(.2)" }, { opacity: 1, transform: "scale(1.1)", offset: 0.6 }, { opacity: 1, transform: "none" }], { duration: 300, easing: "ease-out" });
      if (still) return;
      later(PLUG - 250, () => {
        sound("unplugs", 0.9);
        move(find(".plug"), [{ opacity: 1, transform: `translateY(${height * 0.3 * u}px)` }, { opacity: 1, transform: `translateY(${-height * 0.12 * u}px) rotate(14deg)`, offset: 0.5 }, { opacity: 0, transform: `translateY(${height * 0.3 * u}px) rotate(60deg)` }], { duration: 750 });
      });
      later(PLUG, () => {
        sound("gurgle", 0.9);
        move(find(".says"), [{ opacity: 1, transform: "none" }, { opacity: 0, transform: "scale(.6)" }], { duration: 160 });
        move(find(".water"), [{ transform: "none" }, { transform: `translateY(${(height - level - (upright ? 14 : 7)) * u}px)` }], { duration: 950, easing: "ease-in" });
        move(find(".swims"), [{ transform: "none" }, { transform: `translate(${width * 0.2 * u}px, ${4 * u}px) rotate(200deg)` }, { transform: `translate(${width * 0.32 * u}px, ${24 * u}px) rotate(560deg) scale(.3)` }], { duration: 950, easing: "ease-in" });
        move(find(".raft"), [{ transform: "none" }, { transform: `translate(${-8 * u}px, 0) rotate(-6deg)`, offset: 0.6 }, { transform: `translate(${-4 * u}px, 0) rotate(0deg)`, offset: 0.86 }, { transform: `translate(${-4 * u}px, ${-3 * u}px)`, offset: 0.93 }, { transform: `translate(${-4 * u}px, 0)` }], { duration: 1200 });
      });
      later(PLUG + 1080, () => sound("squeaks", 0.7));
    };
  },

  // What comes up below the dart is a duck, and it is larger than expected.
  quacks({ stage, width, height, upright, u, hero, find, later, move, sound }, { put, board, rises, comes, seaweed }, t) {
    const [level, falls, deep] = upright ? [0.46, 0.28, 60] : [0.46, 0.44, 8];
    const giants = height * (upright ? 0.0024 : 0.0062);
    const [x, y] = [width * (upright ? 0.5 : 0.3), -deep * giants];
    const small = upright ? 0.3 : 0.17;
    const head = y - 98 * giants;
    const [beak, says] = [upright ? [x, height * (level + falls) + y + 6 * giants] : [x + 48 * giants, height * (level + falls) + y - 34 * giants], upright ? [0.1, 0, true] : [0.42, 0.44, false]];
    const [short, quack] = saying(t("scene_flood_2"), 130, says[0], says[2]);
    const [long, means] = saying(t("scene_flood_2_too"), 200, says[1], says[2]);
    stage.innerHTML =
      `<div class="full">${board}</div><div class="full weed" style="opacity:0">${seaweed}</div>` +
      rises(height * level, `<div class="part giant" style="width:100%;height:100%">${put(giant(false), GIANT_VIEW, x, y, giants, "shuts")}${put(giant(true), GIANT_VIEW, x, y, giants, "opens", "opacity:0;")}${put(LIDS, GIANT_VIEW, x, y, giants, "lids", "opacity:0;")}</div><div class="part rides" style="width:100%;height:100%">${put(floating(hero(RED, { mouth: "oh", arms: CHEERING })), RING_VIEW, x, head + 14 * small, small, "bobs")}</div>`) +
      put(quack, short, beak[0], beak[1], upright ? 0.44 : 0.4, "quack", "opacity:0;") + put(means, long, beak[0], beak[1], upright ? Math.min(0.36, height * 0.0023) : Math.min(height * 0.0036, (width - beak[0] - 2) / 192), "means", "opacity:0;");
    // The dart floats on the water, until the head of the duck takes it along.
    const [below, floats] = [Math.max(150 * giants, height * 0.62), -head + 8 * small];
    const lift = { duration: 850, delay: 1500 };
    comes(height * level, [{ transform: "none", offset: 0.6 }, { transform: `translateY(${height * falls * u}px)` }]);
    move(find(".giant"), [{ transform: `translateY(${below * u}px)` }, { transform: "none" }], lift);
    move(find(".rides"), [{ transform: `translateY(${floats * u}px)` }, { transform: `translateY(${floats * u}px)`, offset: Math.max(0.05, 1 - floats / below) }, { transform: "none" }], lift);
    move(find(".weed"), [{ opacity: 0 }, { opacity: 1 }], { duration: 300, delay: 1300 });
    sound("rises", 0.7);
    later(1350, () => sound("swells", 1));
    // It looks out, and says nothing. Nothing at all.
    move(find(".lids"), [{ opacity: 0 }, { opacity: 1 }], { duration: 40, delay: 2760 });
    const talks = (name, after, long) => {
      later(after, () => sound("quack", 0.9));
      move(find(name), [{ opacity: 0, transform: "scale(.2)" }, { opacity: 1, transform: "scale(1.1)", offset: 0.6 }, { opacity: 1, transform: "none" }], { duration: 300, delay: after, easing: "ease-out" });
      return [{ opacity: 0, offset: after / long }, { opacity: 1, offset: (after + 10) / long }, { opacity: 1, offset: (after + 260) / long }, { opacity: 0, offset: (after + 270) / long }];
    };
    return () => {
      const opens = [...talks(".quack", 0, 2000), ...talks(".means", 1100, 2000)];
      move(find(".opens"), [...opens, { opacity: 0 }], { duration: 2000 });
      move(find(".quack"), [{ opacity: 0, transform: "scale(.2)" }, { opacity: 1, transform: "none", offset: 0.12 }, { opacity: 1, transform: "none", offset: 0.95 }, { opacity: 0, transform: "scale(.7)" }], { duration: 1150 });
      later(1950, () => sound("squeaks", 0.5));
    };
  },

  // The scoreboard is on the ground of the sea, and a light goes over it.
  seeks({ stage, width, height, upright, u, hero, find, later, move, sound }, { put, seaweed }, t, wreck) {
    const size = upright ? Math.min(0.38, height * 0.0024) : 0.33;
    const [x, y] = upright ? [50, Math.max(height * 0.38, height * 0.05 + 26 + 84 * size)] : [38, 28];
    const [wide, high] = upright ? [80, 48] : [62, 38];
    const [left, top] = upright ? [10, height * 0.72 - 4] : [width - wide - 5, height - high - 7];
    const [nose, down] = upright ? [[x, y + 18 * size], height * 0.72 - y - 4] : [[x + 34, y + 3], 40];
    const aims = upright ? 90 : (Math.atan2(top + high * 0.5 - nose[1], left + wide * 0.45 - nose[0]) * 180) / Math.PI;
    const [screen, tall] = [upright ? 90 : 64, upright ? 25 : 23];
    const says = (words, name, most) => `<div class="${name}" style="font-size:calc(var(--u) * ${Math.min(most, (screen * 1.5) / words.length).toFixed(2)})">${words}</div>`;
    const wrecked = layer(`<svg viewBox="0 0 100 ${((100 * high) / wide).toFixed(1)}">${wreck}</svg>`, { width: wide, height: high, name: "wreck", more: `${laid(left, top)}transform:rotate(${upright ? -4 : 5}deg);overflow:hidden;border-radius:calc(var(--u) * 2);border:calc(var(--u) * .8) solid ${INK};box-sizing:border-box;` });
    const sand = `M0 14Q${width * 0.2} 2 ${width * 0.45} 10T${width} 6V40H0Z`;
    const bubbles = times(7, (index) => at(8 + index * (width / 7), height * (0.35 + (index % 3) * 0.2), swing(circle(0, 0, 1 + (index % 3) * 0.6, "none", 'stroke="#bfeaff" stroke-width=".5"'), { y: -14, o: 0.1, takes: 2.2, after: -index * 0.4 })));
    stage.innerHTML =
      `<div class="full deepest fades"></div>${layer(drawing(bubbles, [0, 0, width, height]), { width, height, name: "airs" })}${wrecked}${layer(drawing(path(sand, "#c9a66b", 'stroke-width="1"'), [0, 0, width, 40]), { width, height: 40, more: laid(0, height - 13) })}` +
      `<div class="full grows">${seaweed}</div>${layer("", { width: down, height: down * 0.95, name: "beam", more: `${laid(nose[0], nose[1] - down * 0.475)}opacity:0;` })}` +
      put(fish([-0.8, 0.5], true), FISH_VIEW, ...(upright ? [66, height * 0.63] : [width * 0.8, 17]), size * 0.8, "swims", "opacity:0;") +
      `<div class="part sub" style="width:100%;height:100%"><div class="full hovers" style="transform-origin:${((x / width) * 100).toFixed(0)}% ${((y / height) * 100).toFixed(0)}%">${put(oval(0, 0, 7, 26, "#ffd166"), [-9, -28, 18, 56], x - 108 * size, y + size, size, "screw")}${put(HULL, SUB_VIEW, x, y, size)}${layer(drawing(hero(RED, { mouth: "flat", eyes: "open", look: [1, 0.6] }), [-29, -81, 58, 58]), { width: 56 * size, name: "glass", more: laid(x - 28 * size, y - 28 * size) })}${put(RIM, [-36, -36, 72, 72], x, y, size)}</div></div>` +
      `<div class="part screen" style="width:calc(var(--u) * ${screen});height:calc(var(--u) * ${tall});${laid(upright ? 5 : 5, upright ? height * 0.05 : height - tall - 6)}">${says(t("scene_flood_3"), "asks", upright ? 6.8 : 5.6)}${says(t("scene_flood_3_none"), "none", upright ? 9.6 : 8.4)}</div>`;
    sound("motor", 0.6);
    move(find(".sub"), [{ transform: `translate(${-(x + 114 * size) * u}px, ${-8 * u}px) rotate(5deg)` }, { transform: `translate(${3 * u}px, 0) rotate(2deg)`, offset: 0.8 }, { transform: "none" }], { duration: 1500, delay: 150, easing: "ease-out" });
    for (const after of [500, 1450, 2400]) later(after, () => sound("sonar", 0.45));
    // The light goes here and there, and stops where the scores are.
    const turned = (turn) => `rotate(${(aims + turn).toFixed(1)}deg)`;
    move(find(".beam"), [{ opacity: 0, transform: turned(-42) }, { opacity: 1, transform: turned(-42), offset: 0.05 }, { opacity: 1, transform: turned(22), offset: 0.45 }, { opacity: 1, transform: turned(-14), offset: 0.75 }, { opacity: 1, transform: turned(0) }], { duration: 1150, delay: 1350, easing: "ease-in-out" });
    move(find(".none"), [{ opacity: 0 }, { opacity: 0 }], { duration: 10 });
    return () => {
      sound("nope", 0.8);
      move(find(".none"), [{ opacity: 0, transform: "scale(2)" }, { opacity: 1, transform: "scale(.92)", offset: 0.6 }, { opacity: 1, transform: "none" }], { duration: 260, easing: "ease-in" });
      // And somebody comes along who could have told them.
      later(900, () => sound("blubs", 0.6));
      move(find(".swims"), [{ opacity: 1, transform: `translateX(${(width * 0.5 + 40) * u}px) scaleX(-1)` }, { opacity: 1, transform: "scaleX(-1)", offset: 0.7 }, { opacity: 1, transform: `translateX(${-3 * u}px) scaleX(-1)` }], { duration: 1700, delay: 700, easing: "ease-out" });
    };
  },
};
