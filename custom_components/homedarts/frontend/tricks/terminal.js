/*
 * Over with the first dart: it wants to pay, and the card terminal thinks about it for a long time. Then it is too many
 * points. The second time the terminal likes the card so much that it keeps it. The third time it prints the receipt, line
 * by line by line, and at the end of it stands what the visit was worth.
 */

import { dies, Sheet } from "./noises.js";
import { arms, at, BLUE, box, dart, face, GOLD, GREEN, INK, line, path, PLAIN, RED, SHRUG, swing, text, times, WHITE } from "./parts.js";
import { drawing, layer, laid } from "./scene-parts.js";

// When the dart has come, when its card is there, and when the terminal thinks, in milliseconds.
const [COMES, TAPS, THINKS] = [800, 1050, 2200];

// The terminal: the middle of its display is at 0, 0, and it is 132 wide.
const DEVICE_VIEW = [-70, -56, 140, 330];
const KEYS = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "×", "<", "○"].map((key, index) => {
  const [x, y] = [-46 + (index % 3) * 33, 56 + Math.floor(index / 3) * 27];
  return box(x, y, 26, 19, 5, index < 9 ? "#dfe5ee" : [RED, GOLD, GREEN][index - 9], 'stroke-width="3"') + text(key, x + 13, y + 14.5, 14, INK, 'text-anchor="middle"');
}).join("");
const DEVICE = box(-66, -52, 132, 300, 14, "#4a5368") + box(-60, -46, 120, 288, 10, "#5d6880", PLAIN) + box(-55, -41, 110, 82, 6, INK) + KEYS;
const NOTCH = box(-5, -21, 9, 42, 3, "#2a3040") + line("M0 -13V13", "#7dffb0", 2.5);
const BANK_CARD = box(-28, -18, 56, 36, 5, BLUE) + box(-28, -11, 56, 7, 0, INK, PLAIN) + box(-21, 1, 11, 9, 2, GOLD, 'stroke-width="2"') + line("M-5 4H6M10 4H20M-5 10H14", WHITE, 2.5);

// What stands on the display: each line as large as it can be.
const shown = (words, ground, ink, most = 21) => {
  const lines = words.split("|");
  const sizes = lines.map((one) => Math.min(most, 98 / (0.67 * one.length)));
  const high = sizes.reduce((sum, size) => sum + size * 1.16, 0);
  let y = -high / 2;
  return box(-53, -39, 106, 78, 4, ground, PLAIN) + lines.map((one, index) => text(one, 0, ((y += sizes[index] * 1.16) - sizes[index] * 0.3).toFixed(1), sizes[index].toFixed(1), ink, 'text-anchor="middle"')).join("");
};
const DISPLAY_VIEW = [-53, -39, 106, 78];
const [UNLIT, LIT] = ["#0c2b22", "#7dffb0"];

// The receipt: 200 wide, each line 25 high, with the sum and the thanks as the last two.
const LINE = 25;
const receipt = (words) => {
  const [head, ...rest] = words.split("|");
  const thanks = rest.pop();
  const rows = times(rest.length / 2, (index) => {
    const last = index === rest.length / 2 - 1;
    const [what, worth] = rest.slice(index * 2, index * 2 + 2);
    const y = LINE * (index + 2) - (last ? 2 : 7);
    return `${last ? line(`M12 ${y - 25}H188`, INK, 2) : ""}${text(what, 12, y, last ? 24 : 16)}${text(worth, 188, y, last ? 24 : 16, last ? RED : INK, 'text-anchor="end"')}`;
  });
  const count = rest.length / 2 + 2;
  return [count, box(0, 0, 200, (count + 1) * LINE, 0, "#fffdf5", 'stroke-width="3"') + text(head, 100, 18, 18, INK, 'text-anchor="middle"') + rows + text(thanks, 100, count * LINE - 6, 15, INK, 'text-anchor="middle"')];
};
const BLANK = (long) => box(0, -60, 90, long + 60, 0, "#fffdf5", 'stroke-width="3"') + times(Math.floor(long / 14), (index) => line(`M12 ${12 + index * 14}h${28 + ((index * 17) % 20)}M66 ${12 + index * 14}h12`, "#b9bfca", 3));
const PILE = path("M-96 30C-104 2 -84 -14 -62 -8C-60 -34 -26 -40 -14 -20C-2 -46 36 -44 42 -18C64 -30 90 -10 84 8C100 12 100 24 98 30C122 70 140 150 146 260H-146C-140 150 -122 70 -96 30Z", "#fffdf5") + line("M-74 10q18 -14 36 0t36 0M-6 -8q16 -12 30 2t30 -4M20 18q18 -12 34 0t26 -2M-52 24h22M-100 62q24 -16 48 0t48 0M14 54q22 -14 42 0t38 -2M-118 104q26 -16 50 0t50 0M10 98q24 -16 46 0t50 0M-60 146q26 -16 50 0t50 0", "#b9bfca", 3);

