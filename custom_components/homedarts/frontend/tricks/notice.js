/*
 * A dart that fell out of the board has had enough: it packs its suitcase and leaves. The second time it takes the
 * lamp, so it gets dark, and the third time it takes the board.
 */

import { dies, Sheet } from "./noises.js";
import { arms, at, board, box, BROWN, circle, CREAM, GOLD, GREY, INK, line, oval, path, PLAIN, RED, SKY, text, times, WHITE } from "./parts.js";
import { drawing, layer, laid } from "./scene-parts.js";
import { backdrop, flies, hops, journey, settles } from "./scene-ways.js";
import { says } from "./scene-words.js";

const LEATHER = "#c9803f";
const lid = path("M-44 0V-20Q-44 -28 -36 -28H36Q44 -28 44 -20V0Z", LEATHER) + line("M-24 -27V-1M24 -27V-1", "#8a5327", 5);
const bottom = path("M-44 0H44V24Q44 32 36 32H-36Q-44 32 -44 24Z", LEATHER) + line("M-24 1V31M24 1V31", "#8a5327", 5) + box(-7, -5, 14, 12, 3, GOLD, 'stroke-width="3"') + circle(-32, 18, 7, RED, 'stroke-width="2.5"') + box(29, 10, 12, 9, 2, SKY, 'stroke-width="2.5"');
// What goes with it: a spare flight, a toothbrush and its bear.
const THINGS = [
  path("M0 14C-22 8 -20 -12 -13 -15Q-5 -12 0 -4Q5 -12 13 -15C20 -12 22 8 0 14Z", "#3a86ff"),
  line("M-20 0H14", INK, 9) + line("M-20 0H14", "#2ec4b6", 5) + box(8, -11, 14, 10, 2, WHITE, 'stroke-width="3"'),
  circle(-9, -13, 5, BROWN) + circle(9, -13, 5, BROWN) + circle(0, -5, 12, BROWN) + oval(0, 12, 11, 9, BROWN) + circle(-4, -7, 1.8, INK, PLAIN) + circle(4, -7, 1.8, INK, PLAIN) + oval(0, -1, 4, 3, CREAM, 'stroke-width="2"'),
];
const lamp = line("M0 -60V-14", INK, 3) + path("M-24 8Q-20 -16 0 -16T24 8Z", GOLD) + circle(0, 11, 6, "#fff6c8", 'stroke-width="3"');
const door = box(-34, -92, 68, 152, 3, "#5d3a21") + box(-26, -84, 52, 144, 2, "#101626");
const doorleaf = `<g class="leaf">${box(-26, -84, 52, 144, 2, "#b0713b")}${box(-17, -74, 34, 48, 2, "#9a5f2e", 'stroke-width="3"')}${box(-17, -14, 34, 60, 2, "#9a5f2e", 'stroke-width="3"')}${circle(17, -20, 4, GOLD, 'stroke-width="2.5"')}</g>`;
const OPEN = "translate(-46%, -52%) rotate(-100deg)";
const AJAR = "scaleX(.16)";

