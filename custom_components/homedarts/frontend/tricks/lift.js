/*
 * A strong visit, and then hardly anything: the dart rides up in a lift, to the floor of its last visit, until the
 * rope snaps. Down it goes to the floor of this one, and the attendant, who has seen it all, says where they are. The
 * second time he can't finish his sentence before the floor gives way, and the third time they come out on the other
 * side of the world.
 */

import { dies, Sheet } from "./noises.js";
import { arms, at, box, BROWN, circle, CREAM, dart, GOLD, GREEN, GREY, INK, label, line, oval, path, PLAIN, puff, RED, star, times, WHITE } from "./parts.js";
import { drawing, laid, put } from "./scene-parts.js";
import { says } from "./scene-words.js";

// When it arrives, when the rope snaps, and when somebody notices.
const ARRIVES = 1250;
const SNAPS = 1750;
const DROPS = 2300;
const IMPACT = 2950;
// How high a floor is, in units.
const STOREY = 46;

// The cabin without its front, 0, 0 in the middle of its floor.
const CABIN_VIEW = [-106, -222, 212, 232];
const cabin =
  box(-14, -220, 28, 10, 3, GREY, 'stroke-width="4"') + box(-102, -212, 204, 218, 5, "#6b3f27", 'stroke-width="6"') + box(-92, -168, 184, 166, 2, "#c98b52", 'stroke-width="4"') +
  times(4, (index) => line(`M${-69 + index * 46} -166V-46`, "#a86c39", 3)) + line("M-90 -46H90", "#8a5530", 5) + box(-58, -156, 116, 88, 4, "#d8eef7", 'stroke-width="5"') + line("M-40 -84L6 -146M-18 -80L34 -146", WHITE, 7) +
  line("M-88 -58H88", GOLD, 6) + box(-92, -8, 184, 9, 1, "#a31d2a", 'stroke-width="4"') + oval(0, -168, 40, 7, "#fff3c4", 'stroke-width="4"') +
  box(-42, -207, 84, 34, 5, "#1b0d10", 'stroke-width="4"') + circle(-66, -190, 9, GOLD, 'stroke-width="4"') + circle(66, -190, 9, GOLD, 'stroke-width="4"');
const lever = box(68, -100, 20, 56, 4, GOLD, 'stroke-width="4"') + times(3, (index) => circle(78, -88 + index * 14, 4, index ? WHITE : RED, 'stroke-width="2.5"'));
const pageCap = path("M-14 3V-13H14V3Z", "#c1121f", 'stroke-width="4"') + line("M-14 -3H14", GOLD, 4) + circle(0, -16, 3, GOLD, 'stroke-width="2.5"');
const attendant = dart("#c1121f", { arms: arms([-20, -22], [28, -54]), hat: pageCap, mouth: "flat", look: [0, 0] }) + line("M-6 -30H6M-6 -24H6", GOLD, 2.5);
const coil = path("M-30 0Q-46 -14 -18 -18Q26 -22 34 -8Q36 4 0 2Q-28 0 -20 -10Q-8 -22 26 -30Q34 -44 18 -52", "none", 'stroke-width="11"') + path("M-30 0Q-46 -14 -18 -18Q26 -22 34 -8Q36 4 0 2Q-28 0 -20 -10Q-8 -22 26 -30Q34 -44 18 -52", "none", `stroke="${GREY}" stroke-width="5"`);
const digit = (what, index) => {
  const [arrow, number] = [what[0], what.slice(1)];
  const middle = arrow === " " ? 0 : 9;
  return at(0, index * 34, (arrow === " " ? "" : path(arrow === "+" ? "M-32 5L-24 -8L-16 5Z" : "M-32 -8L-24 5L-16 -8Z", "#ff5a4d", PLAIN)) + label(number, middle, 9, Math.min(28, 92 / number.length).toFixed(1), "#ff5a4d"));
};

