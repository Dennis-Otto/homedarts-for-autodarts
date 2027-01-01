/*
 * The 1, again and again: it keeps a shop, and whoever comes so often has a card there. Every dart brings a stamp, and
 * the number of them is true. The second time the 1 knows what it will be, and the third time the best customer hangs
 * on the wall.
 */

import { dies, Sheet } from "./noises.js";
import { arms, at, BLUE, box, BROWN, circle, CREAM, face, GOLD, GREEN, INK, line, path, PINK, PLAIN, RED, text, times, WHITE } from "./parts.js";
import { laid, put } from "./scene-parts.js";
import { backdrop } from "./scene-ways.js";
import { says } from "./scene-words.js";

// When the last stamp comes before the punchline, how far they are apart, and when it gets dark.
const LAST_STAMP = 2050;
const APART = 480;
const DIMS = 2350;
const TELLS = 3000;

// The card, with room for ten; 0, 0 is its middle.
const CARD_VIEW = [-110, -94, 236, 178];
const spotOf = (index) => [-80 + (index % 5) * 40, index < 5 ? -4 : 42];
const gift = box(-9, -6, 18, 15, 1, PINK, 'stroke-width="3"') + box(-11, -10, 22, 6, 1, PINK, 'stroke-width="3"') + line("M0 -10V9M0 -11Q-9 -20 -10 -12T0 -11Q9 -20 10 -12T0 -11", RED, 3);
const inked = (index) => `<g transform="rotate(${((index * 47) % 40) - 20})" opacity=".92">${circle(0, 0, 15, "none", `stroke="${RED}" stroke-width="4"`)}${text(1, 0, 9, 25, RED, 'text-anchor="middle"')}</g>`;
const cardOf = (count, full) =>
  times(Math.min(full, 3), (index) => at((Math.min(full, 3) - index) * 6, (index - Math.min(full, 3)) * 6, box(-104, -72, 208, 150, 10, index % 2 ? "#f1d9a8" : "#e2bd78", 'stroke-width="4"'))) +
  box(-104, -72, 208, 150, 10, CREAM, 'stroke-width="5"') + path("M-102 -62Q-102 -70 -94 -70H94Q102 -70 102 -62V-34H-102Z", RED, PLAIN) + text("BONUS", -90, -42, 27, WHITE) + text(`${count} × 1`, 90, -42, 27, GOLD, 'text-anchor="end"') +
  times(10, (index) => at(...spotOf(index), circle(0, 0, 16, WHITE, `stroke="#d9c79c" stroke-width="3" stroke-dasharray="5 5"`) + (index < 9 ? text(index + 1, 0, 6, 17, "#d9c79c", 'text-anchor="middle"') : gift)));

// The 1 itself, behind its counter, and what it stamps with.
const ONE = path("M-15 -128L-44 -106L-32 -84L-15 -95V0H20V-128Z", GOLD, 'stroke-width="6"');
const HAND = "M-14 -64Q-40 -62 -30 -34";
const keeper =
  line(HAND, INK, 13) + ONE + line(HAND, GOLD, 5) + path("M-15 -48H20V0H-15Z", WHITE, 'stroke-width="4"') + line("M-15 -46L-6 -62M20 -46L12 -62", WHITE, 4) + path("M-9 -58L2 -53L14 -58V-46L2 -51L-9 -46Z", RED, 'stroke-width="3"') +
  at(3, -98, face({ size: 5.4, gap: 7.5, look: [-1, 0.2], mouth: "none" })) + at(3, -84, path("M0 -3C-5 -7 -13 -5 -15 2Q-7 5 0 0Q7 5 15 2C13 -5 5 -7 0 -3Z", "#6b4226", 'stroke-width="2.5"')) + path("M-15 -128Q2 -142 20 -128Z", "#6b4226", 'stroke-width="5"');
