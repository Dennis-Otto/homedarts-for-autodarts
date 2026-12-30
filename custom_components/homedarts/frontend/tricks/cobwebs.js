/*
 * Somebody takes aim for ages, so the screen grows over: webs in its corners, a spider on a thread, and a skeleton that
 * waits where the scoreboard has room for it. The second time it has brought its knitting, and the third time it looks
 * through a pair of glasses whether anything moves. All of it keeps to the edges, off the scores and the darts, and
 * hardly makes a noise, as somebody throws; the next dart sweeps it away.
 */

import { dies, Sheet } from "./noises.js";
import { at, box, BROWN, circle, CREAM, INK, line, path, PLAIN, RED, swing, times, WHITE } from "./parts.js";
import { placeFor, restIn } from "./place.js";
import { drawing } from "./scene-parts.js";
import { says } from "./scene-words.js";

// How much of the shorter side of the screen a web takes at most, and where nobody knows what lies below it.
const [SPREADS, UNKNOWN] = [0.3, 0.13];
// The skeleton with what it says is so much wider than high, and takes this much of the shorter side at most.
const SITTING = 0.86;
const SITS = 0.44;
// The numbers of the scoreboard with those of the darts, and what else it has to say while somebody throws.
const NUMBERS = ".main :is(.big, .route > :not(:empty), .cricket, .scorecard)";
const DARTS = ".visit :is(.dart:not(.empty) :is(.segment, .points), .sum .value)";
const BESIDE = "header, .waits, .visit :is(.dart:not(.empty), .sum), .pad-area";
// It leaves these free as well, where there is room elsewhere.
const NAMES = ".main :is(.name, .details)";

// A web in a corner at 0, 0, 100 wide and high: its threads, and what hangs between them.
const THREADS = [4, 24, 45, 66, 86].map((degrees) => (degrees * Math.PI) / 180);
const web = (ink) => {
  const spot = (thread, far) => `${(Math.cos(THREADS[thread]) * far).toFixed(1)} ${(Math.sin(THREADS[thread]) * far).toFixed(1)}`;
  const long = [100, 88, 98, 84, 100];
  const rings = [18, 34, 51, 69].map((far, ring) =>
    times(4, (index) => `${index ? "" : `M${spot(0, far)}`}Q${spotBetween(index, far * 0.8)} ${spot(index + 1, far * (1 + (((index + ring) % 3) - 1) * 0.05))}`)
  );
  return `<g fill="none" stroke="${ink}" stroke-width="1.1">${long.map((far, thread) => `<path d="M0 0L${spot(thread, far)}"/>`).join("")}${rings.map((d) => `<path d="${d}"/>`).join("")}</g>`;
};
const spotBetween = (index, far) => {
  const turned = (THREADS[index] + THREADS[index + 1]) / 2;
  return `${(Math.cos(turned) * far).toFixed(1)} ${(Math.sin(turned) * far).toFixed(1)}`;
};
const spider = (ink) => line("M-7 -3Q-18 -12 -20 2M-7 0Q-18 -2 -18 10M7 -3Q18 -12 20 2M7 0Q18 -2 18 10", ink, 3) + circle(0, 0, 9, "#4b3a63", 'stroke-width="3"') + circle(-3.5, 1, 3, WHITE, PLAIN) + circle(3.5, 1, 3, WHITE, PLAIN) + circle(-3.5, 2, 1.4, INK, PLAIN) + circle(3.5, 2, 1.4, INK, PLAIN);

