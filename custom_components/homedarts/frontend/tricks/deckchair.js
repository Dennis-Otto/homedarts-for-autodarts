/*
 * Somebody is far ahead: the dart lies on the beach, as nobody else will be here for a while. The others row, far out
 * on the sea. The second time the gull takes the parasol, and the third time the deck chair, with the dart in it.
 */

import { dies, Sheet } from "./noises.js";
import { arms, at, box, BROWN, circle, CREAM, GOLD, GREEN, INK, line, ORANGE, oval, path, PINK, PLAIN, RED, SKY, text, times, WHITE } from "./parts.js";
import { drawing, layer, laid, safe } from "./scene-parts.js";
import { backdrop, flies, journey } from "./scene-ways.js";
import { says } from "./scene-words.js";

const sunhat =
  path("M-13 2Q-13 -14 0 -14T13 2Z", "#f2d27a") + line("M-13 -1H13", RED, 4) + path("M-27 -1Q0 9 27 -1Q22 8 0 8T-27 -1Z", "#f2d27a") +
  at(0, 18, path("M-15 -4H15V1Q15 7 8.5 7Q3 7 2 1H-2Q-3 7 -8.5 7Q-15 7 -15 1Z", INK, 'stroke-width="2"') + line("M-11 -1L-8 3M5 -1L8 3", "#8fa3c8", 2));
const frame = line("M-52 30L30 -6M-38 34L-8 -2M12 34L-30 4", "#8a5a33", 6);
const cloth = path("M-54 24Q-14 30 4 6L46 -46L54 -40L14 14Q-8 42 -56 34Z", WHITE) + ["M-40 27L-41 35", "M-20 24L-17 34", "M12 -3L20 5", "M29 -25L37 -18"].map((stripe) => line(stripe, RED, 7)).join("");
const sunshade = line("M0 -6V104", "#8a5a33", 6) + path("M-66 6Q-56 -48 0 -50T66 6Q44 -6 33 6Q17 -6 0 6Q-17 -6 -33 6Q-44 -6 -66 6Z", RED) + path("M-33 6Q-26 -34 0 -50Q-6 -20 0 6Q-17 -6 -33 6ZM33 6Q26 -34 0 -50Q44 -44 66 6Q44 -6 33 6Z", WHITE);
const cone = path("M-9 0H9L0 28Z", "#d9a05b") + circle(-5, -5, 8, PINK) + circle(6, -5, 8, CREAM) + circle(0, -13, 8, "#a86b42");
const wing = (side) => `<g class="flaps">${path(side > 0 ? "M0 0Q14 -30 44 -26Q32 -8 0 4Z" : "M0 0Q-14 -30 -44 -26Q-32 -8 0 4Z", WHITE)}${path(side > 0 ? "M30 -27L44 -26Q40 -20 33 -16Z" : "M-30 -27L-44 -26Q-40 -20 -33 -16Z", INK, PLAIN)}</g>`;
const gull = wing(-1) + oval(0, 6, 24, 13, WHITE) + path("M-22 8L-38 2L-36 14Z", WHITE) + circle(20, -6, 10, WHITE) + path("M28 -8L44 -3L28 1Z", ORANGE) + circle(23, -8, 2.2, INK, PLAIN) + line("M17 -14L26 -12", INK, 3) + line("M-4 18V28M6 18V28", ORANGE, 4) + wing(1);
// The others: they row, and don't come nearer.
const rower = (x, color) => at(x, 0, circle(0, -10, 6, CREAM) + path("M0 -16C-12 -20 -10 -30 -7 -31Q-3 -29 0 -25Q3 -29 7 -31C10 -30 12 -20 0 -16Z", color, 'stroke-width="3"') + line("M-2 -4L-16 10", "#8a5a33", 3));
const boat = rower(-14, "#3a86ff") + rower(12, "#2a9d5b") + path("M-34 -4H34Q26 14 14 14H-14Q-26 14 -34 -4Z", BROWN);

const wave = (width, y, color, deep) => `<path d="M-20 ${y}${times(Math.ceil((width + 40) / 14), () => "q3.5 -3 7 0t7 0")}V${y + deep}H-20Z" fill="${color}"/>`;