export const terminal = {
  name: "terminal",
  suits: () => true,
  words: {
    terminal_card: ["Your card,|please!", "Karte,|bitte!", "¡Tarjeta,|por favor!", "Votre|carte\u00a0!", "Uw kaart,|graag!", "Poproszę|kartę!"],
    terminal_checks: ["Just a|moment …", "Wird|geprüft …", "Un|momento …", "Je|vérifie …", "Even|kijken …", "Chwileczkę|proszę…"],
    terminal_1: ["DECLINED.|Too many|points.", "ABGELEHNT.|Zu viele|Punkte.", "DENEGADA.|Demasiados|puntos.", "REFUSÉE.|Trop de|points.", "GEWEIGERD.|Te veel|punten.", "ODMOWA.|Za dużo|punktów."],
    terminal_2: ["Too much.|But|tasty!", "Zu viel.|Aber|lecker!", "Te pasas.|Pero|¡qué rico!", "C’est trop.|Mais|miam\u00a0!", "Te veel.|Maar wel|lekker!", "Za dużo.|Ale|pycha!"],
    terminal_prints: ["Printing …", "Drucke …", "Imprimo …", "J’imprime …", "Ik print …", "Drukuję…"],
    terminal_bye: ["Come back|soon!", "Komm bald|wieder!", "¡Vuelve|pronto!", "Reviens|vite\u00a0!", "Kom snel|terug!", "Wróć|wkrótce!"],
    terminal_3: [
      "RECEIPT|1st dart|too much|2nd dart|cancelled|3rd dart|cancelled|Way there|0|Way back|0|Applause|0|TOTAL|0|Thank you!",
      "KASSENBON|1. Dart|zu viel|2. Dart|entfällt|3. Dart|entfällt|Hinweg|0|Rückweg|0|Applaus|0|SUMME|0|Vielen Dank!",
      "RECIBO|Dardo 1|de más|Dardo 2|anulado|Dardo 3|anulado|Ida|0|Vuelta|0|Aplausos|0|TOTAL|0|¡Gracias!",
      "TICKET|1re fléchette|trop|2e fléchette|annulée|3e fléchette|annulée|Aller|0|Retour|0|Bravos|0|TOTAL|0|Merci\u00a0!",
      "KASSABON|1e pijl|te veel|2e pijl|vervalt|3e pijl|vervalt|Heenweg|0|Terugweg|0|Applaus|0|TOTAAL|0|Bedankt!",
      "PARAGON|1. lotka|za dużo|2. lotka|anulowano|3. lotka|anulowano|Tam|0|Z powrotem|0|Brawa|0|SUMA|0|Dziękujemy!",
    ],
  },
  ms: 6200,
  punch: 3250,
  noises: {
    trots: () => new Sheet(0.75, 3).tone(0, 0.06, 320, 520, 0.5).tone(0.2, 0.06, 340, 560, 0.5).tone(0.4, 0.06, 360, 600, 0.5).tone(0.6, 0.06, 380, 640, 0.5),
    beep: () => new Sheet(0.2, 5).tone(0, 0.15, 1760, 1760, 0.7, { fall: 0.4 }),
    ticks: () => {
      const sheet = new Sheet(1.1, 7);
      for (let step = 0; step < 4; step += 1) sheet.tone(step * 0.27, 0.08, 880 + step * 55, 880 + step * 55, 0.5, { fall: 1 });
      return sheet;
    },
    refused: () => {
      const buzz = (turn) => Math.sin(turn) + 0.6 * Math.sin(3 * turn) + 0.35 * Math.sin(5 * turn);
      return new Sheet(0.85, 9).tone(0, 0.24, 165, 163, 0.8, { fall: 0.3, shape: buzz }).tone(0.32, 0.48, 123, 120, 0.9, { fall: 0.5, shape: buzz });
    },
    ahem: () => new Sheet(0.7, 13).tone(0, 0.18, 190, 150, 0.7, { fall: 0.8, shape: (turn) => Math.sin(turn) + 0.7 * Math.sin(2 * turn) + 0.4 * Math.sin(5 * turn) }).hiss(0, 0.16, () => 900, dies(0.4)).tone(0.28, 0.28, 170, 128, 0.7, { fall: 0.8, shape: (turn) => Math.sin(turn) + 0.7 * Math.sin(2 * turn) + 0.4 * Math.sin(5 * turn) }).hiss(0.28, 0.22, () => 800, dies(0.4)),
    tugs: () => new Sheet(0.95, 17).tone(0, 0.16, 420, 640, 0.4).tone(0.24, 0.16, 620, 430, 0.4).tone(0.48, 0.16, 440, 690, 0.45).tone(0.72, 0.16, 660, 440, 0.4),
    slurps: () => new Sheet(0.5, 19).hiss(0, 0.36, (gone) => 700 + 2600 * gone, (gone) => 0.4 + 0.6 * gone, 5).tone(0.34, 0.1, 240, 700, 0.9),
    munches: () => new Sheet(0.95, 23).hiss(0, 0.09, () => 1500, dies(1)).cracks(0, 0.06, 5, 0.7).hiss(0.28, 0.09, () => 1300, dies(1)).cracks(0.28, 0.06, 5, 0.7).hiss(0.56, 0.09, () => 1100, dies(0.9)).tone(0.8, 0.12, 300, 120, 0.5),
    burps: () => new Sheet(0.45, 29).tone(0, 0.4, 118, 74, 0.9, { fall: 0.7, shape: (turn) => Math.sin(turn + Math.sin(turn * 0.21)) + 0.7 * Math.sin(2 * turn) + 0.6 * Math.sin(3 * turn) + 0.4 * Math.sin(6 * turn) }),
    printer: () => {
      const sheet = new Sheet(0.24, 31);
      for (let step = 0; step < 6; step += 1) sheet.hiss(step * 0.035, 0.026, () => 2300 + (step % 2) * 500, dies(0.9), 3);
      return sheet.tone(0, 0.21, 210, 230, 0.25, { fall: 0.2, shape: (turn) => Math.sin(turn) + 0.6 * Math.sin(3 * turn) });
    },
    till: () => new Sheet(1.1, 37).cracks(0, 0.03, 5, 0.8).tone(0.06, 1, 2093, 2088, 0.55, { fall: 3.2 }).tone(0.06, 0.8, 3136, 3130, 0.35, { fall: 4 }),
  },
  css: `
    .terminal .shop { background: linear-gradient(#ffd9a8 0%, #ffb27a 62%, #c97b4a 62%, #a55f36 100%); }
    .terminal .shelf { background: repeating-linear-gradient(90deg, rgba(120, 60, 24, .16) 0 calc(var(--u) * 6), rgba(255, 255, 255, .12) calc(var(--u) * 6) calc(var(--u) * 12)); bottom: 38%; }
    .terminal .red { background: radial-gradient(circle, rgba(230, 57, 70, 0) 40%, rgba(230, 57, 70, .75)); opacity: 0; }
    .terminal .slip { overflow: hidden; }
  `,
  play(place, fact, { t, round }) {
    const { width, height, upright } = place;
    const size = upright ? 0.46 : height * 0.006;
    const person = upright ? Math.min(0.52, height * 0.0036) : height * 0.0068;
    const floor = height * (upright ? 0.86 : 0.965);
    // A drawing with its 0, 0 at this place, about which it turns.
    const put = (what, view, x, y, scale, name = "", more = "") =>
      layer(drawing(what, view), { width: view[2] * scale, height: view[3] * scale, name, more: `${laid(x + view[0] * scale, y + view[1] * scale)}transform-origin:${((-view[0] / view[2]) * 100).toFixed(1)}% ${((-view[1] / view[3]) * 100).toFixed(1)}%;${more}` });
    const shop = `<div class="full shop fades"></div><div class="full shelf fades"></div>`;
    // The terminal with everything that its display shows one after the other, and with its side open for a card.
    const machine = (x, y, scale, shows, more = "") => `<div class="part machine" style="width:100%;height:100%;transform-origin:${((x / width) * 100).toFixed(0)}% 100%">${put(DEVICE, DEVICE_VIEW, x, y, scale)}${shows.map(([name, words, ground, ink], index) => put(shown(words, ground, ink), DISPLAY_VIEW, x, y, scale, name, index ? "opacity:0;" : "")).join("")}${more}</div>`;
    return [this.declines, this.eats, this.prints][round - 1](place, { put, shop, machine, size, person, floor }, t);
  },

  // It holds its card to the terminal, and those behind it are in a hurry.
  declines({ stage, width, height, upright, u, hero, find, later, move, sound }, { put, shop, machine, size, person, floor }, t) {
    const [x, y] = [upright ? 29 : 5 + 66 * size, upright ? Math.max(26, floor - 112) : 4 + 52 * size];
    const edge = x + 66 * size;
    const stands = Math.min(edge + 1 + 52 * person, width - 31 * person);
    const card = person * 0.72;
    const queue = upright ? [[109, floor - 86 * person, -48, BLUE], [110, floor - 142 * person, -48, GREEN]] : [[width - 11, floor - 3, 0, BLUE], [width + 1, floor, 0, GREEN]];
    const blocks = times(5, (index) => put(box(0, 0, 15, 12, 2, LIT, PLAIN), [0, 0, 15, 12], x + (-45 + index * 18.8) * size, y + 25 * size, size, `block b${index}`, "opacity:0;"));
    stage.innerHTML =
      `${shop}<div class="full red"></div>${queue.map(([left, top, turn, color], index) => put(at(0, 0, dart(color, { eyes: "open", mouth: "flat", look: [-1, index ? 0.3 : 0], arms: arms([-20, -22], [20, -22]) }), turn), [-60, -120, 120, 130], left, top, person * 0.86, `waits w${index}`)).join("")}` +
      `${machine(x, y, size, [["card-please", t("scene_terminal_card"), UNLIT, LIT], ["checks", t("scene_terminal_checks"), UNLIT, LIT]])}${blocks}${put(shown(t("scene_terminal_1"), "#d62839", WHITE), DISPLAY_VIEW, x, y, size, "declined", "opacity:0;")}` +
      `<div class="part payer" style="width:100%;height:100%;transform-origin:${((stands / width) * 100).toFixed(0)}% ${((floor / height) * 100).toFixed(0)}%">${put(hero(RED, { eyes: "open", mouth: "smile", look: [-1, 0], arms: arms([-30, -44], [22, -26]) }), [-46, -124, 92, 132], stands, floor, person)}${put(BANK_CARD, [-30, -20, 60, 40], stands - 34 * person, floor - 46 * person, card, "bank-card")}</div>`;
    const away = (width - stands + 24) * u;
    const hop = (share, lift) => ({ transform: `translate(${away * (1 - share)}px, ${-lift * u}px)`, offset: (share * COMES) / 1500 });
    sound("trots", 0.5);
    move(find(".payer"), [hop(0, 0), hop(0.125, 6), hop(0.25, 0), hop(0.375, 6), hop(0.5, 0), hop(0.625, 6), hop(0.75, 0), hop(0.875, 6), hop(1, 0), { transform: `translateX(${-7 * u}px) rotate(-7deg)`, offset: TAPS / 1500 }, { transform: `translateX(${-7 * u}px) rotate(-7deg)`, offset: (TAPS + 200) / 1500 }, { transform: "none" }], { duration: 1500 });
    later(TAPS, () => sound("beep", 0.6));
    move(find(".checks"), [{ opacity: 0 }, { opacity: 1 }], { duration: 20, delay: TAPS + 40 });
    later(TAPS + 120, () => sound("ticks", 0.6));
    for (const index of [0, 1, 2, 3]) move(find(`.b${index}`), [{ opacity: 0 }, { opacity: 1 }], { duration: 30, delay: TAPS + 120 + index * 270 });
    [0, 1].forEach((index) => move(find(`.w${index}`), [{ transform: `translateX(${40 * u}px)` }, { transform: `translate(${20 * u}px, ${-5 * u}px)` }, { transform: "none" }], { duration: 420, delay: THINKS - 500 + index * 260, easing: "ease-out" }));
    return () => {
      sound("refused", 0.9);
      move(find(".declined"), [{ opacity: 1, transform: "scale(1.12)" }, { opacity: 1, transform: "scale(.97)", offset: 0.6 }, { opacity: 1, transform: "none" }], { duration: 220, easing: "ease-out" });
      move(find(".red"), [{ opacity: 0 }, { opacity: 1, offset: 0.15 }, { opacity: 0.35 }], { duration: 1100 });
      // The card hangs its head, and so does whoever holds it.
      move(find(".bank-card"), [{ transform: "none" }, { transform: `translateY(${3 * u}px) rotate(-96deg)`, offset: 0.4 }, { transform: `translateY(${3 * u}px) rotate(-70deg)`, offset: 0.7 }, { transform: `translateY(${3 * u}px) rotate(-82deg)` }], { duration: 900, delay: 350, easing: "ease-in-out" });
      move(find(".payer"), [{ transform: "none" }, { transform: "rotate(5deg) scaleY(.94)" }], { duration: 500, delay: 350, easing: "ease-out" });
      later(1350, () => sound("ahem", 0.8));
      [0, 1].forEach((index) => move(find(`.w${index}`), [{ transform: "none" }, { transform: `translate(${-5 * u}px, ${-3 * u}px) rotate(-10deg)`, offset: 0.3 }, { transform: `translate(${-4 * u}px, 0) rotate(-8deg)` }], { duration: 600, delay: 1350 + index * 180, easing: "ease-out" }));
    };
  },

  // It wants its card back, and the terminal wants it as well.
  eats({ stage, width, height, upright, u, hero, find, later, move, sound }, { put, shop, machine, size, person, floor }, t) {
    const [x, y] = [upright ? 29 : 5 + 66 * size, upright ? Math.max(26, floor - 112) : 4 + 52 * size];
    const edge = x + 66 * size;
    const stands = Math.min(edge + 1 + 52 * person, width - 31 * person);
    const hand = floor - 46 * person;
    const smiles = at(0, -6, face({ size: 13, eyes: "happy", mouth: "none" })) + at(0, 16, swing(path("M-24 -6Q0 24 24 -6Z", RED), { s: 0.6, takes: 0.2 }));
    stage.innerHTML =
      `${shop}<div class="part payer" style="width:100%;height:100%;transform-origin:${((stands / width) * 100).toFixed(0)}% ${((floor / height) * 100).toFixed(0)}%">${put(hero(RED, { eyes: "open", mouth: "wave", look: [-1, 0], arms: arms([-30, -44], [-14, -26]) }), [-46, -124, 92, 132], stands, floor, person)}${put(BANK_CARD, [-30, -20, 60, 40], stands - 34 * person, hand, person * 0.72, "bank-card")}</div>` +
      machine(x, y, size, [["card-please", t("scene_terminal_card"), UNLIT, LIT], ["checks", t("scene_terminal_checks"), UNLIT, LIT], ["tasty", t("scene_terminal_2"), LIT, UNLIT]], put(box(-53, -39, 106, 78, 4, LIT, PLAIN) + smiles, DISPLAY_VIEW, x, y, size, "smiles", "opacity:0;") + put(NOTCH, [-6, -22, 12, 44], edge, hand, person * 1.1));
    const away = (width - stands + 24) * u;
    const until = 2300;
    const hop = (share, lift) => ({ transform: `translate(${away * (1 - share)}px, ${-lift * u}px)`, offset: (share * COMES) / until });
    const pull = (ms, x_, turn) => ({ transform: `translateX(${-x_ * u}px) rotate(${turn}deg)`, offset: ms / until });
    sound("trots", 0.5);
    move(find(".payer"), [hop(0, 0), hop(0.125, 6), hop(0.25, 0), hop(0.375, 6), hop(0.5, 0), hop(0.625, 6), hop(0.75, 0), hop(0.875, 6), hop(1, 0), pull(TAPS, 15, -4), pull(1250, 15, 0), pull(1400, 9, 12), pull(1550, 15, -3), pull(1750, 8, 16), pull(1900, 15, -4), pull(2100, 9, 14), pull(until, 13, 4)], { duration: until });
    move(find(".machine"), [{ transform: "none", offset: 0 }, { transform: "none", offset: 1250 / until }, { transform: "rotate(1.6deg)", offset: 1400 / until }, { transform: "rotate(-1deg)", offset: 1550 / until }, { transform: "rotate(2deg)", offset: 1750 / until }, { transform: "rotate(-1deg)", offset: 1900 / until }, { transform: "rotate(1.6deg)", offset: 2100 / until }, { transform: "none", offset: 1 }], { duration: until });
    later(TAPS, () => sound("beep", 0.6));
    move(find(".checks"), [{ opacity: 0 }, { opacity: 1 }], { duration: 20, delay: TAPS + 40 });
    later(1280, () => sound("tugs", 0.6));
    return () => {
      sound("slurps", 0.9);
      move(find(".bank-card"), [{ transform: "none" }, { transform: `translateX(${-40 * u}px)` }], { duration: 230, easing: "ease-in" });
      move(find(".payer"), [{ transform: `translateX(${-13 * u}px) rotate(4deg)` }, { transform: `translateX(${-13 * u}px) rotate(4deg)`, offset: 0.35 }, { transform: `translate(${2 * u}px, ${-6 * u}px) rotate(16deg)`, offset: 0.6 }, { transform: "rotate(-4deg)", offset: 0.85 }, { transform: "none" }], { duration: 650, easing: "ease-out" });
      later(420, () => sound("munches", 0.8));
      move(find(".smiles"), [{ opacity: 1 }, { opacity: 1, offset: 0.99 }, { opacity: 0 }], { duration: 1330, delay: 120 });
      const chew = (step) => ({ transform: step % 2 ? "scale(1.05, .94)" : "scale(.98, 1.02)" });
      move(find(".machine"), [{ transform: "none" }, ...[1, 2, 3, 4, 5, 6].map(chew), { transform: "none" }], { duration: 950, delay: 420, easing: "ease-in-out" });
      later(1450, () => sound("burps", 0.9));
      move(find(".tasty"), [{ opacity: 0, transform: "scale(1.15)" }, { opacity: 1, transform: "scale(1.15)", offset: 0.02 }, { opacity: 1, transform: "none" }], { duration: 260, delay: 1440, easing: "ease-out" });
    };
  },

  // The receipt gets longer and longer, up to the sum.
  prints({ stage, width, height, upright, u, hero, find, later, move, sound }, { put, shop, machine, size, person, floor }, t) {
    const scale = size * (upright ? 1.15 : 0.92);
    const [x, slot] = [upright ? 38 : 3 + 66 * scale, height * (upright ? 0.56 : 0.5)];
    const [count, paper] = receipt(t("scene_terminal_3"));
    const wide = (upright ? 0.35 : height * 0.0037);
    const step = LINE * wide;
    const [stands, ground] = upright ? [83, height * 0.975] : [width - 27, floor];
    const roll = upright ? 0.28 : 0.32;
    const long = (ground - 4) / roll;
    stage.innerHTML =
      `${shop}<div class="part slip" style="${laid(x - 101 * wide, 0)}width:calc(var(--u) * ${202 * wide});height:calc(var(--u) * ${slot})">${put(paper, [-1, 0, 202, count * LINE], wide, slot - count * step - 3, wide, "paper")}</div>` +
      `${put(BLANK(long), [-2, 0, 94, long], stands - 45 * roll, 0, roll, "rolls", "opacity:0;")}` +
      `${machine(x, slot + 50 * scale, scale, [["prints", t("scene_terminal_prints"), UNLIT, LIT], ["bye", t("scene_terminal_bye"), LIT, UNLIT]])}` +
      `${put(hero(RED, { eyes: "open", mouth: "oh", look: [-1, -0.6], arms: SHRUG }), [-46, -124, 92, 132], stands, ground, person, "payer")}${put(PILE, [-106, -50, 212, 90], stands, ground - 14 * person, person * 0.42, "heap")}`;
    // Line by line, faster and faster. The last two are for the end.
    const starts = Array.from({ length: count - 2 }, (_, index) => 500 + index * 330 - index * index * 6);
    const until = starts[starts.length - 1] + 260;
    const printed = (lines, ms) => ({ transform: `translateY(${((count - lines) * step * u + (lines ? 0 : 4 * u)).toFixed(1)}px)`, offset: ms / until });
    move(find(".paper"), [printed(0, 0), ...starts.flatMap((start, index) => [printed(index, start), printed(index + 1, start + 200)]), printed(count - 2, until)], { duration: until });
    for (const start of starts) later(start, () => sound("printer", 0.6));
    move(find(".rolls"), [{ opacity: 0, transform: "translateY(-100%)" }, { opacity: 1, transform: "translateY(-96%)", offset: 0.04 }, { opacity: 1, transform: "none" }], { duration: 1300, delay: 1300, easing: "ease-in" });
    const heaped = (share) => `translateY(${(1 - share) * 40 * person * u}px) scale(${(0.6 + share * 0.4).toFixed(2)})`;
    move(find(".heap"), [{ opacity: 0, transform: heaped(0) }, { opacity: 1, transform: heaped(0.1), offset: 0.2 }, { opacity: 1, transform: heaped(0.6) }], { duration: 500, delay: 2500, easing: "ease-out" });
    return () => {
      sound("printer", 0.7);
      later(200, () => sound("till", 0.9));
      const last = (lines) => `translateY(${((count - lines) * step * u).toFixed(1)}px)`;
      move(find(".paper"), [{ transform: last(count - 2) }, { transform: last(count - 1), offset: 0.2 }, { transform: last(count - 1), offset: 0.75 }, { transform: "none" }], { duration: 1000 });
      later(750, () => sound("printer", 0.7));
      move(find(".bye"), [{ opacity: 0, transform: "scale(1.15)" }, { opacity: 1, transform: "scale(1.15)", offset: 0.02 }, { opacity: 1, transform: "none" }], { duration: 260, delay: 1200, easing: "ease-out" });
      // And it goes on, until only the hat looks out.
      for (const after of [1500, 1750, 2000]) later(after, () => sound("printer", 0.35));
      move(find(".heap"), [{ opacity: 1, transform: heaped(0.6) }, { opacity: 1, transform: `translateY(${-30 * person * u}px) scale(${upright ? 1.2 : 1.5})` }], { duration: 1100, delay: 1300, easing: "ease-in-out" });
      move(find(".payer"), [{ transform: "none" }, { transform: "rotate(-5deg)" }, { transform: "rotate(5deg)" }, { transform: "rotate(-3deg)" }, { transform: "none" }], { duration: 900, delay: 1400 });
    };
  },
};
