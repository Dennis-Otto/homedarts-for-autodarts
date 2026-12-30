/*
 * The last life of somebody in Killer holds for one more round. It goes over a rope with a helmet and a pole, and below
 * it waits a shark with a napkin. The shark jumps, snaps, and hangs there. Then it slides down again and orders
 * something else. The second time two of them jump at once, and both have manners. The third time the table is laid.
 */

import { dies, Sheet } from "./noises.js";
import { at, box, circle, CREAM, face, GOLD, GREEN, GREY, INK, line, loud, oval, path, PINK, PLAIN, puff, RED, text, times, WHITE } from "./parts.js";
import { drawing, layer, laid } from "./scene-parts.js";

// When the life is in the middle of the rope, when something jumps, and when it has it, in milliseconds.
const [WALKED, JUMPS, BITES] = [1350, 1780, 2080];

// The life: a heart with a helmet and a pole, on its feet at 0, 0.
const LIFE_VIEW = [-72, -84, 144, 96];
const LIFE = path("M0 -4C-46 -32 -30 -68 0 -47C30 -68 46 -32 0 -4Z", RED);
const LEGS = line("M-8 -10L-11 -1H-17M8 -10L11 -1H17", INK, 4);
const HARD_HAT = path("M-27 -46Q-28 -78 0 -78T27 -46Q0 -56 -27 -46Z", GOLD) + line("M-9 -76Q-14 -64 -12 -52M9 -76Q14 -64 12 -52", INK, 2.5) + line("M-31 -44Q0 -57 31 -44", INK, 5);
const POLE = line("M-68 -18Q0 -30 68 -18", INK, 8) + line("M-68 -18Q0 -30 68 -18", "#e2a55f", 3.5) + [-68, 68].map((x) => circle(x, -18, 5, WHITE, 'stroke-width="3"')).join("") + [-26, 26].map((x) => circle(x, -24, 5, CREAM, 'stroke-width="3"')).join("");
const life = (looks, more = "") => LEGS + LIFE + at(0, -34, face({ size: 6, ...looks })) + HARD_HAT + more;
const TOOTH = path("M10 -88L24 -84L13 -66Z", WHITE, 'stroke-width="3"');