export const deckchair = {
  name: "deckchair",
  suits: ({ value }) => value > 0,
  words: {
    chair_sign: ["{n} ahead", "{n} voraus", "{n} de ventaja", "{n} d’avance", "{n} voor", "Przewaga {n}"],
    chair_1: ["Wake me when|you catch up.", "Weckt mich, wenn|ihr so weit seid.", "Despertadme cuando|lleguéis hasta aquí.", "Réveillez-moi quand|vous serez là.", "Maak me wakker|als jullie er zijn.", "Obudźcie mnie,|gdy dogonicie."],
    chair_2: ["Anybody still|back there?", "Ist da hinten|noch jemand?", "¿Queda alguien|ahí atrás?", "Il y a encore|quelqu’un derrière ?", "Is daar achter|nog iemand?", "Jest tam ktoś|z tyłu?"],
    chair_3: ["Just five more|minutes …", "Nur noch|fünf Minuten …", "Cinco minutitos|más…", "Encore cinq|petites minutes…", "Nog vijf|minuutjes …", "Jeszcze pięć|minut…"],
  },
  ms: 6000,
  punch: 3500,
  noises: {
    surf: () => {
      const rolls = (gone) => 0.35 + 0.65 * Math.sin(Math.PI * ((gone * 2.4) % 1)) ** 2;
      return new Sheet(5.6, 211).hiss(0, 5.6, (gone) => 600 + 900 * rolls(gone), (gone) => 0.6 * rolls(gone) * Math.min(1, gone * 8) * (1 - gone) ** 0.5, 1.2);
    },
    snore: () => new Sheet(1.2, 213).hiss(0, 0.62, (gone) => 240 + 160 * gone, (gone) => (0.7 + 0.5 * Math.sin(gone * 190)) * Math.sin(Math.PI * gone), 5).hiss(0.72, 0.44, (gone) => 1500 - 700 * gone, (gone) => 0.32 * Math.sin(Math.PI * gone), 6),
    gull: () => {
      const sheet = new Sheet(1.1, 217);
      const cry = (turn) => Math.sin(turn) + 0.7 * Math.sin(2 * turn) + 0.5 * Math.sin(3 * turn);
      for (const [start, long] of [[0, 0.3], [0.34, 0.2], [0.58, 0.18], [0.8, 0.26]]) sheet.tone(start, long, 1500, 960, 0.3, { fall: 0.7, shape: cry });
      return sheet;
    },
    snatch: () => new Sheet(0.4, 219).hiss(0, 0.3, (gone) => 900 + 2600 * gone, (gone) => Math.sin(Math.PI * gone), 2).tone(0.05, 0.12, 420, 900, 0.5).hiss(0.3, 0.06, () => 700, dies(0.8)),
  },
  css: `
    .deckchair .air { background: linear-gradient(#39a9e8 0%, #8fd6f7 52%, #d9f3fb 62%); }
    .deckchair .sunny { border-radius: 50%; background: radial-gradient(circle, #fffbe0 0, #ffe27a 34%, rgba(255, 226, 122, .45) 36%, rgba(255, 226, 122, 0) 70%); animation: warms 2.4s ease-in-out infinite; }
    @keyframes warms { 50% { transform: scale(1.07); } }
    .deckchair .sways { animation: sways 3.4s ease-in-out infinite; }
    .deckchair .sways.two { animation-delay: -1.7s; }
    @keyframes sways { 50% { transform: translateX(3%); } }
    .deckchair .rows { animation: rows 1.2s ease-in-out infinite; }
    @keyframes rows { 50% { transform: translateX(6%) rotate(-3deg); } }
    .deckchair .flaps { animation: flaps .26s ease-in-out infinite; }
    @keyframes flaps { 50% { transform: scaleY(-.45); } }
    .deckchair .bird { left: 0; top: 0; }
    .deckchair .says { transform-origin: 80% 100%; }
  `,
  play(place, { value }, { t, round }) {
    const { stage, width, height, upright, u, still, hero, find, later, move, sound } = place;
    const beach = height * (upright ? 0.66 : 0.7);
    const sea = height * 0.46;
    const floor = height * (upright ? 0.8 : 0.93);
    const size = upright ? 66 : 50;
    const left = upright ? 8 : width * 0.4 - size / 2;
    const table = left + size * (upright ? 1.02 : 1.12);
    // On a wide screen it is smaller, so that the gull has room on top.
    const roof = size * (upright ? 1.28 : 0.98);
    const shade = { x: left - size * 0.2, y: floor - roof * 1.17 };
    const bird = upright ? 32 : 27;
    const lines = t(`scene_chair_${round}`).split("|");
    const sign = t("scene_chair_sign").replace("{n}", safe(value));
    // It lies in the chair, on its side, with its tip on the sand.
    const lies = at(-46, 22, hero(GOLD, { hat: sunhat, eyes: "shut", arms: arms([-20, -64], [22, -20]) }), 52, 0.86);
    stage.innerHTML =
      `<div class="full air fades"></div>${layer("", { width: 58, name: "sunny", more: laid(width - (upright ? 52 : 56), upright ? 8 : -14) })}` +
      `<div class="full sways">${backdrop(place, wave(width, sea, "#1f86c9", height))}</div>` +
      layer(drawing(boat, [-40, -36, 80, 54]), { width: upright ? 17 : 15, height: upright ? 11.5 : 10, name: "rows", more: laid(width * 0.8, sea - (upright ? 6 : 5)) }) +
      `<div class="full sways two">${backdrop(place, wave(width, sea + (beach - sea) * 0.45, "#2f9fdd", height) + wave(width, beach - 3, "#8fdcf5", height))}</div>` +
      backdrop(place, `<path d="M0 ${beach}Q${width * 0.3} ${beach - 5} ${width * 0.6} ${beach + 1}T${width} ${beach - 1}V${height}H0Z" fill="#f4d79a"/>` + times(26, (index) => circle(((index * 41) % 97) * (width / 97), beach + 5 + ((index * 29) % 31) * ((height - beach) / 34), 0.55, "#d9b26a", PLAIN)), "fades") +
      `<div class="part parasol" style="${laid(shade.x, shade.y)}">${layer(drawing(sunshade, [-70, -54, 140, 162]), { width: roof, height: roof * 1.157, name: "fades" })}</div>` +
      `<div class="part leaves" style="left:0;top:0">${layer(drawing(frame + cloth + lies, [-64, -64, 128, 104]), { width: size * 1.2, height: size * 0.975, name: "fades", more: laid(left, floor - size * 0.93) })}</div>` +
      layer(drawing(box(-22, 0, 44, 7, 3, BROWN) + line("M-14 7L-18 34M14 7L18 34", BROWN, 5) + path("M-17 -22H-3L-5 0H-15Z", SKY) + line("M-9 -22L-3 -34", GREEN, 3) + circle(-16, -23, 5, ORANGE, 'stroke-width="2.5"'), [-26, -38, 52, 74]), { width: 17, height: 24.2, name: "fades", more: laid(table, floor - 21.5) }) +
      layer(drawing(cone, [-18, -26, 36, 58]), { width: 9.4, height: 15.1, name: "cone fades", more: laid(table + 8.5, floor - 23) }) +
      layer(drawing(line("M0 20V60", "#8a5a33", 8) + path("M-62 -24H52L70 0L52 24H-62Z", CREAM, 'stroke-width="5"') + text(sign, -4, 9, Math.min(27, 190 / sign.length).toFixed(1), INK, 'text-anchor="middle"'), [-68, -30, 144, 92]), { width: upright ? 40 : 34, height: upright ? 25.6 : 21.7, name: "fades", more: laid(upright ? 34 : width - 42, upright ? floor + 5 : floor - 24) }) +
      `<div class="part bird">${layer(drawing(gull, [-48, -34, 96, 66]), { width: bird, height: bird * 0.69 })}</div>` +
      `<div class="part" style="${laid(upright ? 4 : left - 31, upright ? sea - 10 : floor - size * 0.86)}">${says(lines, upright ? 62 : 44, 92)}</div>`;
    sound("surf", 0.4);
    const bubble = find(".says");
    move(bubble, [{ opacity: 0, transform: "scale(.2)" }, { opacity: 1, transform: "scale(1.06)", offset: 0.7 }, { opacity: 1, transform: "none" }], { duration: 320, delay: 900 });
    later(700, () => sound("snore", 0.45));
    if (!still) later(3300, () => move(bubble, [{ opacity: 1 }, { opacity: 0 }], { duration: 200 }));
    later(2300, () => sound("snore", 0.45));
    // The gull comes in from behind and takes what it likes.
    const [thing, over] = [
      [".cone", { x: table + 13 - bird / 2, y: floor - 23 - bird * 0.62 }],
      [".parasol", { x: shade.x + roof / 2 - bird / 2, y: shade.y - bird * 0.58 }],
      [".leaves", { x: left + size * 0.62 - bird / 2, y: floor - size * 0.93 - bird * 0.42 }],
    ][round - 1];
    const [waits, goes] = [300, 1200];
    const start = { x: width + 4, y: height * 0.12, r: -6 };
    const here = { ...over, r: 0 };
    const away = flies(here, { x: -bird * 2.6, y: over.y - height * (upright ? 0.5 : 0.62), r: -8 }, 0);
    move(find(".bird"), ...journey(u, start, [[2500, [start]], [900, flies(start, here, -4)], [100, [here]], [waits, [{ ...here, y: here.y - 1.2 }, here]], [goes, still ? [here] : away]]));
    later(2600, () => sound("gull", 0.4));
    return () => {
      // Whoever wants less motion sees it before it takes off.
      if (still) return;
      later(waits, () => sound("snatch", 0.6));
      const lifted = away.map(({ x, y, r }) => ({ x: x - here.x, y: y - here.y, r }));
      move(find(thing), ...journey(u, { x: 0, y: 0 }, [[waits, [{ x: 0, y: 0 }]], [goes, lifted]]));
      later(waits + goes + 150, () => sound("snore", 0.5));
      later(waits + goes + 250, () => sound("crowd-laugh.mp3", 0.55));
    };
  },
};