// What passes: the floors with their doors, and what is below them.
const storey = (width, cx, wide) => (index) => {
  const y = index * STOREY;
  const doorAt = (x, lit) => box(x - 8, y + 9, 16, 31, 0.6, lit ? "#ffdf9a" : "#59657f", PLAIN) + line(`M${x} ${y + 9}V${y + 40}`, "#2a3347", 0.7);
  return (
    box(0, y, width, STOREY + 0.2, 0, "#3b475f", PLAIN) + times(3, (row) => line(`M${(row % 2) * 8} ${y + 7 + row * 12}H${width}`, "#465370", 0.7)) + doorAt(cx - wide / 2 - (cx - wide / 2) / 2, index % 2) + doorAt(cx + wide / 2 + (cx - wide / 2) / 2, (index + 1) % 2) +
    box(0, y + 40, width, 6, 0, "#28314a", PLAIN) + line(`M${cx - wide * 0.4} ${y}V${y + STOREY}M${cx + wide * 0.4} ${y}V${y + STOREY}`, "#232b40", 1.6)
  );
};
const bone = (x, y, turned, size) => at(x, y, path("M-11 -2H11Q13 -7 16 -3Q19 0 16 3Q13 7 11 2H-11Q-13 7 -16 3Q-19 0 -16 -3Q-13 -7 -11 -2Z", CREAM, 'stroke-width="1.2"'), turned, size);
const stratum = (width) => (index) => {
  const y = index * STOREY;
  const [soil, vein] = index % 2 ? ["#5a3423", "#70432c"] : ["#6d4029", "#815036"];
  return box(0, y, width, STOREY + 0.2, 0, soil, PLAIN) + path(`M0 ${y + 12}Q${width * 0.25} ${y + 4} ${width * 0.5} ${y + 13}T${width} ${y + 9}V${y + 19}Q${width * 0.7} ${y + 26} ${width * 0.5} ${y + 20}T0 ${y + 22}Z`, vein, PLAIN) + bone(width * 0.12, y + 31, 24, 0.5) + bone(width * 0.88, y + 28, -40, 0.62) + star(width * 0.07, y + 6, 2.6, "#7fe3ff");
};

const palm = path("M-13 0H13L17 -26H-17Z", RED, 'stroke-width="4"') + line("M0 -26Q-3 -60 4 -92", INK, 15) + line("M0 -26Q-3 -60 4 -92", BROWN, 7) + [-70, -30, 12, 48].map((turned) => at(4, -92, path("M0 0Q26 -30 62 -14Q34 -8 0 0Z", GREEN, 'stroke-width="4"'), turned - 60)).join("");
const boxes = times(6, (index) => at((index % 2) * 34 - 34, -108 + Math.floor(index / 2) * 34, box(0, 0, 34, 34, 2, "#9fb0c6", 'stroke-width="4"') + line("M8 11H26", INK, 4) + circle(17, 23, 2.6, INK, PLAIN))) + line("M-24 -6V0M24 -6V0", INK, 6);
const barrel = path("M-34 0Q-46 -42 -34 -84H34Q46 -42 34 0Z", "#a9683c", 'stroke-width="5"') + line("M-41 -24H41M-41 -60H41", INK, 6) + line("M-10 -82Q-14 -42 -10 -2M12 -82Q16 -42 12 -2", "#7d4a28", 3);
const jars = line("M-46 -50H46M-46 -4H46", BROWN, 8) + times(6, (index) => at(-30 + (index % 3) * 30, index < 3 ? -54 : -8, box(-10, -26, 20, 26, 4, [RED, "#ff8a3d", "#7a3fa0", GREEN, RED, GOLD][index], 'stroke-width="3.5"') + box(-10, -33, 20, 8, 2, WHITE, 'stroke-width="3"')));
const mouse =
  line("M22 -6Q48 -2 50 -26", "#d58c9c", 4) + path("M-22 -14Q-20 -42 6 -40Q30 -36 28 0H-14Q-20 -4 -22 -14Z", "#9aa3b2", 'stroke-width="4"') + circle(-6, -44, 11, "#9aa3b2", 'stroke-width="4"') + circle(-6, -44, 5, "#f3b6c2", PLAIN) + circle(-16, -26, 3, INK, PLAIN) + circle(-25, -20, 3.5, "#e58a9d", 'stroke-width="2.5"') +
  at(-46, 0, path("M-20 0V-18L16 -26V0Z", GOLD, 'stroke-width="4"') + circle(-8, -9, 3.5, "#e0a100", PLAIN) + circle(6, -14, 3, "#e0a100", PLAIN));