// The shark from the front, as it comes out of the water: its mouth is at 0, 0.
const SHARK_VIEW = [-114, -118, 228, 640];
const [SKIN, BELLY, MAW] = ["#6c8fb8", "#eef4fb", "#8c1f33"];
const FORK = line("M-94 78V22", INK, 9) + line("M-94 78V22", GREY, 4) + line("M-104 -4V14Q-94 26 -84 14V-4M-94 -4V20", INK, 8) + line("M-104 -4V14Q-94 26 -84 14V-4M-94 -4V20", GREY, 3.5);
const KNIFE = line("M94 78V34", INK, 9) + line("M94 78V34", GREY, 4) + path("M88 34V-4Q104 0 101 34Z", GREY, 'stroke-width="3"');
const SALAD = path("M-94 -2C-122 -6 -124 -34 -106 -40C-104 -58 -82 -58 -80 -40C-62 -34 -66 -6 -94 -2Z", GREEN, 'stroke-width="3"') + line("M-94 -4V-36M-94 -16L-106 -26M-94 -20L-82 -30", "#d9f5c5", 3);
const jaw = times(14, (index) => {
  const turn = ((index + 0.5) / 14) * 2 * Math.PI;
  const [x, y] = [Math.cos(turn), Math.sin(turn)];
  return `M${(42 * x - 8 * y).toFixed(1)} ${(50 * y + 8 * x).toFixed(1)}L${(25 * x).toFixed(1)} ${(31 * y).toFixed(1)}L${(42 * x + 8 * y).toFixed(1)} ${(50 * y - 8 * x).toFixed(1)}`;
});
const SHARK_MOUTHS = {
  maw: oval(0, 0, 45, 53, MAW) + path("M-26 30Q0 4 26 30Q14 48 0 48T-26 30Z", PINK, PLAIN) + path(jaw, WHITE, 'stroke-width="2.5"') + oval(0, 0, 45, 53),
  grin: path("M-38 6Q0 26 38 6Q34 34 0 38T-38 6Z", MAW) + path("M-38 6Q0 26 38 6L31 23L23 15L14 28L5 19L-5 28L-14 19L-23 25L-30 14Z", WHITE, 'stroke-width="2.5"'),
  full: path("M-39 12Q0 24 39 12", "none") + path("M-34 14L-27 24L-19 17L-11 27L-3 19L6 27L14 18L22 25L31 14", WHITE, 'stroke-width="3"') + line("M-46 2Q-50 14 -42 22M46 2Q50 14 42 22", INK, 3.5),
  pout: line("M-20 26Q0 8 20 26", INK, 5),
  gapes: oval(0, 20, 13, 18, MAW),
};
const shark = (mouth, look, more = "") => {
  const [top, eyes] = mouth === "maw" ? [-110, -76] : [-74, -26];
  return path(`M-50 520C-70 170 -66 40 -50 ${top + 62}Q-32 ${top} 0 ${top}T50 ${top + 62}C66 40 70 170 50 520Z`, SKIN) + path("M-32 520C-46 190 -44 92 -28 60Q0 48 28 60C44 92 46 190 32 520Z", BELLY, PLAIN) +
    FORK + KNIFE + [1, -1].map((side) => `<g transform="scale(${side} 1)">${path("M-54 112Q-84 104 -102 60Q-88 48 -82 66Q-68 76 -56 78Z", SKIN)}</g>`).join("") +
    [-19, 19].map((x) => at(x, eyes, `<g class="${mouth === "full" ? "shifts" : ""}">${oval(0, 0, 11, 13, WHITE, 'stroke-width="3"')}${circle(look[0] * 5, look[1] * 6, 5.5, INK, PLAIN)}</g>`)).join("") + SHARK_MOUTHS[mouth] +
    path("M-30 60Q0 74 30 60L38 104Q0 134 -38 104Z", WHITE, 'stroke-width="3.5"') + path("M-34 82Q0 104 34 82M-36 95Q0 120 36 95", "none", `style="stroke:${RED}" stroke-width="4"`) + more;
};
const FIN = path("M-30 20Q-20 -34 26 -40Q12 -10 30 20Z", SKIN) + line("M-44 20Q-24 10 0 18T44 18", WHITE, 5);
const SPLASH = [[-46, -8, 9], [-34, -34, 7], [-20, -14, 12], [-10, -48, 8], [4, -20, 14], [16, -54, 7], [24, -16, 11], [40, -36, 8], [50, -8, 9]].map(([x, y, size]) => puff(x, y, size, "#d7f3ff")).join("");

const wooden = (words, wide) => {
  const lines = words.split("|");
  const size = Math.min(26, (wide * 1.5) / Math.max(...lines.map((one) => one.length))).toFixed(1);
  const high = lines.length * 28 + 18;
  return [high, box(-wide / 2, 0, wide, high, 6, "#c98a4b") + box(-wide / 2 + 6, 6, wide - 12, high - 12, 3, CREAM, 'stroke-width="3"') + lines.map((one, index) => text(one, 0, 32 + index * 28, size, INK, 'text-anchor="middle"')).join("")];
};
const CLOCHE = path("M-66 0Q-66 -76 0 -76T66 0Z", "#d5dde8") + path("M-50 -8Q-50 -54 -14 -64Q-34 -40 -34 -8Z", WHITE, `${PLAIN} opacity=".8"`) + circle(0, -84, 9, GOLD) + box(-74, -5, 148, 11, 5, "#b8c3d2");
const PLATE = oval(0, 0, 84, 12, WHITE) + oval(0, -2, 60, 7, "#dfe7f2", 'stroke-width="2.5"');

