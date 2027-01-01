/*
 * A visit of a few points: the scoreboard turns into a desert, with the points as its sun. A tumbleweed comes by,
 * stops, and looks at them for a while. Then it goes, as nothing is happening here, and the sun sets. The second time
 * it brings its children, and the third time the cactus goes with them.
 */

import { dies, Sheet } from "./noises.js";
import { BROWN, circle, INK, line, oval, path, PLAIN, text, times, WHITE } from "./parts.js";
import { drawing, layer, laid, safe } from "./scene-parts.js";

// When the tumbleweed lies still, in milliseconds.
const RESTS = 1750;
// Twigs around a middle that nobody sees.
const TWIGS = [
  "M-40 6C-44 -28 -14 -46 14 -40S46 -6 36 18S-6 46 -26 32S-34 -14 -6 -22S28 -4 20 14S-14 22 -16 4",
  "M-34 -18C-20 -44 26 -44 38 -16S20 40 -8 40S-46 14 -36 -6S6 -34 22 -14S10 26 -8 20",
  "M-18 -38C16 -48 48 -14 38 16S-20 48 -38 18S-26 -30 4 -30S32 8 10 24",
  "M-42 -4C-36 30 6 48 32 26S42 -26 12 -38S-34 -22 -28 6S6 30 18 8",
];
const SQUARE = [-50, -50, 100, 100];
const weed =
  circle(0, 0, 40, "#a8763a", `${PLAIN} opacity=".55"`) +
  times(4, (index) => line(TWIGS[index], ["#6f4a22", "#9b6b34", "#c08a4a", "#80562a"][index], 5 - index * 0.5)) +
  times(9, (index) => `<g transform="rotate(${index * 40 + 10})">${line(`M0 -38l${(index % 3) * 4 - 4} -11`, "#80562a", 3.2)}</g>`);
const peeper = (x) => oval(x, 0, 9, 11, WHITE, 'stroke-width="3"') + `<g class="pupil">${circle(x, 0, 4.4, INK, PLAIN)}</g>`;
const looks = `<g class="look">${peeper(-13)}${peeper(13)}</g>`;

// One that rolls: its way, its hops, its turns, and the eyes that open once it lies still.
const roller = ({ name, size, stands }, floor, width) =>
  `<div class="part way ${name}" style="${laid(width * stands, floor - size)}"><div class="part hops">` +
  `${layer(drawing(weed, SQUARE), { width: size, name: "rolls" })}${layer(drawing(looks, SQUARE), { width: size, name: "eyes" })}</div></div>`;

const cactus =
  path("M-13 60V-46Q-13 -62 0 -62T13 -46V60Z", "#3f8f4f") +
  path("M-13 6H-30Q-40 6 -40 -6V-22Q-40 -30 -33 -30T-26 -22V-10H-13Z", "#3f8f4f") +
  path("M13 -8H26V-30Q26 -38 33 -38T40 -30V-4Q40 8 28 8H13Z", "#3f8f4f") +
  line("M-5 -44V-34M5 -24V-14M-5 -2V8M5 20V30M-5 38V46", "#256b36", 3.5);

const signpost = (lines) =>
  line("M0 24V96", "#5b3a1e", 11) +
  path("M-118 -46H96L128 -10L96 26H-118Z", BROWN, 'stroke-width="6"') +
  line("M-100 -30H70M-92 12H40", "#7d4f26", 3) +
  lines.map((words, index) => text(words, -8, index * 30 - 14, 27, WHITE, 'text-anchor="middle"')).join("");

// Hills as a wave from one side to the other.
const dunes = ({ width, height }, color, top, [first, second]) => {
  const at = (share, y) => `${(width * share).toFixed(1)} ${(top + y).toFixed(1)}`;
  return `<div class="full fades"><svg viewBox="0 0 ${width.toFixed(1)} ${height.toFixed(1)}"><path d="M0 ${top.toFixed(1)}Q${at(0.18, -7)} ${at(0.35, first)}T${at(0.7, second)}T${at(1.05, 0)}V${height}H0Z" fill="${color}"/></svg></div>`;
};