const kangaroo =
  path("M26 -14Q66 -14 92 4Q58 12 18 0Z", "#b87444", 'stroke-width="5"') + path("M-10 -72C-30 -44 -34 -16 -14 -6C10 4 46 0 42 -32C38 -58 14 -68 10 -88Z", "#c98553", 'stroke-width="5"') + path("M-16 -46C-28 -30 -24 -12 -8 -10C8 -10 8 -36 -2 -46Z", "#f0cfa4", PLAIN) +
  path("M-36 -100C-38 -112 -16 -120 0 -114C16 -108 16 -90 4 -84C-12 -80 -34 -90 -36 -100Z", "#c98553", 'stroke-width="5"') + path("M0 -112Q-6 -138 4 -146Q16 -136 12 -110ZM10 -108Q14 -134 26 -138Q34 -124 20 -102Z", "#c98553", 'stroke-width="4.5"') +
  circle(-12, -104, 3.6, INK, PLAIN) + circle(-35, -101, 4.5, INK, PLAIN) + line("M-30 -92Q-20 -88 -12 -92", INK, 3.5) + line("M-6 -66Q-22 -56 -34 -62", INK, 11) + line("M-6 -66Q-22 -56 -34 -62", "#c98553", 5) + path("M34 -10Q10 -28 -4 -8L-44 -8Q-54 0 -42 3H24Z", "#c98553", 'stroke-width="5"');