export const tightrope = {
  name: "tightrope",
  suits: () => true,
  words: {
    tightrope_snap: ["SNAP!", "SCHNAPP!", "¡ÑAM!", "CLAC\u00a0!", "HAP!", "TRACH!"],
    tightrope_1: ["Fine. Then|the salad.", "Dann eben|Salat.", "Pues nada,|ensalada.", "Bon, alors|une salade.", "Dan maar|een salade.", "No dobra.|Sałatka."],
    tightrope_2: ["After you.", "Nach dir.", "Tú primero.", "Après toi.", "Na jou.", "Ty pierwszy."],
    tightrope_2_too: ["No, no,|after you.", "Nein, nein,|nach dir.", "No, no,|tú primero.", "Non, non,|après toi.", "Nee, nee,|na jou.", "Nie, nie,|po tobie."],
    tightrope_3: ["Kitchen|closed.", "Küche|geschlossen.", "Cocina|cerrada.", "Cuisine|fermée.", "Keuken|gesloten.", "Kuchnia|zamknięta."],
    tightrope_menu: ["Today: last life", "Heute: letztes Leben", "Hoy: la última vida", "Ce soir\u00a0: dernière vie", "Vandaag: laatste leven", "Dziś ostatnie życie"],
  },
  ms: 6400,
  punch: 3550,
  noises: {
    plucks: () => {
      const sheet = new Sheet(1.6, 3);
      [330, 349, 330, 392, 370, 440].forEach((pitch, index) => sheet.tone(index * 0.24, 0.2, pitch, pitch * 0.99, 0.4 + index * 0.05, { fall: 5, shape: (turn) => Math.sin(turn) + 0.4 * Math.sin(3 * turn) }));
      return sheet;
    },
    deep: () => new Sheet(1.5, 7).tone(0, 1.45, 62, 98, 0.8, { fall: -0.4, shape: (turn) => Math.sin(turn) + 0.6 * Math.sin(2 * turn) + 0.3 * Math.sin(5 * turn) }),
    leaps: () => new Sheet(0.7, 11).hiss(0, 0.65, (gone) => 700 + 1500 * gone, dies(1.2), 1.5).tone(0, 0.2, 110, 260, 0.6),
    jaws: () => new Sheet(0.45, 15).tone(0, 0.05, 1500, 500, 1).hiss(0, 0.05, () => 3200, dies(1.5)).tone(0.01, 0.3, 130, 55, 1),
    chews: () => new Sheet(0.9, 19).hiss(0, 0.08, () => 900, dies(0.6)).hiss(0.34, 0.08, () => 800, dies(0.6)).tone(0.66, 0.2, 1240, 1220, 0.4, { fall: 5 }),
    slides: () => new Sheet(0.6, 23).tone(0, 0.55, 980, 340, 0.4, { fall: 0.4, shape: (turn) => Math.sin(turn + 2 * Math.sin(turn * 0.03)) + 0.3 * Math.sin(2 * turn) }).hiss(0.35, 0.25, () => 900, dies(0.9), 1.5),
    popup: () => new Sheet(0.25, 27).tone(0, 0.07, 280, 620, 0.8).tone(0.07, 0.14, 180, 120, 0.7),
    twang: () => new Sheet(0.8, 31).tone(0, 0.75, 220, 82, 0.9, { fall: 2.4, shape: (turn) => Math.sin(turn) + 0.6 * Math.sin(2 * turn + Math.sin(turn * 0.05)) + 0.4 * Math.sin(3 * turn) }).hiss(0, 0.05, () => 2500, dies(1)),
    cutlery: () => {
      const sheet = new Sheet(1.6, 35);
      for (let beat = 0; beat < 6; beat += 1) sheet.tone(beat * 0.25, 0.08, 150, 80, 0.8).tone(beat * 0.25, 0.14, 2100 + (beat % 2) * 300, 2080, 0.25, { fall: 5 });
      return sheet;
    },
    cloche: () => new Sheet(1.2, 39).tone(0, 1.1, 830, 822, 0.6, { fall: 3.4 }).tone(0, 0.9, 1370, 1360, 0.35, { fall: 4 }).tone(0, 0.5, 2210, 2200, 0.25, { fall: 5 }).tone(0, 0.12, 190, 80, 0.9),
    lifts: () => new Sheet(0.7, 43).tone(0, 0.6, 1370, 1480, 0.35, { fall: 1.6 }).hiss(0, 0.25, (gone) => 1200 + 2600 * gone, dies(0.35)),
  },
  css: `
    .tightrope .air { background: linear-gradient(#58c4f2 0%, #a8e6ff 55%, #fff1c9 78%); }
    .tightrope .sun { border-radius: 50%; background: #ffe37a; box-shadow: 0 0 0 calc(var(--u) * 3) rgba(255, 227, 122, .35); }
    .tightrope .deep { top: auto; background: linear-gradient(#1f86b5, #0d4a78); }
    .tightrope .waves { animation: waves 2.2s ease-in-out infinite alternate; }
    @keyframes waves { from { transform: translateX(-4%); } to { transform: translateX(0); } }
    .tightrope .bangs { animation: bangs .25s ease-in 6 alternate; }
    .tightrope .bangs.later { animation-delay: .06s; }
    @keyframes bangs { to { transform: translateY(5%); } }
    .tightrope .shifts { animation: shifts 1.1s .35s ease-in-out both; }
    @keyframes shifts { 0%, 20%, 90%, 100% { transform: none; } 30%, 50% { transform: translateX(-5px); } 60%, 80% { transform: translateX(5px); } }
  `,
  play(place, fact, { t, round }) {
    const { width, height, upright, u, find, later, move, sound } = place;
    const size = Math.min(upright ? 0.42 : 0.4, height * (upright ? 0.0026 : 0.0036));
    const rope = height * (round > 2 ? (upright ? 0.34 : 0.4) : upright ? 0.47 : 0.5);
    const sea = height * (upright ? 0.76 : 0.8);
    const middle = width / 2;
    // A drawing with its 0, 0 at this place, about which it turns.
    const put = (what, view, x, y, name, scale = size, more = "") =>
      layer(drawing(what, view), { width: view[2] * scale, height: view[3] * scale, name, more: `${laid(x + view[0] * scale, y + view[1] * scale)}transform-origin:${((-view[0] / view[2]) * 100).toFixed(1)}% ${((-view[1] / view[3]) * 100).toFixed(1)}%;${more}` });
    const post = (x) => box(x - 2.2, rope - 9, 4.4, sea - rope + 20, 1, "#a9683c", 'stroke-width="1"') + times(4, (index) => box(x - 2.2, rope - 1 + index * 9, 4.4, 4, 0, WHITE, 'stroke-width=".8"')) + circle(x, rope - 10, 3, RED, 'stroke-width="1"');
    const half = (side) => layer(drawing(line(side ? `M0 6L${middle - 4} 1` : `M0 1L${middle - 4} 6`, INK, 1.5), [0, 0, middle - 4, 7]), { width: middle - 4, height: 7, name: `half ${side ? "right" : "left"}`, more: `${laid(side ? middle : 4, rope - 6)}transform-origin:${side ? 100 : 0}% 14%;` });
    const crests = `M-2 5${times(Math.ceil(width / 10) + 2, () => "q5 -6 10 0")}V60H-2Z`;
    const ground = `<div class="full air fades"></div>${layer("", { width: 15, name: "sun fades", more: laid(width - 27, 7) })}<div class="full deep fades" style="height:calc(var(--u) * ${(height - sea).toFixed(2)})"></div>${layer(drawing(post(4) + post(width - 4), [0, 0, width, height]), { width, height, name: "fades" })}${half(0)}${half(1)}`;
    const water = layer(drawing(path(crests, "#2795c4", 'stroke-width="1"'), [0, 0, width * 1.1, 60]), { width: width * 1.1, height: 60, name: "waves fades", more: laid(0, sea - 3) });
    const heart = (looks, name, more) => put(life(looks, more), LIFE_VIEW, middle, rope, `life ${name}`, size, name === "after" ? "opacity:0;" : "");
    // It goes along the rope to the middle, with less and less hope, and is gone `until`.
    const walks = (until, also = []) => {
      const step = (share, turn) => ({ opacity: 1, transform: `translate(${-(middle - 10) * (1 - share) * u}px, ${-4.6 * (1 - share) * u}px) rotate(${turn}deg)`, offset: (share * WALKED) / until });
      const frames = [...[0, 0.17, 0.34, 0.51, 0.68, 0.85, 1].map((share, index) => step(share, index % 2 ? 7 + index : -5 - index)), ...also];
      const stays = also[also.length - 1]?.transform ?? "none";
      sound("plucks", 0.5);
      move(find(".before"), [...frames, { opacity: 1, transform: stays, offset: 0.995 }, { opacity: 0, transform: stays }], { duration: until });
      move(find(".after"), [{ opacity: 0 }, { opacity: 0, offset: 0.99 }, { opacity: 1 }], { duration: until });
      return frames;
    };
    // A sign comes up out of the water.
    const shows = (name, delay = 0) => {
      later(delay, () => sound("popup", 0.8));
      move(find(name), [{ opacity: 1, transform: `translateY(${height * 0.4 * u}px) rotate(12deg)` }, { opacity: 1, transform: `translateY(${-3 * u}px) rotate(-5deg)`, offset: 0.7 }, { opacity: 1, transform: "rotate(-2deg)" }], { duration: 380, delay, easing: "ease-out" });
    };
    return [this.snaps, this.asks, this.dines][round - 1](place, { put, ground, water, heart, size, rope, sea, middle, walks, shows }, t);
  },

  // One shark, and one bite. The pole stays outside.
  snaps({ stage, upright, height, u, find, later, move, sound }, { put, ground, water, heart, size, rope, sea, middle, walks, shows }, t) {
    const mouth = rope - 34 * size;
    const [sits, low] = [upright ? middle + 1 : middle - 32, sea - 46 * size];
    const [, board] = wooden(t("scene_tightrope_1"), 190);
    stage.innerHTML =
      `${ground}${put(shark("maw", [0, 1]), SHARK_VIEW, middle, mouth, "jumps")}${heart({ mouth: "wave", look: [0.6, 1] }, "before")}${heart({ mouth: "grin", look: [-0.6, 1] }, "after", TOOTH)}` +
      `${put(shark("full", [0, 0]), SHARK_VIEW, middle, mouth, "hangs", size, "opacity:0;")}${put(POLE, LIFE_VIEW, middle, rope, "pole")}${put(shark("pout", [upright ? 0 : 1, -1], SALAD), SHARK_VIEW, sits, low, "orders", size, "opacity:0;")}` +
      `${put(FIN, [-44, -42, 88, 64], middle, sea - 6 * size, "fin", size)}${water}${put(SPLASH, [-60, -64, 120, 74], middle, sea, "splash", size * 2, "opacity:0;")}` +
      `${put(loud(t("scene_tightrope_snap"), 0, 0, 40, GOLD), [-150, -40, 300, 60], middle, Math.max(16, mouth - 40 * size), "word", (upright ? 96 : 110) / 300, "opacity:0;")}` +
      put(board, [-98, 0, 196, 76], upright ? middle : middle + Math.min(32, middle - 98 * size - 2), upright ? sea + height * 0.035 : sea - 44 * size, "sign", upright ? Math.min(84 / 196, height * 0.0022) : size, "opacity:0;");
    move(find(".pole"), walks(BITES), { duration: BITES });
    later(300, () => sound("deep", 0.7));
    move(find(".fin"), [{ opacity: 1, transform: `translateX(${(middle + 24) * u}px)` }, { opacity: 1, transform: `translateX(${6 * u}px)`, offset: 0.8 }, { opacity: 1, transform: `translateY(${26 * size * u}px)`, offset: 0.99 }, { opacity: 0, transform: `translateY(${26 * size * u}px)` }], { duration: 1500, delay: 100 });
    later(JUMPS, () => sound("leaps", 0.7));
    const below = `translateY(${(sea - mouth + 130 * size) * u}px)`;
    move(find(".jumps"), [{ opacity: 1, transform: below }, { opacity: 1, transform: "none", offset: 0.98 }, { opacity: 0, transform: "none" }], { duration: BITES - JUMPS, delay: JUMPS, easing: "cubic-bezier(.2,.6,.5,1)" });
    move(find(".splash"), [{ opacity: 0, transform: "scale(.2)" }, { opacity: 1, transform: "scale(.3)", offset: 0.05 }, { opacity: 1, transform: "scale(1)", offset: 0.6 }, { opacity: 0, transform: `translateY(${8 * u}px) scale(1.1)` }], { duration: 650, delay: JUMPS + 60, easing: "ease-out" });
    later(BITES - 20, () => sound("jaws", 1));
    move(find(".hangs"), [{ opacity: 0, transform: "scale(1.12, .84)" }, { opacity: 1, transform: "scale(1.12, .84)", offset: 0.02 }, { opacity: 1, transform: "scale(.96, 1.05)", offset: 0.5 }, { opacity: 1, transform: "none" }], { duration: 260, delay: BITES - 10, easing: "ease-out" });
    move(find(".word"), [{ opacity: 0, transform: "scale(.3) rotate(-14deg)" }, { opacity: 1, transform: "scale(1.15) rotate(-6deg)", offset: 0.2 }, { opacity: 1, transform: "scale(1) rotate(-6deg)", offset: 0.8 }, { opacity: 0, transform: "scale(1) rotate(-6deg)" }], { duration: 650, delay: BITES });
    later(2500, () => sound("chews", 0.5));
    return () => {
      sound("slides", 0.5);
      move(find(".hangs"), [{ opacity: 1, transform: "none" }, { opacity: 1, transform: `translateY(${3 * u}px) scale(.97, 1.04)`, offset: 0.25 }, { opacity: 1, transform: below, offset: 0.99 }, { opacity: 0, transform: below }], { duration: 520, easing: "ease-in" });
      move(find(".after"), [{ opacity: 1, transform: "rotate(-9deg)" }, { opacity: 1, transform: "rotate(8deg)" }, { opacity: 1, transform: "rotate(-5deg)" }, { opacity: 1, transform: "none" }], { duration: 900, delay: 200 });
      move(find(".orders"), [{ opacity: 1, transform: `translateY(${110 * size * u}px)` }, { opacity: 1, transform: `translateY(${-6 * size * u}px)`, offset: 0.7 }, { opacity: 1, transform: "none" }], { duration: 420, delay: 620, easing: "ease-out" });
      shows(".sign", 850);
    };
  },

  // Two at once, from both sides, and neither wants to be the first.
  asks({ stage, upright, height, u, find, later, move, sound }, { put, ground, water, heart, size, rope, sea, middle, walks, shows }, t) {
    const [smaller, beside, mouth] = [size * (upright ? 0.66 : 0.92), upright ? 30 : 37, upright ? rope + 5 : rope - 30 * size];
    const sides = [["left", -1], ["right", 1]];
    const signs = [t("scene_tightrope_2"), t("scene_tightrope_2_too")].map((words, index) => {
      const [high, drawn] = wooden(words, 150);
      const [scale, side] = [upright ? Math.min(62 / 156, height * 0.0025) : size * 0.95, index ? 1 : -1];
      return put(drawn, [-78, 0, 156, high + 2], middle + side * (upright ? 15 : Math.min(39, middle - 78 * scale - 2)), upright ? sea + height * (index ? 0.035 : -0.09) : sea - 26 * size, `says ${index ? "second" : "first"}`, scale, "opacity:0;");
    });
    stage.innerHTML =
      `${ground}${heart({ mouth: "oh", look: [0, 1] }, "before")}${heart({ mouth: "flat", look: [0, -0.8] }, "after")}${put(POLE, LIFE_VIEW, middle, rope, "pole")}` +
      sides.map(([name, side]) => put(shark("maw", [-side, 0.4]), SHARK_VIEW, middle + side * beside, mouth, `jumps ${name}`, smaller) + put(shark("grin", [-side, 0]), SHARK_VIEW, middle + side * beside, mouth, `waits ${name}`, smaller, "opacity:0;")).join("") +
      sides.map(([name, side]) => put(FIN, [-44, -42, 88, 64], middle + side * beside, sea - 6 * size, `fin ${name}`, size)).join("") +
      `${water}${sides.map(([name, side]) => put(SPLASH, [-60, -64, 120, 74], middle + side * beside, sea, `splash ${name}`, smaller * 1.8, "opacity:0;")).join("")}${signs.join("")}`;
    move(find(".pole"), walks(BITES), { duration: BITES });
    later(300, () => sound("deep", 0.7));
    later(JUMPS, () => sound("leaps", 0.8));
    later(BITES + 640, () => sound("chews", 0.4));
    const below = `translateY(${(sea - mouth + 130 * smaller) * u}px)`;
    for (const [name, side] of sides) {
      const leans = `rotate(${-side * 13}deg)`;
      move(find(`.fin.${name}`), [{ opacity: 1, transform: `translateX(${side * (middle + 4) * u}px) scaleX(${side})` }, { opacity: 1, transform: `scaleX(${side})`, offset: 0.8 }, { opacity: 1, transform: `translateY(${26 * size * u}px) scaleX(${side})`, offset: 0.99 }, { opacity: 0, transform: `translateY(${26 * size * u}px)` }], { duration: 1500, delay: 100 });
      // It has its mouth open already, and stops in the air when it sees the other one.
      move(find(`.jumps.${name}`), [{ opacity: 1, transform: `${below} ${leans}` }, { opacity: 1, transform: `translateX(${-side * 3 * u}px) ${leans}`, offset: 0.35 }, { opacity: 1, transform: leans, offset: 0.45 }, { opacity: 1, transform: leans, offset: 0.99 }, { opacity: 0, transform: leans }], { duration: 950, delay: JUMPS, easing: "ease-out" });
      move(find(`.waits.${name}`), [{ opacity: 0, transform: leans }, { opacity: 1, transform: leans, offset: 0.04 }, { opacity: 1, transform: "none" }], { duration: 300, delay: JUMPS + 930 });
      move(find(`.splash.${name}`), [{ opacity: 0, transform: "scale(.2)" }, { opacity: 1, transform: "scale(.3)", offset: 0.05 }, { opacity: 1, transform: "scale(1)", offset: 0.6 }, { opacity: 0, transform: `translateY(${8 * u}px) scale(1.1)` }], { duration: 650, delay: JUMPS + 60, easing: "ease-out" });
    }
    return () => {
      shows(".first");
      shows(".second", 900);
      move(find(".waits.left"), [{ opacity: 1, transform: "none" }, { opacity: 1, transform: "rotate(12deg)", offset: 0.4 }, { opacity: 1, transform: "none" }], { duration: 700, delay: 150, easing: "ease-in-out" });
      move(find(".waits.right"), [{ opacity: 1, transform: "none" }, { opacity: 1, transform: "rotate(-12deg)", offset: 0.4 }, { opacity: 1, transform: "none" }], { duration: 700, delay: 1050, easing: "ease-in-out" });
      move(find(".after"), [{ opacity: 1, transform: "rotate(-6deg)" }, { opacity: 1, transform: "rotate(-6deg)", offset: 0.4 }, { opacity: 1, transform: "rotate(6deg)", offset: 0.6 }, { opacity: 1, transform: "none" }], { duration: 1700, delay: 100, easing: "ease-in-out" });
    };
  },

  // The table is laid, and the rope breaks right above the plate.
  dines({ stage, width, upright, height, u, find, later, move, sound }, { put, ground, water, heart, size, rope, sea, middle, walks }, t) {
    const plate = sea - 2;
    const guests = upright ? [[-19, sea - height * 0.5, 0.22], [19, sea - height * 0.5, 0.22], [-34, sea - 23, 0.28], [34, sea - 23, 0.28]] : [[-51, sea - 21, 0.29], [51, sea - 21, 0.29], [4 - middle, sea - 12, 0.2], [middle - 4, sea - 12, 0.2]];
    const cloth = width + 6;
    const checks = times(Math.floor(cloth / 6), (index) => box(-cloth / 2 + index * 6, index % 2 ? 0 : 3, 6, 3, 0, RED, PLAIN));
    const linen = box(-cloth / 2, 0, cloth, 60, 1.5, WHITE, 'stroke-width="1.2"') + checks + text(t("scene_tightrope_menu"), 0, upright ? 21 : 16, upright ? 7.4 : 7, INK, 'text-anchor="middle"');
    const [high, board] = wooden(t("scene_tightrope_3"), 230);
    const large = upright ? Math.min(92 / 236, height * 0.0026) : size * 0.95;
    const seats = guests.map(([x, y, scale], index) => {
      const look = [x < 0 ? 0.8 : -0.8, 0.2];
      const larger = (scale * size) / (upright ? 0.42 : 0.36);
      return put(`<g class="bangs ${index % 2 ? "later" : ""}">${shark("grin", look)}</g>`, SHARK_VIEW, middle + x, y, "hungry", larger) + put(shark("gapes", look), SHARK_VIEW, middle + x, y, "hears", larger, "opacity:0;");
    });
    stage.innerHTML =
      `${ground}${water}${seats.join("")}${layer(drawing(linen, [-cloth / 2 - 1, -1, cloth + 2, 62]), { width: cloth + 2, height: 62, name: "table", more: laid(middle - cloth / 2 - 1, plate - 1) })}${put(PLATE, [-86, -14, 172, 28], middle, plate + 1, "plate", size)}` +
      `${heart({ mouth: "wave", look: [0, 1] }, "before")}${put(POLE, LIFE_VIEW, middle, rope, "pole")}${put(life({ mouth: "grin", look: [0, 0] }), LIFE_VIEW, middle, plate, "life after", size, "opacity:0;")}` +
      `${put(CLOCHE, [-76, -96, 152, 104], middle, plate, "cloche", size * 1.2, "opacity:0;")}${put(board, [-118, 0, 236, high + 2], middle, plate - 88 * size - (high + 2) * large, "closed", large, "opacity:0;")}`;
    const falls = `translateY(${(plate - rope) * u}px)`;
    walks(2300, [{ opacity: 1, transform: "rotate(-3deg)", offset: 1520 / 2300 }, { opacity: 1, transform: `${falls} rotate(0deg)`, offset: 1800 / 2300 }, { opacity: 1, transform: `${falls} scale(1.12, .84)`, offset: 1850 / 2300 }, { opacity: 1, transform: falls, offset: 1950 / 2300 }]);
    move(find(".pole"), [
      { opacity: 1, transform: `translate(${-(middle - 10) * u}px, ${-4.6 * u}px) rotate(-5deg)` }, { opacity: 1, transform: "rotate(-4deg)", offset: WALKED / 2300 }, { opacity: 1, transform: "rotate(-3deg)", offset: 1520 / 2300 },
      { opacity: 1, transform: `translate(${20 * u}px, ${-12 * u}px) rotate(120deg)`, offset: 1850 / 2300 }, { opacity: 0, transform: `translate(${40 * u}px, ${height * 0.5 * u}px) rotate(400deg)` },
    ], { duration: 2300 });
    sound("cutlery", 0.5);
    later(1500, () => sound("twang", 0.8));
    for (const [side, turn] of [[".left", 68], [".right", -68]]) move(find(side), [{ transform: "none" }, { transform: `rotate(${turn}deg)`, offset: 0.55 }, { transform: `rotate(${turn * 0.8}deg)`, offset: 0.8 }, { transform: `rotate(${turn * 0.95}deg)` }], { duration: 700, delay: 1500, easing: "ease-in" });
    later(1800, () => sound("popup", 0.7));
    later(2280, () => sound("cloche", 0.8));
    move(find(".cloche"), [{ opacity: 0, transform: `translateY(${-70 * u}px)` }, { opacity: 1, transform: `translateY(${-50 * u}px)`, offset: 0.2 }, { opacity: 1, transform: "none", offset: 0.75 }, { opacity: 1, transform: "scale(1.05, .93)", offset: 0.85 }, { opacity: 1, transform: "none" }], { duration: 380, delay: 2000, easing: "ease-in" });
    return () => {
      sound("lifts", 0.8);
      move(find(".cloche"), [{ opacity: 1, transform: "none" }, { opacity: 1, transform: `translate(${14 * u}px, ${-30 * u}px) rotate(24deg)`, offset: 0.4 }, { opacity: 0, transform: `translate(${60 * u}px, ${-80 * u}px) rotate(70deg)` }], { duration: 650, easing: "ease-in" });
      later(420, () => sound("popup", 0.9));
      move(find(".closed"), [{ opacity: 0, transform: `translateY(${10 * u}px) scale(.2)` }, { opacity: 1, transform: "scale(1.1) rotate(-3deg)", offset: 0.6 }, { opacity: 1, transform: "rotate(-1.5deg)" }], { duration: 380, delay: 400, easing: "ease-out" });
      move(find(".after"), [{ opacity: 1, transform: "scale(1.1, .85)" }, { opacity: 1, transform: `translateY(${-3 * u}px)`, offset: 0.5 }, { opacity: 1, transform: "none" }], { duration: 400, delay: 380 });
      stage.querySelectorAll(".hungry").forEach((guest) => move(guest, [{ opacity: 1 }, { opacity: 0 }], { duration: 40, delay: 900 }));
      stage.querySelectorAll(".hears").forEach((guest) => move(guest, [{ opacity: 0, transform: "none" }, { opacity: 1, transform: "none", offset: 0.1 }, { opacity: 1, transform: "translateY(3%)", offset: 0.5 }, { opacity: 1, transform: "none" }], { duration: 420, delay: 880 }));
    };
  },
};
