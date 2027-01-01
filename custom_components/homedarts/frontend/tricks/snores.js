/*
 * A whole round without much of a score: the board has fallen asleep. Whoever throws next tiptoes in, until the floor
 * creaks, and one eye opens. The second time an alarm clock is to wake it, and the third time there is nothing to be
 * done but to lie down as well.
 */

import { dies, Sheet } from "./noises.js";
import { arms, at, BLUE, board, box, BROWN, circle, GOLD, INK, line, path, PLAIN, RED, text, times, WHITE } from "./parts.js";
import { laid, put } from "./scene-parts.js";
import { backdrop } from "./scene-ways.js";
import { says } from "./scene-words.js";

// How long it breathes in and out, when the floor creaks, and when something comes of it.
const BREATH = 1700;
const CREAKS = 2350;
const NOTICES = 3000;

const BOARD_VIEW = [-72, -108, 144, 172];
const cap = path("M-46 -34Q-44 -84 4 -86Q52 -84 66 -40Q50 -58 38 -58Q44 -48 44 -34Q0 -52 -46 -34Z", BLUE, 'stroke-width="4"') + path("M-50 -32Q0 -56 50 -32L47 -22Q0 -44 -47 -22Z", WHITE, 'stroke-width="4"') + circle(66, -36, 9, WHITE, 'stroke-width="4"');
const asleep = board(60, { eyes: "shut", mouth: "oh" }) + cap;
// One eye, which looks to its left.
const blinks = circle(0, 0, 25, "#f3e6c4", 'stroke-width="3"') + at(0, -5, circle(-10, -1, 10, WHITE, 'stroke-width="2.5"') + circle(-14, 1, 4.5, INK, PLAIN) + line("M-22 -14Q-12 -20 -2 -14", INK, 3.5) + line("M4 0Q10 6 17 0", INK, 3.5) + line("M-7 15H7", INK, 3.5));
const pillow = path("M-52 0Q-60 -34 -46 -38Q0 -46 46 -38Q60 -34 52 0Q0 8 -52 0Z", WHITE, 'stroke-width="5"');
const quilt = (wide) => path(`M0 0V-34Q${wide * 0.12} -52 ${wide * 0.3} -44T${wide * 0.62} -46T${wide} -36V0Z`, "#c65b7c", 'stroke-width="5"') + path(`M2 -30Q${wide * 0.12} -48 ${wide * 0.3} -40T${wide * 0.62} -42T${wide - 2} -32V-20Q${wide * 0.8} -32 ${wide * 0.62} -30T${wide * 0.3} -28T2 -18Z`, "#f4c6d3", 'stroke-width="3"') + times(Math.floor(wide / 34), (index) => circle(20 + index * 34, -9, 4, "#f4c6d3", PLAIN));
const drawer = box(-24, -44, 48, 44, 3, BROWN, 'stroke-width="5"') + box(-17, -36, 34, 14, 2, "#a9683c", 'stroke-width="3.5"') + circle(0, -29, 3, GOLD, 'stroke-width="2.5"');
const clock = line("M-13 0L-9 -8M13 0L9 -8", INK, 6) + circle(-13, -42, 8, GOLD, 'stroke-width="4"') + circle(13, -42, 8, GOLD, 'stroke-width="4"') + circle(0, -23, 19, RED, 'stroke-width="4.5"') + circle(0, -23, 13, WHITE, 'stroke-width="3"') + line("M0 -23V-32M0 -23L7 -19", INK, 3.5);
const mallet = line("M0 6V-62", INK, 12) + line("M0 4V-62", "#d9a066", 5) + box(-26, -86, 52, 28, 6, "#b98b5a", 'stroke-width="5"') + line("M-14 -84V-60M14 -84V-60", BROWN, 4);
const bedLamp = path("M-9 0H9L5 -6V-22H-5V-6Z", GOLD, 'stroke-width="4"') + path("M-22 -22L-12 -48H12L22 -22Z", "#ffe59a", 'stroke-width="4.5"');
const sleepy = path("M-15 2Q-14 -20 4 -22Q22 -22 28 -2Q18 -12 12 -8L14 2Z", BLUE, 'stroke-width="3.5"') + line("M-15 1H15", WHITE, 5) + circle(28, 0, 5, WHITE, 'stroke-width="3"');
const slippers = [0, 34].map((x) => at(x, 0, path("M-14 0Q-18 -14 -4 -14Q14 -13 16 0Z", RED, 'stroke-width="4"') + circle(-5, -15, 5, WHITE, 'stroke-width="3"'))).join("");
const hanger = (lines) =>
  line("M-66 -46L0 -86L66 -46", INK, 5) + box(-104, -50, 208, 92, 9, GOLD, 'stroke-width="6"') + box(-95, -41, 190, 74, 5, "none", 'stroke-width="3"') +
  lines.map((one, index) => text(one, 0, -9 + index * 32, Math.min(31, 330 / Math.max(...lines.map((words) => words.length))).toFixed(1), INK, 'text-anchor="middle"')).join("");