export const lift = {
  name: "lift",
  suits: ({ value }) => value > 0,
  words: {
    lift_1: ["Ground floor.", "Erdgeschoss.", "Planta baja.", "Rez-de-chaussée.", "Begane grond.", "Parter."],
    lift_short: ["Ground fl…", "Erdge…", "Planta b…", "Rez-de-ch…", "Begane gr…", "Par…"],
    lift_2: ["Basement.", "Keller.", "Sótano.", "Sous-sol.", "Kelder.", "Piwnica."],
    lift_3: ["Australia.", "Australien.", "Australia.", "Australie.", "Australië.", "Australia."],
  },
  ms: 6900,
  punch: IMPACT,
  noises: {
    // What a lift plays, and how it ends without its rope.
    muzak: () => {
      const sheet = new Sheet(2, 311);
      const soft = (turned) => Math.sin(turned) + 0.25 * Math.sin(2 * turned);
      [523, 659, 784, 988, 880, 784, 659, 587].forEach((pitch, index) => sheet.tone(0.05 + index * 0.2 + (index % 2) * 0.05, 0.34, pitch, pitch, 0.4, { fall: 1.4, shape: soft }));
      for (const [start, pitch] of [[0.05, 131], [0.45, 196], [0.85, 147], [1.25, 98]]) sheet.tone(start, 0.4, pitch, pitch, 0.5, { fall: 1 });
      return sheet.tone(1.7, 0.3, 587, 90, 0.5, { fall: 0.6, shape: soft });
    },
    arrives: () => new Sheet(1, 313).tone(0, 0.9, 1319, 1319, 0.6, { fall: 3 }).tone(0, 0.9, 2637, 2637, 0.2, { fall: 4 }),
    snaps: () => new Sheet(0.9, 317).cracks(0, 0.02, 4, 1).tone(0.01, 0.8, 190, 74, 0.8, { fall: 2, shape: (turned) => Math.sin(turned + 2.4 * Math.sin(turned * 1.51)) }),
    plunges: () => new Sheet(0.75, 331).tone(0, 0.7, 1500, 260, 0.45, { fall: 0.2 }).hiss(0, 0.7, (gone) => 500 + 1700 * gone, (gone) => 0.4 * gone),
    impact: () => new Sheet(1.1, 337).tone(0, 0.5, 90, 34, 1, { fall: 2 }).hiss(0, 0.35, () => 420, dies(1.6)).cracks(0, 0.4, 26, 0.9).glass(0.03, 0.5, 9, 0.25),
    coils: () => new Sheet(0.4, 341).tone(0, 0.12, 150, 70, 0.8).hiss(0, 0.05, () => 600, dies(1)).tone(0.16, 0.08, 130, 70, 0.4).hiss(0.16, 0.04, () => 600, dies(0.5)),
    digs: () => new Sheet(1, 347).hiss(0, 0.95, (gone) => 160 + 240 * gone, (gone) => 1.1 * (1 - gone * 0.4), 3).cracks(0, 0.9, 60, 0.6),
    surfaces: () => new Sheet(0.5, 349).tone(0, 0.09, 190, 900, 0.9).hiss(0.03, 0.4, () => 1300, dies(0.7)).cracks(0.02, 0.4, 20, 0.6),
  },
  css: `
    .lift .goes, .lift .ground, .lift .deeper, .lift .there, .lift .before, .lift .roo, .lift .coil, .lift .dust, .lift .short, .lift .last { opacity: 0; }
    .lift .cabin { transform-origin: 50% 96%; }
    .lift .window { position: absolute; overflow: hidden; }
    .lift .short, .lift .last { transform-origin: calc(var(--u) * 10) calc(var(--u) * 26); }
  `,
  play({ stage, width, height, upright, u, still, hero, find, later, soon, move, sound }, { value }, { points, t, round }) {
    const [cellar, far] = [round === 2, round > 2];
    const cx = width / 2;
    const k = upright ? 0.38 : 0.28;
    const floor = upright ? height * 0.58 : height - 8;
    const wide = CABIN_VIEW[2] * k;
    // What stands beside the cabin, and before it on an upright screen.
    const spots = upright ? [[20, floor + 62, 0.36], [78, floor + 60, 0.46]] : [[cx - wide / 2 - 18, floor + 1, 0.36], [cx + wide / 2 + 19, floor + 1, 0.36]];
    const beside = (...things) => things.map((what, index) => at(...spots[index].slice(0, 2), `<g stroke="${INK}">${what}</g>`, 0, spots[index][2])).join("");
    const full = (name, what, high = height) => `<div class="part ${name}" style="left:0;top:0;width:100%;height:calc(var(--u) * ${high.toFixed(1)})">${drawing(what, [0, 0, width, high])}</div>`;
    const wall = (color) => box(0, -1, width, height + 1, 0, color, PLAIN);
    const soil = (color, edge) => box(0, floor, width, height - floor + 1, 0, color, PLAIN) + line(`M0 ${floor}H${width}`, edge, 1.6);

    // The floors of the display: up to that of the visit before, down to that of this one, and on.
    const falls = [1, 2, 3, 4, 5, 6].map((step) => `-${Math.round(value - (value - points) * (step / 7) ** 1.3)}`);
    const floors = [`+${value - 2}`, `+${value - 1}`, ` ${value}`, ...falls, ` ${points}`, ...(cellar ? ["--1", " -1"] : far ? ["--12", "--340", "--6371", " AU"] : [])];
    const display = `<div class="window" style="${laid(64 * k, 15 * k)}width:calc(var(--u) * ${(84 * k).toFixed(2)});height:calc(var(--u) * ${(34 * k).toFixed(2)})"><div class="digits" style="height:calc(var(--u) * ${(floors.length * 34 * k).toFixed(2)})"><svg viewBox="-42 -17 84 ${floors.length * 34}" width="100%" height="100%">${floors.map(digit).join("")}</svg></div></div>`;
    const inside = (what, x, size, name) => put(what, [-50, -128, 100, 132], k * size, (106 + x) * k, 217 * k, name);
    const speech = (key, name) => `<div class="part ${name}" style="${laid(cx + (upright ? 0 : 9), floor - (upright ? 68 : 126 * k + 25))}">${says(t(key).split("|"), upright ? 48 : 50, upright ? -10 : -92)}</div>`;

    const rows = Math.ceil(height / STOREY) + 1;
    const stones = times(6, (row) => times(9, (column) => box((column * width) / 8 - (row % 2) * (width / 16) + 0.6, (row * floor) / 6 + 0.6, width / 8 - 1.2, floor / 6 - 1.2, 1.5, ["#645c6b", "#6f6776", "#5f5766"][(row + column * 2) % 3], PLAIN)));
    const rock = path(`M${width * 0.55} ${floor + 1}L${width * 0.59} ${floor - 18}Q${width * 0.62} ${floor - 25} ${width * 0.74} ${floor - 24}T${width * 0.94} ${floor - 20}L${width + 1} ${floor + 1}Z`, "#c05330", PLAIN);
    const below = cellar
      ? full("deeper", wall("#544c5a") + stones + soil("#463f4b", "#2d2831") + beside(barrel, mouse) + (upright ? "" : at(spots[1][0], floor - 42, `<g stroke="${INK}">${jars}</g>`, 0, 0.36)))
      : far
        ? full("deeper", times(rows, stratum(width)), rows * STOREY) + full("there", wall("#ffc372") + box(0, floor - 34, width, 36, 0, "#ffe0a0", PLAIN) + circle(width * 0.14, floor - (upright ? 80 : 60), 9, "#fff3bd", PLAIN) + rock + soil("#d86f3a", "#b9562a"))
        : "";
    const outback = far ? full("before", box(0, floor + 1.6, width, height - floor, 0, "#d86f3a", PLAIN) + times(6, (index) => oval(width * (0.06 + index * 0.18), floor + 6 + (index % 2) * 3, 5, 0.9, "#b9562a", PLAIN))) + put(kangaroo, [-60, -152, 158, 162], upright ? 0.5 : 0.38, ...(upright ? [34, floor + 66] : [cx - wide / 2 - 17, floor + 4]), "roo") : "";
    stage.innerHTML =
      `<div class="full all">${full("shaft fades", times(rows, storey(width, cx, wide)), rows * STOREY)}` +
      full("ground", wall("#ead6ae") + times(6, (index) => box((index * width) / 6, -1, width / 12, floor + 1, 0, "#e2ca9b", PLAIN)) + soil("#8a5a3c", "#5b3a26") + beside(palm, boxes)) + below +
      `<div class="part rope fades" style="${laid(cx - 1.2, -60)}width:calc(var(--u) * 2.4);height:calc(var(--u) * ${(floor - 218 * k + 60).toFixed(1)});background:linear-gradient(90deg, ${INK} 22%, ${GREY} 22% 78%, ${INK} 78%)"></div>` +
      `<div class="part cabin" style="${laid(cx - 106 * k, floor - 222 * k)}width:calc(var(--u) * ${wide.toFixed(2)});height:calc(var(--u) * ${(CABIN_VIEW[3] * k).toFixed(2)})"><div class="full fades">${drawing(cabin, CABIN_VIEW)}${display}${put(lever, [60, -110, 36, 76], k, 106 * k, 222 * k)}${inside(attendant, 38, 1.1, "boy")}${inside(hero("#3a86ff", { mouth: "smile", arms: arms([-24, -30], [24, -30]) }), -36, 1.16, "rider")}</div></div>` +
      put(coil, [-54, -62, 108, 72], k, cx, floor - 212 * k, "coil") + outback +
      times(8, (index) => put(puff(0, 0, 17 + (index % 3) * 6, index % 2 ? "#efe6d4" : WHITE), [-34, -34, 68, 68], k, cx + (index % 2 ? 1 : -1) * wide * 0.48, floor - 3, `dust d${index}`)) +
      `</div>${cellar ? speech("scene_lift_short", "short") : ""}${speech(`scene_lift_${round}`, "last")}`;

    // Shows some of the floors one after the other.
    const shows = (from, to, duration, delay = 0) => {
      const cells = Array.from({ length: to - from + 1 }, (_, index) => ({ transform: `translateY(${-(from + index) * 34 * k * u}px)`, easing: "step-end" }));
      move(find(".digits"), [...cells, cells[cells.length - 1]], { duration, delay });
    };
    const passes = (part, duration, iterations, down = false) => {
      const way = [{ opacity: 1, transform: "none" }, { opacity: 1, transform: `translateY(${-STOREY * u}px)` }];
      move(find(part), down ? way.reverse() : way, { duration, iterations });
    };
    const comes = (part, from, to, duration, easing = "linear") => move(find(part), [{ opacity: 1, transform: `translateY(${from * u}px)` }, { opacity: 1, transform: `translateY(${to * u}px)` }], { duration, easing });
    const lying = `translate(${-6 * k * u}px, ${52 * k * u}px) rotate(-90deg)`;
    const ceiling = `translate(${3 * k * u}px, ${-40 * k * u}px) rotate(-196deg)`;
    const rises = (duration, from = "none") => move(find(".rider"), [{ transform: from }, { transform: `translate(0, ${-22 * k * u}px) rotate(-60deg)`, offset: 0.35 }, { transform: ceiling }], { duration, easing: "ease-out" });
    const lands = () => {
      move(find(".cabin"), [{ transform: "scale(1.1, .74)" }, { transform: "scale(.96, 1.06) rotate(1deg)", offset: 0.4 }, { transform: "rotate(-3deg)" }], { duration: 330, easing: "ease-out" });
      move(find(".rider"), [{ transform: ceiling }, { transform: `${lying} scale(.6, 1.25)`, offset: 0.35 }, { transform: lying }], { duration: 420, easing: "ease-in" });
      move(find(".all"), [4, -3, 2, -1, 0].map((by) => ({ transform: `translateY(${by * 0.7 * u}px)` })), { duration: 300 });
      for (let index = 0; index < 8; index += 1) move(find(`.d${index}`), [{ opacity: 0.95, transform: "scale(.3)" }, { opacity: 0, transform: `translate(${(index % 2 ? 1 : -1) * (9 + index * 3) * u}px, ${-(3 + (index % 3) * 6) * u}px) scale(1.5)` }], { duration: 800 + index * 40, easing: "ease-out" });
      sound("impact");
    };
    const speaks = (part, after, laughs = true) => {
      later(after, () => sound("arrives", 0.7));
      move(find(part), [{ opacity: 0, transform: "scale(.2)" }, { opacity: 1, transform: "scale(1.1)", offset: 0.6 }, { opacity: 1, transform: "none" }], { duration: 240, delay: after + 250 });
      if (laughs && !still) later(after + 650, () => sound("crowd-laugh.mp3", 0.8));
    };

    // Up with music, a moment of silence, and down.
    shows(0, 2, ARRIVES);
    passes(".shaft", ARRIVES / 2, 2, true);
    move(find(".rider"), [0, -1, 0, -1, 0, -1, 0].map((by) => ({ transform: `translateY(${by * 4 * k * u}px) rotate(${by * 3}deg)` })), { duration: ARRIVES });
    later(60, () => sound("muzak", 0.55));
    later(ARRIVES, () => sound("arrives", 0.6));
    soon(SNAPS, () => {
      sound("snaps", 0.9);
      move(find(".rope"), [{ opacity: 1, transform: "none" }, { opacity: 1, transform: `translateY(${-height * u}px) rotate(9deg)` }], { duration: 260, easing: "ease-in" });
      move(find(".cabin"), [{ transform: "none" }, { transform: `translateY(${1.5 * u}px) rotate(1.5deg)`, offset: 0.4 }, { transform: "none" }], { duration: 260 });
      move(find(".rider"), [{ transform: "none" }, { transform: `translateY(${-14 * k * u}px)`, offset: 0.4 }, { transform: "none" }], { duration: 300 });
    });
    soon(DROPS, () => {
      sound("plunges", 0.8);
      shows(3, 8, IMPACT - DROPS);
      passes(".shaft", 110, 6);
      rises(520);
    });
    if (!still) later(IMPACT - 90, () => comes(".ground", height, 0, 90));
    return () => {
      if (still) comes(".ground", 0, 0, 1);
      shows(9, 9, 1);
      if (far) {
        // Right through it, and through everything below.
        comes(".ground", 0, -height, 90);
        comes(".deeper", height, 0, 90);
        soon(90, () => passes(".deeper", 100, 5));
        shows(10, 12, 600);
        sound("digs");
        soon(640, () => {
          for (const part of [".there", ".before", ".roo"]) move(find(part), [{ opacity: 1 }, { opacity: 1 }], { duration: 10 });
          move(find(".cabin"), [{ transform: `translateY(${240 * k * u}px)` }, { transform: `translateY(${240 * k * u}px)` }], { duration: 10 });
        });
        soon(1000, () => move(find(".before"), [0, 1, 0, 1, 0, 1, 0].map((by) => ({ opacity: 1, transform: `translateY(${-by * 0.8 * u}px)` })), { duration: 240 }));
        soon(1200, () => {
          sound("surfaces");
          shows(13, 13, 1);
          move(find(".cabin"), [{ transform: `translateY(${240 * k * u}px)` }, { transform: `translateY(${-26 * u}px) rotate(5deg)`, offset: 0.6, easing: "ease-in" }, { transform: "none" }], { duration: 460, easing: "ease-out" });
          move(find(".roo"), [{ opacity: 1, transform: "none" }, { opacity: 1, transform: `translateY(${-9 * u}px) rotate(-6deg)`, offset: 0.5 }, { opacity: 1, transform: "none" }], { duration: 420, easing: "ease-in-out" });
        });
        soon(1660, lands);
        speaks(".last", 2000);
        return;
      }
      lands();
      if (cellar) {
        // He begins, and then the floor gives way.
        move(find(".short"), [{ opacity: 0, transform: "scale(.2)" }, { opacity: 1, transform: "none", offset: 0.25 }, { opacity: 1, transform: "none", offset: 0.98 }, { opacity: 0, transform: "none" }], { duration: 850, delay: 550 });
        later(1150, () => sound("digs", 0.7));
        soon(1420, () => {
          shows(10, 10, 1);
          comes(".ground", 0, -height, 260, "ease-in");
          comes(".deeper", height, 0, 260, "ease-in");
          rises(240, lying);
        });
        soon(1680, () => {
          shows(11, 11, 1);
          lands();
        });
        speaks(".last", 2150);
        return;
      }
      // The rest of the rope follows.
      move(find(".coil"), [{ opacity: 1, transform: `translateY(${-height * u}px)` }, { opacity: 1, transform: "scale(1.1, .8)", offset: 0.75 }, { opacity: 1, transform: "none" }], { duration: 340, delay: 520, easing: "ease-in" });
      later(760, () => sound("coils", 0.7));
      speaks(".last", 1050);
    };
  },
};