// The skeleton on its stool, 0, 0 on the ground below it.
const bones = (d) => line(d, INK, 10) + line(d, CREAM, 5);
const skull = path("M-19 -8C-22 -30 22 -30 19 -8Q18 0 10 2V10H-10V2Q-18 0 -19 -8Z", CREAM, 'stroke-width="4"') + line("M-4 4V10M4 4V10", INK, 2.5) + path("M-2.5 -1L0 -6L2.5 -1Z", INK, PLAIN);
const sockets = at(-8, -10, circle(0, 0, 5.5, INK, PLAIN) + circle(1, 0, 1.6, WHITE, PLAIN)) + at(8, -10, circle(0, 0, 5.5, INK, PLAIN) + circle(1, 0, 1.6, WHITE, PLAIN));
const stool = box(-22, -32, 44, 7, 3, BROWN, 'stroke-width="4"') + line("M-16 -25L-20 0M16 -25L20 0M-18 -11H18", INK, 8) + line("M-16 -25L-20 0M16 -25L20 0M-18 -11H18", BROWN, 3);
const trunk = bones("M0 -76V-38") + bones("M-15 -72H15") + bones("M-13 -62Q0 -55 13 -62") + bones("M-10 -52Q0 -46 10 -52") + path("M-14 -40H14Q14 -31 0 -31T-14 -40Z", CREAM, 'stroke-width="4"');
const taps = swing(bones("M28 -34L30 -4") + bones("M30 -3H43"), { r: -5, takes: 0.55 });
const legs = bones("M-6 -36L-26 -33V-3") + bones("M-26 -3H-13") + bones("M6 -36L28 -34") + taps;
const needles = line("M-22 -50L6 -40M22 -50L-6 -40", INK, 4);
const scarf = path("M-11 -44H11V-14Q12 -9 20 -9H42V4H12Q-11 4 -11 -16Z", RED, 'stroke-width="4"') + times(3, (index) => line(`M-9 ${-33 + index * 9}H9`, WHITE, 3.5)) + line("M22 -7V2M32 -7V2", WHITE, 3.5);
const spyglasses = box(-15, -8, 13, 13, 4, "#3b475f", 'stroke-width="3.5"') + box(2, -8, 13, 13, 4, "#3b475f", 'stroke-width="3.5"') + line("M-3 -2H3", INK, 5) + circle(-8.5, -1.5, 3.4, "#9bdcff", PLAIN) + circle(8.5, -1.5, 3.4, "#9bdcff", PLAIN);
const toadstool = path("M-4 0Q-3 -8 -4 -12H4Q3 -8 4 0Z", CREAM, 'stroke-width="3"') + path("M-12 -11Q-11 -24 0 -24T12 -11Z", RED, 'stroke-width="3"') + circle(-4, -17, 2, WHITE, PLAIN) + circle(4, -15, 2, WHITE, PLAIN);

// What it does in the meantime, round by round.
const WAITS = [
  () => stool + trunk + legs + bones("M-15 -71L-30 -50L-22 -38") + at(0, -98, `<g class="nods">${skull + sockets}</g>`) + bones("M15 -71L27 -52L9 -82"),
  () => stool + trunk + legs + scarf + bones("M-15 -71L-29 -54L-14 -46") + bones("M15 -71L29 -54L14 -46") + swing(needles, { y: -2, r: 4, takes: 0.3 }) + at(0, -98, `<g class="nods">${skull + sockets}</g>`),
  () => stool + trunk + legs + at(-19, -36, toadstool, -8) + at(22, -37, toadstool, 8, 0.8) + at(0, -98, `<g class="nods">${skull + at(0, -10, spyglasses)}</g>`) + bones("M-15 -71L-31 -84L-17 -103") + bones("M15 -71L31 -84L17 -103"),
];