const stamper = box(-15, -9, 30, 10, 2, RED, 'stroke-width="4"') + path("M-6 -9Q-3 -24 -9 -30A10 10 0 1 1 9 -30Q3 -24 6 -9Z", BROWN, 'stroke-width="4"');
const awning = (width) => times(Math.ceil(width / 9), (index) => path(`M${index * 9} -1H${index * 9 + 9}V5Q${index * 9 + 4.5} 10 ${index * 9} 5Z`, index % 2 ? WHITE : RED, 'stroke-width=".7"'));

export const bonus = {
  name: "bonus",
  suits: ({ value }) => value > 0,
  words: {
    bonus_1: ["Every tenth one|is free.", "Der zehnte Einser|ist gratis.", "El décimo uno,|gratis.", "Le dixième 1|est offert.", "De tiende één|is gratis.", "Co dziesiąta|gratis."],
    bonus_2: ["The usual?", "Das Übliche?", "¿Lo de siempre?", "Comme|d’habitude ?", "Zoals altijd?", "To co zwykle?"],
    bonus_3: ["Customer|of the month.", "Kunde|des Monats.", "Cliente|del mes.", "Client|du mois.", "Klant|van de maand.", "Klient|miesiąca."],
  },
  ms: 6300,
  punch: TELLS,
  noises: {
    enters: () => new Sheet(0.9, 503).tone(0, 0.5, 2093, 2093, 0.5, { fall: 3 }).tone(0.12, 0.7, 2637, 2637, 0.5, { fall: 3 }),
    thumps: () => new Sheet(0.3, 509).tone(0, 0.13, 150, 60, 1).hiss(0, 0.035, () => 900, dies(1.1)).tone(0.1, 0.05, 420, 300, 0.25),
    register: () => new Sheet(0.9, 521).cracks(0, 0.03, 4, 0.9).tone(0.02, 0.05, 300, 200, 0.6).tone(0.1, 0.7, 2349, 2349, 0.5, { fall: 3 }).tone(0.1, 0.6, 3520, 3520, 0.3, { fall: 4 }),
    drums: () => {
      const sheet = new Sheet(0.8, 523);
      for (let index = 0; index < 26; index += 1) sheet.hiss(index * 0.028, 0.026, () => 900, dies(0.35 + index * 0.02)).tone(index * 0.028, 0.026, 190, 150, 0.2);
      return sheet;
    },
    honours: () => {
      const sheet = new Sheet(1.4, 541);
      const brass = (turned) => Math.sin(turned) + 0.5 * Math.sin(2 * turned) + 0.33 * Math.sin(3 * turned) + 0.2 * Math.sin(4 * turned);
      for (const [start, long, ...pitches] of [[0, 0.13, 392, 494], [0.15, 0.13, 392, 494], [0.3, 1, 523, 659, 784]]) for (const pitch of pitches) sheet.tone(start, long, pitch, pitch, 0.3, { fall: 0.7, shape: brass });
      return sheet;
    },
  },
  css: `
    .bonus .fresh, .bonus .says, .bonus .dark, .bonus .beam, .bonus .frame, .bonus .scrap { opacity: 0; }
    .bonus .says { transform-origin: 70% 100%; }
    .bonus .dark { background: #140d22; }
    .bonus .beam { background: radial-gradient(closest-side, rgba(255,240,190,.85), rgba(255,240,190,.35) 70%, rgba(255,240,190,0)); }
  `,
  play(place, { value }, { beds, t, round }) {
    const { stage, width, height, upright, u, still, hero, find, later, soon, move, sound } = place;
    const [usual, honoured] = [round === 2, round > 2];
    // The stamps on this card, how many of them are new, and the cards that are full.
    const count = ((value - 1) % 10) + 1;
    const fresh = Math.min(count, beds.filter((bed) => /^\D1$/.test(bed)).length);
    const [k, cx, cy] = upright ? [0.38, 48, 42] : [Math.min(0.33, (width - 72) / 232), 24 + (width - 72) / 2, 39];
    const desk = upright ? height - 50 : height - 17;
    const [one, large] = upright ? [74, 0.44] : [width - 24, 0.31];
    const [guest, size, ground] = upright ? [25, 0.48, desk + 36] : [14, 0.36, height - 2];
    const spot = (index) => spotOf(index).map((along, axis) => along * k + [cx, cy][axis]);
    const room =
      box(-1, -1, width + 2, height + 2, 0, "#cfe8d8", PLAIN) + times(Math.ceil(width / 12), (index) => box(index * 12, -1, 6, height, 0, "#bfdecb", PLAIN)) + `<g stroke="${INK}">${awning(width)}</g>`;
    const counter = box(-2, desk, width + 4, height, 0, "#b9764a", `stroke="${INK}" stroke-width="1.1"`) + times(Math.ceil(width / 18), (index) => box(index * 18 + 3, desk + 8, 12, height, 1, "#a86640", PLAIN)) + box(-2, desk - 1, width + 4, 5, 0, "#e3b27c", `stroke="${INK}" stroke-width="1.1"`);
    const pencil = [one - 30 * large, desk - 34 * large];
    const lines = t(`scene_bonus_${round}`).split("|");
    // What it says is above its head, or beside it where there is no room.
    const wide = upright ? 54 : 47;
    const said = upright ? [2, ground - 134 * size - wide * 0.48] : [Math.min(width - wide - 1, one - wide * 0.62), desk - 134 * large - wide * 0.48];
    const visitor = (looks) => hero("#3a86ff", { mouth: "smile", look: [1, -0.4], arms: arms([-24, -34], [28, -56]), ...looks });
    stage.innerHTML =
      `<div class="full all fades">${backdrop(place, room)}${put(keeper, [-56, -146, 88, 150], large, one, desk + 1, "one")}${backdrop(place, counter)}` +
      `<div class="part card">${put(cardOf(value, Math.floor((value - 1) / 10)), CARD_VIEW, k, cx, cy)}${times(count, (index) => put(inked(index), [-20, -20, 40, 40], k, ...spot(index), index < count - fresh ? "" : `fresh f${index - count + fresh}`))}</div>` +
      put(stamper, [-20, -46, 40, 50], k * 1.25, ...pencil, "stamper") +
      (honoured
        ? `<div class="full dark"></div>${put("", [-90, -100, 180, 200], k * 1.15, cx, cy, "beam")}<div class="part frame">${put(line("M-50 -230V-78M50 -230V-78", INK, 4) + box(-66, -82, 132, 164, 4, GOLD, 'stroke-width="5"') + box(-52, -68, 104, 136, 2, "#7c2f4d", 'stroke-width="4"') + `<svg x="-52" y="-68" width="104" height="136" viewBox="-52 -68 104 136">${at(0, 72, hero("#3a86ff", { mouth: "grin", eyes: "happy", hat: path("M-15 4V-15L-7 -6L0 -18L7 -6L15 -15V4Z", GOLD, 'stroke-width="4"'), arms: arms([-24, -30], [24, -30]) }), 0, 1.12)}</svg>` + box(-30, 72, 60, 20, 3, GOLD, 'stroke-width="4"') + text(`${value} × 1`, 0, 87, 15, INK, 'text-anchor="middle"'), [-70, -232, 140, 330], k * (upright ? 0.92 : 1.02), cx, cy + (upright ? -4 : 1))}</div>`
        : "") +
      `<div class="part visitor" style="${laid(guest, ground)}"><div class="part feet">${put(visitor(), [-50, -132, 100, 136], size, 0, 0)}</div></div>` +
      times(honoured || count > 9 ? 14 : 0, (index) => put(box(-5, -8, 10, 16, 1, [RED, BLUE, GOLD, GREEN, PINK][index % 5], 'stroke-width="2"'), [-10, -10, 20, 20], 0.16, cx + ((index % 7) - 3) * 9, cy - 20, `scrap c${index}`)) +
      `</div><div class="part" style="${laid(...said)}">${says(lines, wide, ...(upright ? [90, 176] : [34]))}</div>`;

    const hop = (part, duration, times = 1) => move(find(part), Array.from({ length: times * 2 + 1 }, (_, index) => ({ transform: index % 2 ? `translateY(${-size * 13 * u}px) rotate(${index % 4 === 1 ? 5 : -5}deg)` : "none" })), { duration });
    // One stamp after the other, on its place in the card.
    const stamps = (from) => {
      for (let index = 0; index < fresh; index += 1) {
        const [x, y] = spot(count - fresh + index);
        const [dx, dy] = [(x - pencil[0]) * u, (y + 2 - pencil[1]) * u];
        const away = index < fresh - 1 ? `translate(${dx + 6 * u}px, ${dy - 14 * u}px)` : "none";
        soon(from + index * APART, () => move(find(".stamper"), [{ transform: index ? `translate(${dx - 8 * u}px, ${dy - 14 * u}px)` : "none" }, { transform: `translate(${dx}px, ${dy - 12 * u}px) scale(1.2)`, offset: 0.4 }, { transform: `translate(${dx}px, ${dy}px)`, offset: 0.55 }, { transform: `translate(${dx}px, ${dy}px)`, offset: 0.7 }, { transform: away }], { duration: APART }));
        soon(from + index * APART + APART * 0.55, () => {
          sound("thumps", 0.9);
          move(find(`.f${index}`), [{ opacity: 1 }, { opacity: 1 }], { duration: 10 });
          move(find(".card"), [{ transform: "none" }, { transform: `translateY(${0.9 * u}px) rotate(.5deg)`, offset: 0.3 }, { transform: "none" }], { duration: 160 });
        });
      }
    };
    const speaks = (after) => {
      move(find(".says"), [{ opacity: 0, transform: "scale(.2)" }, { opacity: 1, transform: "scale(1.1)", offset: 0.6 }, { opacity: 1, transform: "none" }], { duration: 250, delay: after });
      move(find(".one"), [{ transform: "none" }, { transform: `translateY(${-1.6 * u}px)`, offset: 0.4 }, { transform: "none" }], { duration: 260, delay: after });
    };
    const laughs = (after) => still || later(after, () => sound("crowd-laugh.mp3", 0.8));
    const rains = () => {
      for (let index = 0; index < 14; index += 1) move(find(`.c${index}`), [{ opacity: 1, transform: "none" }, { opacity: 1, transform: `translate(${((index % 5) - 2) * 3 * u}px, ${(24 + (index % 4) * 7) * u}px) rotate(${index * 70}deg)`, offset: 0.9 }, { opacity: 0, transform: `translate(${((index % 5) - 2) * 3 * u}px, ${(28 + (index % 4) * 7) * u}px) rotate(${index * 80}deg)` }], { duration: 1500 + (index % 4) * 200, easing: "ease-in" });
    };

    move(find(".visitor"), [{ transform: `translateX(${-(guest + 22) * u}px)` }, { transform: "none" }], { duration: 650, delay: 200, easing: "ease-out" });
    hop(".feet", 850, 4);
    later(150, () => sound("enters", 0.5));
    if (!usual) stamps(LAST_STAMP - (fresh - 1) * APART);
    if (honoured)
      soon(DIMS, () => {
        sound("drums", 0.7);
        move(find(".dark"), [{ opacity: 0 }, { opacity: 0.72 }], { duration: 200 });
      });
    return () => {
      if (honoured) {
        move(find(".beam"), [{ opacity: 1 }, { opacity: 1 }], { duration: 10 });
        move(find(".frame"), [{ opacity: 1, transform: `translateY(${-90 * u}px)` }, { opacity: 1, transform: `translateY(${2 * u}px)`, offset: 0.75 }, { opacity: 1, transform: "none" }], { duration: 420, easing: "ease-out" });
        sound("honours", 0.8);
        soon(350, rains);
        speaks(900);
        laughs(1350);
        soon(1300, () => hop(".feet", 500, 2));
        return;
      }
      speaks(0);
      if (usual) {
        // It doesn't wait for an answer.
        stamps(850);
        laughs(1000 + fresh * APART);
        return;
      }
      sound("register", 0.7);
      if (count > 9) rains();
      laughs(500);
    };
  },
};