export const snores = {
  name: "snores",
  suits: () => true,
  words: {
    snores_1: ["Please do|not wake.", "Bitte nicht|wecken.", "No despertar,|por favor.", "Ne pas|réveiller.", "Niet wakker|maken.", "Proszę|nie budzić."],
    snores_2: ["Not today.", "Heute nicht.", "Hoy no.", "Pas aujourd’hui.", "Vandaag niet.", "Nie dziś."],
    snores_3: ["Good night.", "Gute Nacht.", "Buenas noches.", "Bonne nuit.", "Welterusten.", "Dobranoc."],
  },
  ms: 6500,
  punch: NOTICES,
  noises: {
    // In with a saw, and out with a whistle.
    saws: () => {
      const sheet = new Sheet(1.7, 601);
      const rattle = (turned) => Math.max(0, Math.sin(turned)) ** 3 - 0.2;
      return sheet.tone(0, 0.8, 38, 52, 0.9, { fall: 0.15, shape: rattle }).hiss(0, 0.8, (gone) => 260 + 240 * gone, (gone) => 0.9 * Math.sin(Math.PI * gone), 3).hiss(0.95, 0.7, (gone) => 1100 - 500 * gone, (gone) => 0.3 * Math.sin(Math.PI * gone), 12);
    },
    pipes: () => new Sheet(1.2, 607).tone(0, 0.5, 170, 230, 0.4, { fall: 0.2, shape: (turned) => Math.max(0, Math.sin(turned)) ** 3 - 0.2 }).tone(0.6, 0.55, 1300, 820, 0.35, { fall: 0.7 }),
    sneaks: () => new Sheet(0.12, 613).tone(0, 0.05, 330, 260, 0.5).hiss(0, 0.02, () => 1400, dies(0.4)),
    plank: () => {
      const sheet = new Sheet(0.7, 617);
      for (let start = 0; start < 0.55; start += sheet.chance(0.008, 0.02)) sheet.hiss(start, 0.02, () => 420 + 700 * start, dies(1), 9);
      return sheet;
    },
    snorts: () => new Sheet(0.4, 619).tone(0, 0.3, 60, 44, 1, { fall: 0.6, shape: (turned) => Math.max(0, Math.sin(turned)) ** 3 - 0.2 }).hiss(0, 0.3, () => 380, dies(0.8), 3),
    hangs: () => new Sheet(0.3, 631).tone(0, 0.1, 260, 150, 0.9).hiss(0, 0.03, () => 1200, dies(0.8)).tone(0.13, 0.06, 240, 160, 0.4),
    wakes: () => {
      const sheet = new Sheet(0.75, 641);
      for (let index = 0; index < 17; index += 1) sheet.tone(index * 0.042, 0.06, index % 2 ? 2350 : 1980, index % 2 ? 2350 : 1980, 0.6, { fall: 1.5 });
      return sheet;
    },
    squashes: () => new Sheet(0.7, 643).tone(0, 0.2, 120, 50, 1).hiss(0, 0.05, () => 900, dies(1.2)).cracks(0, 0.2, 14, 0.8).tone(0.08, 0.6, 1980, 700, 0.3, { fall: 2 }),
    yawns: () => new Sheet(1, 647).tone(0, 0.95, 300, 170, 0.6, { fall: 0.5, shape: (turned) => Math.sin(turned) + 0.4 * Math.sin(2 * turned) }).hiss(0, 0.9, (gone) => 700 - 300 * gone, (gone) => 0.3 * Math.sin(Math.PI * gone)),
  },
  css: `
    .snores .open, .snores .hanger, .snores .says, .snores .z, .snores .mallet, .snores .sleeper, .snores .dim { opacity: 0; }
    .snores .breath, .snores .feet { transform-origin: 50% 90%; }
    .snores .clock { transform-origin: 50% 96%; }
    .snores .hanger { transform-origin: 50% 0; }
    .snores .dim { background: #0c1030; }
    .snores .z { color: #cfe0ff; text-shadow: 0 0 calc(var(--u) * .6) ${INK}; line-height: 1; }
  `,
  play(place, fact, { t, round }) {
    const { stage, width, height, upright, u, still, hero, find, later, soon, move, sound } = place;
    const [woken, joins] = [round === 2, round > 2];
    const inBed = round > 1;
    const floor = upright ? height * (inBed ? 0.62 : 0.8) : height - 11;
    const size = upright ? 0.46 : 0.36;
    const small = (what, x, y, scale) => at(x, y, `<g stroke="${INK}">${what}</g>`, 0, scale);
    // Where the bed begins, with the board in it; without one it hangs on the wall.
    const bed = upright ? 27 : width * 0.36;
    const bedK = upright ? 0.36 : 0.32;
    const [bx, by, bk] = inBed ? [bed + (upright ? 22 : 24), floor - 74 * bedK, upright ? 0.34 : 0.28] : upright ? [61, height * 0.35, 0.49] : [width * 0.56, 41, 0.38];
    const guest = upright ? [16, floor + (inBed ? 44 : 24)] : [inBed ? 13 : bx - 52, floor + 5];
    const stands = [upright ? 13 : bed - 11, floor + 1];
    const moon = [upright ? 80 : 16, upright ? height * 0.17 : 22];
    const room =
      box(-1, -1, width + 2, height + 2, 0, "#46548f", PLAIN) + times(24, (index) => circle(((index * 37) % 96) * 0.01 * width + 3, ((index * 23) % 92) * 0.01 * floor + 3, 0.7, "#5b6aa8", PLAIN)) +
      (upright || inBed ? small(box(-34, -40, 68, 80, 3, WHITE, 'stroke-width="5"') + box(-27, -33, 54, 66, 1, "#1d2550", 'stroke-width="4"') + circle(8, -8, 13, "#ffeeb0", PLAIN) + circle(14, -12, 11, "#1d2550", PLAIN) + line("M0 -33V33M-27 0H27", WHITE, 5), ...moon, 0.34) : "") +
      box(-1, floor, width + 2, height - floor + 2, 0, "#7b5138", PLAIN) + times(4, (index) => line(`M0 ${floor + 4 + index * (upright ? 12 : 3.4)}H${width}`, "#6a4430", 0.6)) + line(`M-1 ${floor}H${width + 1}`, INK, 1) +
      (inBed ? small(drawer, ...stands, bedK) + small(box(-6, -128, 12, 128, 3, BROWN, 'stroke-width="5"') + box(0, -62, (width - bed - 4) / bedK, 50, 3, "#a9683c", 'stroke-width="5"') + line("M8 -12V0", INK, 10) + at(74, -60, pillow), bed, floor + 1, bedK) : "") +
      (upright ? small(slippers, 74, floor + 26, 0.36) : "");
    const wide = (width - bed - 6) / bedK - 40;
    const lines = t(`scene_snores_${round}`).split("|");
    const broad = upright ? 56 : 44;
    stage.innerHTML =
      `<div class="full all fades">${backdrop(place, room)}` +
      put(asleep, BOARD_VIEW, bk, bx, by, "breath") + put(blinks, [-28, -28, 56, 56], bk, bx, by, "open") +
      (joins ? put(hero("#3a86ff", { eyes: "shut", mouth: "oh", hat: sleepy }), [-50, -132, 100, 136], size, upright ? 76 : bx + 38, floor - 18 * bedK, "sleeper") : "") +
      (inBed ? put(quilt(wide), [-4, -56, wide + 8, 62], bedK, bed + 40 * bedK, floor - 14 * bedK, "quilt") + put(joins ? bedLamp : clock, [-26, -54, 52, 58], bedK, stands[0], stands[1] - 44 * bedK, "clock") : "") +
      (woken ? put(mallet, [-30, -90, 60, 100], bedK, bed + 14 * bedK, floor - 60 * bedK, "mallet") : "") +
      (inBed ? "" : put(hanger(lines), [-110, -90, 220, 138], upright ? 0.32 : 0.22, bx, by + (upright ? 44 : 30), "hanger")) +
      `<div class="part visitor" style="${laid(...guest)}"><div class="part feet">${put(hero("#3a86ff", { mouth: "flat", look: [1, -0.4], arms: arms([-26, -52], [26, -52]) }), [-50, -132, 100, 136], size, 0, 0)}</div></div>` +
      (joins ? '<div class="full dim"></div>' : "") +
      times(3, (index) => `<div class="part z z${index}" style="${laid(bx + 58 * bk, by - 78 * bk)}font-size:calc(var(--u) * ${(5 + index * 2.4) * (upright ? 1.2 : 1)})">Z</div>`) +
      `</div>${inBed ? `<div class="part" style="${laid(bx - (upright ? 30 : 8), by - 88 * bk - broad * 0.48)}">${says(lines, broad, upright ? -30 : -60)}</div>` : ""}`;

    // In and out, with what rises from it; `from` one breath to the last.
    const breathes = (after, count) => {
      soon(after, () => {
        move(find(".breath"), [{ transform: "none", easing: "ease-in-out" }, { transform: "scale(1.045, 1.07)", offset: 0.47, easing: "ease-in" }, { transform: "scale(.99, .98)", offset: 0.8 }, { transform: "none" }], { duration: BREATH, iterations: count });
        for (let index = 0; index < 3; index += 1) move(find(`.z${index}`), [{ opacity: 0, transform: "scale(.3)" }, { opacity: 1, transform: `translate(${(3 + index * 4) * u}px, ${-(1 + index * 2) * u}px)`, offset: 0.3 }, { opacity: 0, transform: `translate(${(9 + index * 7) * u}px, ${-(6 + index * 4) * u}px) rotate(14deg)` }], { duration: BREATH - index * 260, delay: index * 260 });
      });
      for (let index = 0; index < count; index += 1) later(after + index * BREATH, () => sound("saws", 0.75));
    };
    // On its toes, with a long wait before every step.
    const sneaks = (from, begins, steps, each) => {
      const places = Array.from({ length: steps + 1 }, (_, index) => ({ transform: `translateX(${from * (1 - index / steps) * u}px)`, easing: "cubic-bezier(.7,0,.3,1)" }));
      move(find(".visitor"), places, { duration: steps * each, delay: begins });
      move(find(".feet"), Array.from({ length: steps * 2 + 1 }, (_, index) => ({ transform: index % 2 ? `translateY(${-size * 17 * u}px) rotate(${index % 4 === 1 ? 8 : -8}deg)` : "none" })), { duration: steps * each, delay: begins });
      for (let step = 1; step <= steps; step += 1) later(begins + step * each - 60, () => sound("sneaks", 0.5));
    };
    const speaks = (after) => {
      move(find(".says"), [{ opacity: 0, transform: "scale(.2)" }, { opacity: 1, transform: "scale(1.1)", offset: 0.6 }, { opacity: 1, transform: "none" }], { duration: 250, delay: after });
      laughs(after + 450);
    };
    const laughs = (after) => still || later(after, () => sound("crowd-laugh.mp3", 0.7));
    const shows = (part, on = 1) => move(find(part), [{ opacity: on }, { opacity: on }], { duration: 10 });
    const outside = -guest[0] - 22;

    breathes(100, 1);
    if (!inBed) {
      sneaks(outside, 200, 4, 500);
      soon(BREATH + 100, () => move(find(".breath"), [{ transform: "none" }, { transform: "scale(1.045, 1.07)" }], { duration: 500, easing: "ease-out" }));
      soon(CREAKS, () => {
        sound("plank", 0.9);
        move(find(".visitor"), [0, 1, -1, 1, 0].map((by) => ({ transform: `translateX(${by * 0.5 * u}px)` })), { duration: 260 });
        move(find(".breath"), [{ transform: "scale(1.045, 1.07)" }, { transform: "scale(.96) rotate(-3deg)", offset: 0.3 }, { transform: "none" }], { duration: 300, delay: 260 });
        later(260, () => sound("snorts", 0.8));
      });
    } else if (woken) {
      sneaks(outside, 200, 3, 420);
      move(find(".clock"), [{ transform: `translate(${(outside + guest[0] - stands[0]) * 0.6 * u}px, ${-4 * u}px)` }, { transform: `translate(${-9 * u}px, ${-5 * u}px)`, offset: 0.75 }, { transform: "none" }], { duration: 1500, delay: 200 });
      later(1690, () => sound("sneaks", 0.8));
      breathes(100 + BREATH, 1);
    } else {
      sneaks(outside, 200, 3, 380);
      later(1450, () => sound("yawns", 0.7));
      soon(1450, () => move(find(".feet"), [{ transform: "none" }, { transform: "scale(.94, 1.12) rotate(-5deg)", offset: 0.45 }, { transform: "scale(1.04, .95)", offset: 0.85 }, { transform: "none" }], { duration: 850 }));
      soon(2350, () => {
        const [x, y] = [(upright ? 76 : bx + 38) - guest[0], floor - 18 * bedK - guest[1]];
        move(find(".visitor"), [{ transform: "none" }, { transform: `translate(${x * 0.5 * u}px, ${(y - 26) * u}px) rotate(18deg)`, offset: 0.55 }, { transform: `translate(${x * u}px, ${y * u}px)` }], { duration: 380 });
      });
      soon(2720, () => {
        shows(".visitor", 0);
        shows(".sleeper");
        sound("hangs", 0.6);
        move(find(".quilt"), [{ transform: "scale(1, .82)" }, { transform: "scale(1, 1.06)", offset: 0.5 }, { transform: "none" }], { duration: 240 });
      });
    }
    return () => {
      if (joins) {
        sound("sneaks");
        move(find(".dim"), [{ opacity: 0.6 }, { opacity: 0.6 }], { duration: 10 });
        speaks(500);
        breathes(1150, 1);
        later(1150 + 850, () => sound("pipes", 0.6));
        return;
      }
      if (woken) {
        sound("wakes", 0.7);
        move(find(".clock"), Array.from({ length: 13 }, (_, index) => ({ transform: index % 2 ? `translateY(${-0.8 * u}px) rotate(${index % 4 === 1 ? 7 : -7}deg)` : "none" })), { duration: 640 });
        move(find(".feet"), [{ transform: "none" }, { transform: `translateY(${-size * 20 * u}px)`, offset: 0.4 }, { transform: "none" }], { duration: 300, delay: 700 });
        move(find(".mallet"), [{ opacity: 1, transform: "rotate(70deg)" }, { opacity: 1, transform: "rotate(84deg)", offset: 0.45 }, { opacity: 1, transform: "rotate(-52deg)", offset: 0.62 }, { opacity: 1, transform: "rotate(-52deg)", offset: 0.85 }, { opacity: 0, transform: "rotate(40deg)" }], { duration: 900, delay: 280 });
        soon(840, () => {
          sound("squashes");
          move(find(".clock"), [{ transform: "scale(1.5, .2)" }, { transform: "scale(1.35, .32)", offset: 0.4 }, { transform: "scale(1.42, .26)" }], { duration: 260 });
        });
        speaks(1350);
        return;
      }
      // It looks who is there, for a long moment, and goes on.
      shows(".open");
      soon(1000, () => shows(".open", 0));
      move(find(".hanger"), [{ opacity: 1, transform: `translateY(${-height * u}px)` }, { opacity: 1, transform: "rotate(5deg)", offset: 0.6 }, { opacity: 1, transform: "rotate(-3deg)", offset: 0.8 }, { opacity: 1, transform: "none" }], { duration: 480, delay: 1150, easing: "ease-in" });
      later(1430, () => sound("hangs"));
      laughs(1750);
      breathes(1750, 1);
    };
  },
};