export const tumbleweed = {
  name: "tumbleweed",
  suits: (fact, { points }) => points > 0,
  // What the sign says about the way to 180.
  words: { tumbleweed: ["180|{left} miles", "180|noch {left} km", "180|faltan {left} km", "180|encore {left} km", "180|nog {left} km", "180|{left} mil"] },
  ms: 5300,
  punch: 3250,
  noises: {
    wind: () => {
      const swells = (gone) => Math.min(1, gone * 7) * (1 - gone) ** 0.7;
      return new Sheet(5, 37)
        .hiss(0, 5, (gone) => 420 + 260 * Math.sin(gone * 9) + 120 * Math.sin(gone * 23), (gone) => swells(gone), 9)
        .hiss(0, 5, (gone) => 900 + 330 * Math.sin(gone * 7 + 1), (gone) => 0.3 * swells(gone), 14);
    },
    rustle: () => new Sheet(0.22, 41).cracks(0, 0.14, 14, 0.35).tone(0, 0.08, 130, 80, 0.3),
    cricket: () => {
      const sheet = new Sheet(1.25, 43);
      for (const start of [0, 0.62]) for (let index = 0; index < 5; index += 1) sheet.tone(start + index * 0.052, 0.036, 4350, 4500, 0.32, { fall: 0.7 });
      return sheet;
    },
    sigh: () => new Sheet(0.7, 47).tone(0, 0.62, 330, 165, 0.35, { fall: 1.2, shape: (turn) => Math.sin(turn) + 0.4 * Math.sin(2 * turn) + 0.2 * Math.sin(3 * turn) }).hiss(0, 0.6, () => 900, dies(0.12)),
    thud: () => new Sheet(0.6, 53).tone(0, 0.45, 95, 36, 1).hiss(0, 0.12, () => 260, dies(1.4)),
  },
  css: `
    .tumbleweed .sky { background: linear-gradient(#2b1a4a 0%, #7a2f5e 34%, #e2643f 62%, #ffb152 80%); }
    .tumbleweed .sun { border-radius: 50%; background: radial-gradient(circle at 50% 45%, #fff3c4 0, #fff3c4 45%, #ffd76a 72%, #ffb845); }
    .tumbleweed .halo { border-radius: 50%; background: radial-gradient(circle, rgba(255, 217, 138, .53) 40%, rgba(255, 217, 138, 0) 70%); }
    .tumbleweed .eyes { left: 0; top: 0; opacity: 0; }
    .tumbleweed .night { background: #0b0718; opacity: 0; }
  `,
  play(place, fact, { points, t, round }) {
    const { stage, width, height, upright, u, still, find, later, move, sound } = place;
    const floor = height * (upright ? 0.72 : 0.88);
    const sun = upright ? 64 : Math.min(46, height * 0.55);
    // On a screen that is not that wide, the sun stands higher: the sign would cover the number.
    const high = floor - sun * (width < 140 ? 1.2 : 1.02);
    const size = upright ? 30 : 31;
    const herd = [{ name: "first", size, stands: upright ? 0.13 : 0.17 }];
    if (round > 1) herd.push({ name: "second", size: size * 0.6, stands: upright ? -0.02 : 0.055 }, { name: "third", size: size * 0.42, stands: upright ? 0.42 : -0.01 });
    const middle = width / 2;
    const number = text(safe(points), 0, 23, 68, "#7a2f1c", 'text-anchor="middle"');
    const sign = t("scene_tumbleweed").replace("{left}", 180 - points).split("|");
    stage.innerHTML =
      `<div class="full sky fades"></div><div class="full sinks fades">${layer("", { width: 78, name: "halo", more: laid(middle - 39, high + sun / 2 - 39) })}${layer(drawing(number, SQUARE), { width: sun, name: "sun", more: laid(middle - sun / 2, high) })}</div>` +
      dunes(place, "#b4533a", floor - 7, [1, -2]) + dunes(place, "#8a3a33", floor - 1.5, [-1, 2]) +
      layer(drawing(signpost(sign), [-124, -52, 258, 150]), { width: 42, height: 24.4, name: "fades", more: laid(width - 42 - (upright ? 4 : 19), floor - 21) }) +
      layer(drawing(cactus, [-50, -66, 100, 130]), { width: 23, height: 30, name: "cactus fades", more: laid(upright ? 3 : width - 21, floor - (upright ? 45 : 27)) }) +
      herd.map((one) => roller(one, floor + 5, width)).join("") +
      '<div class="full night"></div>';
    sound("wind", 0.4);
    herd.forEach((one, index) => {
      const own = `.${one.name}`;
      const [delay, duration] = [250 + index * 170, RESTS - 250 + index * 40];
      const slows = { duration, delay, easing: "cubic-bezier(.3,.5,.5,1)" };
      move(find(own), [{ transform: `translateX(${-(one.size * 1.6 + width * one.stands) * u}px)` }, { transform: "none" }], slows);
      move(find(`${own} .rolls`), [{ transform: "rotate(-820deg)" }, { transform: "none" }], slows);
      const hop = (share, offset) => ({ transform: `translateY(${-one.size * share * u}px)`, offset, easing: "ease-in" });
      const lands = (offset) => ({ transform: "none", offset, easing: "ease-out" });
      move(find(`${own} .hops`), [lands(0), hop(0.95, 0.14), lands(0.29), hop(0.6, 0.42), lands(0.55), hop(0.28, 0.66), lands(0.77), hop(0.1, 0.84), lands(0.92), lands(1)], { duration, delay });
      if (!index) for (const offset of [0.29, 0.55, 0.77]) later(delay + duration * offset, () => sound("rustle", 0.8));
      // It looks: first ahead, then up at the points, and blinks once.
      const wakes = RESTS + 160 + index * 120;
      const [open, shut] = [{ transform: "none" }, { transform: "scaleY(.1)" }];
      move(find(`${own} .eyes`), [{ opacity: 0 }, { opacity: 1 }], { duration: 90, delay: wakes });
      move(find(`${own} .look`), [shut, { ...open, offset: 0.1 }, { ...open, offset: 0.62 }, { ...shut, offset: 0.67 }, { ...open, offset: 0.72 }, open], { duration: 1350, delay: wakes });
      const [ahead, up] = [{ transform: "translate(3px, 3px)" }, { transform: "translate(3px, -5px)" }];
      for (const pupil of stage.querySelectorAll(`${own} .pupil`)) move(pupil, [ahead, { ...ahead, offset: 0.35 }, { ...up, offset: 0.5 }, up], { duration: 900, delay: wakes });
    });
    // Nothing happens, which is the joke.
    later(RESTS + 520, () => sound("cricket", 0.5));
    return () => {
      // Whoever wants less motion sees it look at the points.
      if (still) return;
      sound("sigh", 0.5);
      herd.forEach((one, index) => {
        const own = `.${one.name}`;
        const goes = { duration: 900, delay: 520 + index * 150, easing: "cubic-bezier(.5,0,.9,.7)" };
        // No, says its head, and off it goes.
        const turns = [0, -9, 9, -7, 0].map((share, step) => ({ opacity: 1, transform: `translateX(${share}%)`, offset: step * 0.24 }));
        move(find(`${own} .eyes`), [...turns, { opacity: 0 }], { duration: 520 });
        move(find(own), [{ transform: "none" }, { transform: `translateX(${(width * (1 - one.stands) + one.size) * u}px)` }], goes);
        move(find(`${own} .rolls`), [{ transform: "none" }, { transform: "rotate(900deg)" }], goes);
      });
      if (round > 2) {
        const step = (index) => [{ transform: `translate(${width * 0.065 * (index + 0.5) * u}px, ${-5 * u}px) rotate(${index % 2 ? -9 : 9}deg)` }, { transform: `translate(${width * 0.065 * (index + 1) * u}px, 0)` }];
        move(find(".cactus"), [{ transform: "none" }, ...[0, 1, 2, 3, 4, 5].flatMap(step)], { duration: 1700, delay: 350 });
      }
      move(find(".sinks"), [{ transform: "none" }, { transform: `translateY(${(height - high) * u}px)` }], { duration: 620, delay: 950, easing: "cubic-bezier(.6,0,1,.6)" });
      move(find(".night"), [{ opacity: 0 }, { opacity: 0.72 }], { duration: 420, delay: 1300 });
      later(1480, () => sound("thud", 0.9));
    };
  },
};