export const cobwebs = {
  name: "cobwebs",
  // The scoreboard below stays in sight and in use.
  edges: true,
  suits: () => true,
  words: {
    cobwebs_1: ["Still alive.", "Er lebt noch.", "Sigue vivo.", "Toujours en vie.", "Hij leeft nog.", "Jeszcze żyję."],
    cobwebs_2: ["No rush.", "Keine Eile.", "Sin prisa.", "Rien ne presse.", "Geen haast.", "Bez pośpiechu."],
    cobwebs_3: ["I think …|now.", "Ich glaube …|jetzt.", "Creo que …|ya.", "Je crois …|que là.", "Volgens mij …|nu.", "Chyba…|teraz."],
  },
  ms: 20000,
  punch: 4200,
  noises: {
    spins: () => new Sheet(0.9, 701).hiss(0, 0.85, (gone) => 2400 + 900 * Math.sin(gone * 9), (gone) => 0.5 * Math.sin(Math.PI * gone), 5),
    rattles: () => {
      const sheet = new Sheet(0.6, 709);
      for (const [start, pitch] of [[0, 900], [0.09, 1150], [0.16, 820], [0.3, 1240], [0.37, 980]]) sheet.tone(start, 0.05, pitch, pitch * 0.94, 0.6, { fall: 4 }).hiss(start, 0.012, () => 2200, dies(0.5));
      return sheet;
    },
  },
  css: `
    .cobwebs .web { width: calc(var(--far) * 1px); height: calc(var(--far) * 1px); opacity: 0; transform-origin: 0 0; }
    .cobwebs .turned { position: absolute; width: 0; height: 0; }
    .cobwebs .thread { width: max(1px, calc(var(--u) * .16)); opacity: .7; transform-origin: 50% 0; }
    .cobwebs .bones, .cobwebs .says { opacity: 0; }
    .cobwebs .says { transform-origin: 50% 100%; }
    .cobwebs .nods { animation: nods 4s 1s ease-in-out infinite; }
    @keyframes nods { 0%, 60%, 100% { transform: none; } 70%, 90% { transform: rotate(9deg); } }
  `,
  play({ stage, u, width, height, find, move, later, sound }, fact, { t, round, table, seen, rest }) {
    const [wide, high] = [width * u, height * u];
    const { left: from, top: above } = stage.getBoundingClientRect();
    const whole = { left: from, top: above, right: from + wide, bottom: above + high };
    const shorter = Math.min(wide, high);
    const { ink } = table();
    // Beside the keypad, the stage is only a part of the scoreboard.
    const there = (parts) =>
      seen(parts)
        .map(({ left, right, top, bottom }) => ({ left: Math.max(left, whole.left), right: Math.min(right, whole.right), top: Math.max(top, whole.top), bottom: Math.min(bottom, whole.bottom) }))
        .filter(({ left, right, top, bottom }) => right > left && bottom > top);
    const numbers = there(NUMBERS);
    const darts = there(DARTS);
    const kept = [...numbers, ...there(BESIDE)];
    // From each corner as far as the next number, and never far where a skin draws them.
    const corners = [[0, 0], [1, 0], [0, 1], [1, 1]].map(([right, low]) => {
      const free = [...numbers, ...darts].map((one) => Math.hypot(Math.max(0, right ? whole.right - one.right : one.left - whole.left), Math.max(0, low ? whole.bottom - one.bottom : one.top - whole.top)));
      return { right, low, far: Math.min(shorter * (numbers.length ? SPREADS : UNKNOWN), ...free) };
    });
    const own = rest();
    const place = own ? restIn(whole, own, SITTING) : placeFor(whole, numbers.length ? [[...kept, ...there(NAMES)], kept, kept] : [], SITTING);
    const tall = Math.min(place.height, shorter * SITS);
    // Its feet are as low as its place goes.
    const [x, y] = [place.x + place.width / 2, place.y + (place.height + tall) / 2];
    const large = tall / 188;
    const words = t(`scene_cobwebs_${round}`).split("|");
    const pixels = (left, top) => `left:${left.toFixed(1)}px;top:${top.toFixed(1)}px;`;
    stage.innerHTML =
      corners.map(({ right, low, far }, index) => `<div class="turned" style="${pixels(right * wide, low * high)}transform:scale(${right ? -1 : 1},${low ? -1 : 1})"><div class="part web w${index}" style="--far:${far.toFixed(1)}"><svg viewBox="0 0 100 100">${web(ink)}</svg></div></div>`).join("") +
      `<div class="part drops" style="${pixels(corners[0].far * 0.42, 0)}"><div class="part thread" style="left:0;top:0;height:${(corners[0].far * 0.9).toFixed(1)}px;background:${ink}"></div><div class="part" style="${pixels(-u * 3.2, corners[0].far * 0.9 - u * 2.6)}width:calc(var(--u) * 6.4);height:calc(var(--u) * 6.4)">${drawing(spider(ink), [-22, -22, 44, 44])}</div></div>` +
      (place.free
        ? `<div class="part bones" style="${pixels(x - 50 * large, y - 128 * large)}width:${(100 * large).toFixed(1)}px;height:${(130 * large).toFixed(1)}px">${drawing(WAITS[round - 1](), [-50, -128, 100, 130])}</div>` +
          `<div class="part" style="${pixels(x - (tall * SITTING) / 2, y - tall)}">${says(words, (tall * SITTING) / u, 0)}</div>`
        : "");
    corners.forEach((corner, index) => move(find(`.w${index}`), [{ opacity: 0, transform: "scale(.1)" }, { opacity: 0.75, transform: "scale(.55)", offset: 0.5 }, { opacity: 0.75, transform: "none" }], { duration: 3400, delay: 200 + index * 450, easing: "ease-out" }));
    move(find(".drops"), [{ transform: `translateY(${(-corners[0].far - u * 5).toFixed(1)}px)` }, { transform: `translateY(${(-corners[0].far * 0.4).toFixed(1)}px)`, offset: 0.4 }, { transform: `translateY(${(-corners[0].far * 0.45).toFixed(1)}px)`, offset: 0.55 }, { transform: "none" }], { duration: 3000, delay: 1500, easing: "ease-in-out" });
    move(find(".bones"), [{ opacity: 0, transform: `translateY(${(tall * 0.12).toFixed(1)}px)` }, { opacity: 1, transform: "none" }], { duration: 900, delay: 2200, easing: "ease-out" });
    later(700, () => sound("spins", 0.12));
    return () => {
      if (!place.free) return;
      sound("rattles", 0.2);
      move(find(".says"), [{ opacity: 0, transform: "scale(.3)" }, { opacity: 1, transform: "scale(1.06)", offset: 0.6 }, { opacity: 1, transform: "none" }], { duration: 320 });
    };
  },
};