export const notice = {
  name: "notice",
  suits: () => true,
  words: {
    notice_letter: ["NOTICE", "KÜNDIGUNG", "RENUNCIA", "DÉMISSION", "ONTSLAG", "REZYGNACJA"],
    notice_1: ["I quit.", "Ich kündige.", "Lo dejo.", "Je démissionne.", "Ik stop ermee.", "Odchodzę."],
    notice_2: ["This time|I mean it.", "Diesmal|wirklich.", "Esta vez|va en serio.", "Cette fois,|c’est sérieux.", "Deze keer|echt.", "Tym razem|na serio."],
    notice_3: ["Without me, there|are only two of you.", "Ohne mich seid ihr|nur noch zu zweit.", "Sin mí, solo|quedáis dos.", "Sans moi, vous|n’êtes plus que deux.", "Zonder mij zijn|jullie met z’n tweeën.", "Beze mnie|zostanie was dwoje."],
  },
  ms: 6900,
  punch: 3900,
  noises: {
    plop: () => new Sheet(0.5, 221).tone(0, 0.12, 520, 190, 0.9).tone(0.17, 0.09, 430, 240, 0.4).tone(0.3, 0.07, 390, 260, 0.2).hiss(0, 0.05, () => 1400, dies(0.7)),
    packs: () => new Sheet(0.16, 223).tone(0, 0.13, 260, 400, 0.7).hiss(0, 0.1, () => 900, dies(0.5)),
    clasps: () => new Sheet(0.3, 225).hiss(0, 0.03, () => 3600, dies(1.2)).tone(0, 0.05, 900, 700, 0.5).hiss(0.14, 0.03, () => 4200, dies(1.2)).tone(0.14, 0.05, 1050, 800, 0.5),
    bang_shut: () => new Sheet(0.9, 227).tone(0, 0.5, 120, 44, 1.2).hiss(0, 0.12, () => 420, dies(1.6)).hiss(0.05, 0.5, () => 1500, dies(0.14)).tone(0.12, 0.3, 320, 300, 0.12),
  },
  css: `
    .notice .room { background: #e8c9a0; }
    .notice .lit { background: radial-gradient(circle at 50% 0, rgba(255, 244, 196, .75), rgba(255, 244, 196, 0) 62%); }
    .notice .dark { background: #070a14; opacity: 0; }
    .notice .leaf { transform-origin: -26px 0; transform: ${AJAR}; }
    .notice .lid { transform-origin: 50% 100%; }
    .notice .walks, .notice .case { left: 0; top: 0; }
    .notice .thing { left: 0; top: 0; opacity: 0; }
    .notice .letter { transform-origin: 50% 0; opacity: 0; }
    .notice .says { transform-origin: 28% 100%; }
    .notice .peeps { opacity: 0; }
  `,
  play(place, fact, { t, round }) {
    const { stage, width, height, upright, u, still, hero, find, later, soon, move, sound } = place;
    const floor = height * (upright ? 0.8 : 0.9);
    const size = upright ? 40 : 30;
    const tall = (size * 128) / 88;
    const target = upright ? 58 : 38;
    const hangs = { x: upright ? 6 : width * 0.13, y: upright ? height * 0.17 : 6 };
    const exit = { x: width - (upright ? 34 : 32), tall: upright ? 74 : 62 };
    const bag = upright ? 34 : 27;
    const word = t("scene_notice_letter");
    const lines = t(`scene_notice_${round}`).split("|");
    const stripes = times(12, (index) => box((index * width) / 12, 0, width / 24, floor, 0, "#e0bb8a", PLAIN));
    // Out of the board, onto the floor, and up again.
    const stuck = { x: hangs.x + target * 0.5 - size * 0.5, y: hangs.y + target * 0.5 - tall * 0.97, r: 0 };
    const down = { x: hangs.x + target * (upright ? 0.35 : 0.86) - size * 0.2, y: floor - tall * 0.62, r: 92 };
    const up = { x: upright ? 12 : width * 0.37, y: floor - tall * 0.985, r: 0 };
    const packing = { x: up.x + size * (upright ? 0.82 : 0.95), y: floor - (bag * 66) / 96 };
    const through = { x: exit.x + 6, y: up.y, r: 0 };
    stage.innerHTML =
      `<div class="full room"></div>${backdrop(place, stripes + box(0, floor, width, height - floor, 0, "#9c6a3f", PLAIN) + box(0, floor - 2.4, width, 2.4, 0, WHITE, PLAIN) + line(`M0 ${floor + 5}H${width}M0 ${floor + 12}H${width}`, "#87582f", 0.5), "fades")}<div class="full lit"></div>` +
      layer(drawing(lamp, [-30, -62, 60, 82]), { width: 20, height: 27.3, name: "lamp fades", more: laid(width * 0.5 - 10, -3) }) +
      layer(drawing(door + doorleaf, [-36, -94, 72, 156]), { width: (exit.tall * 72) / 156, height: exit.tall, name: "door fades", more: laid(exit.x, floor - exit.tall) }) +
      `<div class="part hangs" style="${laid(hangs.x, hangs.y)}">${layer(drawing(board(60, { mouth: round > 2 ? "oh" : "wave", look: [0.4, 1] }), [-64, -64, 128, 128]), { width: target, name: "fades" })}` +
      `${layer(drawing(path("M-40 -30H40V34H-40Z", WHITE) + circle(0, -26, 4.5, RED, 'stroke-width="2.5"') + text(word, 0, -4, Math.min(17, 100 / word.length).toFixed(1), INK, 'text-anchor="middle"') + line("M-28 8H28M-28 17H12", GREY, 3) + line("M8 27Q14 18 18 26T30 24", "#3a86ff", 3), [-44, -34, 88, 72]), { width: target * 0.62, height: target * 0.51, name: "letter", more: laid(target * 0.2, target * 0.5) })}</div>` +
      `<div class="part case">${layer(drawing(bottom, [-48, -8, 96, 44]), { width: bag, height: (bag * 44) / 96, more: laid(0, (bag * 24) / 96) })}${layer(drawing(lid, [-48, -32, 96, 36]), { width: bag, height: (bag * 36) / 96, name: "lid", more: laid(0, 0) })}</div>` +
      THINGS.map((thing) => `<div class="part thing">${layer(drawing(thing, [-26, -26, 52, 52]), { width: bag * 0.42 })}</div>`).join("") +
      `<div class="part walks">${layer(drawing(hero(RED, { mouth: "flat", look: [1, 0], arms: arms([-24, -26], [26, -30]) }), [-44, -124, 88, 128]), { width: size, height: tall })}</div>` +
      '<div class="full dark"></div>' +
      layer(drawing([-1, 1].map((side) => at(side * 15, 0, oval(0, 0, 10, 12, WHITE, PLAIN) + circle(3, 1, 5, INK, PLAIN))).join(""), [-30, -16, 60, 32]), { width: 15, height: 8, name: "peeps", more: laid(hangs.x + target * 0.5 - 7.5, hangs.y + target * 0.38) }) +
      `<div class="part" style="${laid(up.x + size * 0.55 - (upright ? 19 : 11.5), up.y - (upright ? 34 : 19))}">${says(lines, upright ? 70 : 43, -70)}</div>`;
    const person = find(".walks");
    move(person, ...journey(u, stuck, [[420, [{ ...stuck, r: 7 }, { ...stuck, r: -5 }, { ...stuck, r: 9 }]], [420, flies(stuck, down, 3, 6)], [180, settles(down)], [260, [down]], [420, flies(down, up, 7, 6)]]));
    later(840, () => sound("plop", 0.7));
    const suitcase = find(".case");
    const arrives = { x: -bag * 1.3, y: packing.y };
    move(suitcase, ...journey(u, arrives, [[1600, [arrives]], [420, [{ ...packing, x: packing.x + 2 }, packing]]]));
    const top = find(".lid");
    move(top, [{ transform: "none" }, { transform: OPEN }], { duration: 220, delay: 2020, easing: "ease-out" });
    stage.querySelectorAll(".thing").forEach((thing, index) => {
      const [from, into] = [{ x: up.x + size * 0.5, y: up.y + tall * 0.3, r: -40 }, { x: packing.x + bag * (0.12 + index * 0.24), y: packing.y + 1, r: 200 }];
      const delay = 2160 + index * 230;
      move(thing, ...(([frames, { duration }]) => [frames, { duration, delay, fill: "forwards" }])(journey(u, from, [[340, flies(from, into, 14, 6)], [30, [{ ...into, clear: 0 }]]])));
      later(delay + 300, () => sound("packs", 0.5));
    });
    soon(3060, () => move(top, [{ transform: OPEN }, { transform: "none" }], { duration: 150, easing: "ease-in" }));
    later(3190, () => sound("clasps", 0.6));
    const bubble = find(".says");
    move(bubble, [{ opacity: 0, transform: "scale(.2)" }, { opacity: 1, transform: "scale(1.06)", offset: 0.7 }, { opacity: 1, transform: "none" }], { duration: 260, delay: 3240 });
    move(find(".letter"), [{ opacity: 0, transform: "scale(1.7) rotate(14deg)" }, { opacity: 1, transform: "rotate(-4deg)" }], { duration: 180, delay: 3480 });
    return () => {
      if (still) return;
      // The last time it has more to say.
      const [waits, leaves] = [round > 2 ? 1400 : 900, 900];
      // Whoever goes along hops as it does, from one place to another, and is gone behind the door.
      const goesAlong = (from, to, high, before = [[waits, [from]]]) => journey(u, { x: 0, y: 0, ...from }, [...before, [leaves, hops({ r: 0, ...from }, { r: 0, ...to }, 5, high)], [80, [{ ...to, clear: 0 }]]]);
      move(person, ...goesAlong(up, through, 4));
      move(suitcase, ...goesAlong(packing, { x: through.x + size * 0.5, y: packing.y }, 3));
      move(bubble, [{ opacity: 1 }, { opacity: 0 }], { duration: 160, delay: waits - 60 });
      const out = waits + leaves + 100;
      move(find(".leaf"), [{ transform: AJAR }, { transform: "none" }], { duration: 130, delay: out, easing: "ease-in" });
      later(out + 110, () => sound("bang_shut", 0.8));
      move(find(".door"), [0, 3, -2, 0].map((share) => ({ transform: `translateX(${share}%)` })), { duration: 200, delay: out + 120 });
      const stays = { x: 0, y: 0, r: 0 };
      if (round === 2) {
        const taken = { x: 0, y: 12, r: 12 };
        move(find(".lamp"), ...goesAlong(taken, { x: exit.x - width * 0.5 + 12, y: floor - tall, r: 12 }, 3, [[waits - 200, [stays]], [200, [taken]]]));
        move(find(".dark"), [{ opacity: 0 }, { opacity: 0.93 }], { duration: 60, delay: out + 120 });
        const blinks = [["none", 0.1], ["none", 0.6], ["scaleY(.1)", 0.7], ["none", 0.8], ["none", 1]];
        move(find(".peeps"), [{ opacity: 0, offset: 0 }, ...blinks.map(([transform, offset]) => ({ opacity: 1, transform, offset }))], { duration: 480, delay: out + 130 });
      } else if (round === 3) {
        const taken = { x: up.x + size * 0.2 - hangs.x, y: up.y - target * 0.5 - hangs.y, r: 0 };
        move(find(".hangs"), ...goesAlong(taken, { x: exit.x - 4 - hangs.x, y: taken.y }, 4, [[waits - 380, [stays]], [380, flies(stays, taken, 6, 5)]]));
      }
      later(out + 260, () => sound(round === 2 ? "crowd-laugh.mp3" : "crowd-groan.mp3", 0.55));
    };
  },
};
