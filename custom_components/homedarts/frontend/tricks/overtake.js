/*
 * The lead, after three visits behind: a race, and the player comes from behind on a snail. The cars of the others
 * break down right before the line, and past them it creeps, for the camera that measures how fast it was. The second
 * time the snail has a rocket, and the third time it wins from far behind, by an eye.
 */

import { dies, Sheet } from "./noises.js";
import { arms, at, box, circle, dart, face, GOLD, GREY, INK, line, path, PLAIN, puff, RED, swing, text, times, turn, WHITE } from "./parts.js";
import { drawing, layer, laid, safe } from "./scene-parts.js";
import { backdrop } from "./scene-ways.js";

// How far the road goes by, and when the cars have stopped.
const ROAD = 230;
const HALTS = 1500;
const LACK = ["#3a86ff", "#2a9d5b", "#9b5de5"];

// A racing car with its driver, and the name of whoever drives it on its side. Its wheels turn until it stops.
const tyre = (x) => at(x, -15, circle(0, 0, 16, "#2b3140", 'stroke-width="5"') + turn(circle(0, 0, 8, GREY, 'stroke-width="3"') + line("M0 -7V7M-7 0H7", INK, 2.5), { takes: 0.25, count: HALTS / 250 }));
const short = (name) => ([...name].length > 11 ? `${[...name].slice(0, 10).join("")}…` : name);
const AMAZED = face({ size: 4.6, look: [-1, 0.6], mouth: "oh" });
const racer = (name, color, amazed) => {
  const driver = dart(color, { arms: arms([-16, -20], [24, -26]), features: amazed ? AMAZED : `<g class="before">${face({ size: 4.6, look: [1, 0], mouth: "grin" })}</g><g class="after">${AMAZED}</g>`, hat: path("M-15 9Q-17 -13 0 -13T15 9H6V2H-15Z", color) });
  return (
    at(-14, -20, driver, 0, 0.8) + path("M-96 -14L-92 -52H-72L-64 -36H12Q22 -58 40 -56L48 -36Q86 -34 94 -14Q92 -6 80 -6H-88Q-96 -6 -96 -14Z", color, 'stroke-width="5"') + path("M-104 -66H-70V-54H-104Z", color) + path("M18 -36L36 -52L42 -36Z", "#cfeeff") + tyre(-60) + tyre(58) +
    box(-46, -34, 84, 25, 5, WHITE, 'stroke-width="3"') + text(safe(name), -4, -14, Math.min(22, 128 / [...name, 1].length).toFixed(1), INK, 'text-anchor="middle"')
  );
};

// The snail, with room for one on its house.
const eyeOf = (x, y) => circle(x, y, 10, WHITE, 'stroke-width="4"') + circle(x + 3, y, 4.5, INK, PLAIN);
const SLIME = "#c9e07a";
const snail = (rider, rocket = "") =>
  at(-10, -58, rider, 0, 0.82) + rocket + line("M56 -44L48 -74", INK, 10) + line("M56 -44L48 -74", SLIME, 4) + eyeOf(47, -78) + line("M66 -42L74 -72", INK, 10) + line("M66 -42L74 -72", SLIME, 4) + `<g class="near">${eyeOf(75, -76)}</g>` +
  path("M-84 0Q-60 -18 -30 -18H26Q38 -20 40 -36Q44 -56 62 -54Q82 -52 78 -30Q74 0 48 0Z", SLIME, 'stroke-width="5"') + line("M66 -26Q73 -22 76 -28", INK, 4) +
  circle(-10, -36, 35, "#d9773f", 'stroke-width="5"') + line("M18 -30Q14 -58 -12 -58T-36 -32T-12 -12T6 -32T-12 -46T-22 -32T-10 -26", "#7f3d1d", 5);
const ROCKET = at(-58, -62, path("M-34 -13H26Q42 -10 50 0Q42 10 26 13H-34Z", RED, 'stroke-width="5"') + path("M-34 -13L-46 -24V24L-34 13Z", "#8b93a1", 'stroke-width="5"') + box(-6, -13, 9, 26, 0, WHITE, 'stroke-width="3"') + line("M22 13L30 26M-16 13L-14 28", INK, 5));
const BLAST = path("M0 -20Q-60 -44 -120 -26Q-104 -14 -176 -6Q-120 0 -190 12Q-116 14 -124 30Q-60 42 0 20Z", "#ff8a3d", 'stroke-width="5"') + path("M0 -12Q-50 -24 -84 -12Q-70 -6 -120 2Q-70 6 -78 16Q-40 22 0 12Z", GOLD, PLAIN) + path("M0 -6Q-30 -10 -50 0Q-30 8 0 6Z", WHITE, PLAIN);

// Black and white, for the line, its banner and the photo.
const checks = (x, y, across, down, size) =>
  box(x, y, across * size, down * size, 0, WHITE, PLAIN) + path(times(across * down, (index) => ((index % across) + Math.floor(index / across)) % 2 ? `M${(x + (index % across) * size).toFixed(1)} ${(y + Math.floor(index / across) * size).toFixed(1)}h${size}v${size}h${-size}Z` : ""), INK, PLAIN);

// What the camera at the line has seen, and how fast it was. Two pictures: the snail, or only its eye.
const photo = (lines, seen, wide) =>
  layer(
    drawing(
      box(-134, -140, 268, 276, 4, WHITE, 'stroke-width="6"') + `<svg x="-118" y="-124" width="236" height="150" viewBox="-118 -124 236 150">${box(-118, -124, 236, 150, 0, "#9fdcff", PLAIN)}${box(-118, -8, 236, 40, 0, "#6b7487", PLAIN)}${at(72, 0, checks(-9, -124, 2, 17, 9))}${seen}</svg>` + box(-118, -124, 236, 150, 0, "none", 'stroke-width="5"') +
        circle(-100, -108, 8, RED, 'stroke-width="3"') + lines.map((one, index) => text(one, 0, 70 + index * 42, Math.min(44, 410 / Math.max(...lines.map((words) => words.length))).toFixed(1), INK, 'text-anchor="middle"')).join(""),
      [-140, -146, 280, 288]
    ),
    { width: wide, height: (wide * 288) / 280, name: "photo" }
  );
const FAST = times(5, (index) => line(`M${-112 + (index % 2) * 10} ${-100 + index * 22}h34`, WHITE, 5));

export const overtake = {
  name: "overtake",
  // Only where somebody is there to be overtaken.
  suits: () => true,
  words: {
    overtake_1: ["3 miles an hour.|Good enough.", "Tempo 3.|Reicht.", "A 3 por hora.|Suficiente.", "3 à l’heure.|Ça suffit.", "3 per uur.|Genoeg.", "5 km/h.|Wystarczy."],
    overtake_2: ["With the turbo:|4 miles an hour.", "Mit Turbo:|Tempo 4.", "Con turbo:|a 4 por hora.", "Avec le turbo :|4 à l’heure.", "Met turbo:|4 per uur.", "Z turbo|6 km/h."],
    overtake_3: ["Won|by an eye.", "Gewonnen um|eine Augenlänge.", "¡Ganado|por un ojo!", "Gagné|d’un œil.", "Gewonnen met|één ooglengte.", "Wygrana|o oko."],
  },
  ms: 6200,
  punch: 3400,
  noises: {
    motors: () => new Sheet(1.6, 227).tone(0, 1.5, 190, 60, 0.5, { fall: 0.5, shape: (turned) => ((turned / Math.PI) % 2) - 1 }).tone(0, 1.5, 285, 88, 0.3, { fall: 0.5, shape: (turned) => ((turned / Math.PI) % 2) - 1 }).hiss(0, 1.4, () => 900, dies(0.4)),
    coughs: () => {
      const sheet = new Sheet(0.9, 229);
      for (const [start, loudness] of [[0, 1], [0.14, 0.7], [0.36, 0.9], [0.66, 0.5]]) sheet.tone(start, 0.09, 110, 55, loudness).hiss(start, 0.12, () => 700, dies(0.8 * loudness));
      return sheet;
    },
    creeps: () => {
      const sheet = new Sheet(1.6, 233);
      for (const start of [0, 0.35, 0.7, 1.05]) sheet.tone(start, 0.22, 150, 310, 0.5).hiss(start + 0.1, 0.16, (gone) => 500 + 900 * gone, dies(0.5), 3);
      return sheet;
    },
    fuse: () => new Sheet(0.6, 239).hiss(0, 0.55, () => 5200, (gone) => 0.3 + 0.3 * gone, 1).cracks(0, 0.5, 26, 0.4),
    rocket: () => new Sheet(1.8, 241).tone(0, 0.5, 70, 40, 0.9).hiss(0, 1.7, (gone) => 900 - 500 * gone, dies(1.3, 0.6)),
    stretches: () => new Sheet(0.6, 251).tone(0, 0.5, 180, 1500, 0.6, { fall: 0.2, shape: (turned) => Math.sin(turned + 1.5 * Math.sin(turned / 30)) }),
    shutter: () => new Sheet(0.4, 257).cracks(0, 0.01, 5, 1).hiss(0.01, 0.06, () => 3400, dies(1)).cracks(0.13, 0.01, 5, 0.8).tone(0.15, 0.2, 2600, 2900, 0.12),
  },
  css: `
    .overtake .after, .overtake .smoke, .overtake .flame, .overtake .flash, .overtake .stalk, .overtake .far, .overtake .photo { opacity: 0; }
    .overtake .flash { background: #fff; }
    .overtake .flame { transform-origin: 100% 50%; }
    .overtake .stalk { transform-origin: 0 50%; border: solid #1d2433; border-width: calc(var(--u) * .7) 0; background: ${SLIME}; box-sizing: border-box; }
  `,
  play(place, _fact, { t, round, table }) {
    const { stage, width, height, upright, u, still, hero, find, later, move, sound } = place;
    const [burns, sees] = [round === 2, round > 2];
    // The cars are on the lane behind, the snail on the one in front, and `goal` is the line across both.
    const [back, front] = upright ? [height * 0.68, height * 0.68 + 20] : [height - 24, height - 8];
    const goal = width - (upright ? 14 : 18);
    const k = upright ? 0.19 : 0.2;
    const others = table().rows.filter(({ on }) => !on).slice(0, upright ? 2 : 3).map(({ name }) => short(name));
    const stands = (what, [left, top, wide, high], x, y, name = "") => layer(drawing(what, [left, top, wide, high]), { width: wide * k, height: high * k, name, more: laid(x + left * k, y + top * k) });
    const rider = hero("#e5383b", { mouth: "grin", look: [1, 0], arms: arms([-20, -16], [26, -30]) });
    const before = (index) => goal - 21.5 - index * 41;
    const cars = others.map((name, index) => `<div class="part car">${stands(swing(racer(name, LACK[index]), { y: -3, takes: 0.12, count: 10 }), [-108, -106, 206, 112], before(index), back)}${stands(puff(0, 0, 13, "#8d97a8") + puff(16, -12, 17, "#aab4c4") + puff(-4, -26, 14, "#c6cedb"), [-24, -46, 64, 64], before(index) + 14, back - 7, `smoke s${index}`)}</div>`).join("");
    const trees = times(8, (index) => `<g transform="translate(${14 + index * 46} ${(back - 7 - (index % 2) * 2).toFixed(1)}) scale(${1 - (index % 3) * 0.15})">${box(-1.4, -8, 2.8, 8, 0.4, "#7a4b2a", PLAIN)}${index % 2 ? path("M-7 -6L0 -24L7 -6Z", "#2f8f57", PLAIN) : circle(0, -14, 8, "#4fae5a", PLAIN)}</g>`);
    const long = ROAD + width + 20;
    const lane = (back + front) / 2 + 1;
    const line2 = `<g transform="translate(${ROAD + goal} 0) skewX(-14) translate(${(lane * 0.25).toFixed(1)} 0)">${checks(-3, back - 5, 2, Math.ceil((front - back + 12) / 3), 3)}</g>`;
    const track =
      trees + box(-4, back - 6, long + 8, front - back + 13, 0, "#6b7487", PLAIN) + line(`M-4 ${back - 6}H${long + 4}M-4 ${front + 7}H${long + 4}`, WHITE, 1.2) + path(times(Math.ceil(long / 16), (index) => `M${index * 16} ${lane - 0.8}h8v1.600h-8Z`), WHITE, PLAIN) + line2;
    const arch = (x, what) => `<div class="part" style="${laid(ROAD + x, 0)}">${what}</div>`;
    const tall = upright ? 46 : 42;
    const gate = arch(goal, layer(drawing(box(-5, 0, 10, tall * 5, 0, RED, 'stroke-width="4"'), [-8, 0, 16, tall * 5]), { width: 3.2, height: tall, more: laid(1.6, back - 5 - tall) }) + layer(drawing(checks(0, 0, 9, 3, 12) + box(0, 0, 108, 36, 0, "none", 'stroke-width="5"'), [-3, -3, 114, 42]), { width: 23, height: 8.5, more: laid(-10, back - 5 - tall) }));
    const wide = upright ? 82 : 66;
    const stays = 14;
    const [from, eyes] = [stays + 75 * k, front - 76 * k];
    const lines = t(`scene_overtake_${round}`).split("|");
    const seen = sees
      ? at(-92, 22, racer([...others, ""][0], LACK[0], true), 0, 1.15) + line("M-120 -60Q-20 -84 84 -66", INK, 15) + line("M-120 -60Q-20 -84 84 -66", SLIME, 7) + at(92, -66, eyeOf(0, 0), 0, 1.5)
      : FAST + at(-14, 14, snail(rider, burns ? ROCKET : ""), -4, 0.92);
    stage.innerHTML =
      `<div class="full fades" style="background:linear-gradient(#6fc6ff, #e2f6ff 60%, #8ad06f 60%)">${backdrop(place, circle(width * 0.2, 12, 6, "#ffe36e", PLAIN) + path(`M-2 ${back - 6}V${back - 16}Q${width * 0.2} ${back - 30} ${width * 0.45} ${back - 15}T${width + 2} ${back - 18}V${height + 2}H-2Z`, "#8ad06f", PLAIN) + path(`M-2 ${front + 7}H${width + 2}V${height + 2}H-2Z`, "#79c35f", PLAIN))}</div>` +
      `<div class="full fades"><div class="part world">${layer(`<svg viewBox="0 0 ${long.toFixed(1)} ${height.toFixed(1)}" stroke-linejoin="round" stroke-linecap="round">${track}</svg>`, { width: long, height })}${gate}</div></div>` + cars +
      `<div class="part snail">${burns ? layer(drawing(BLAST, [-196, -48, 200, 94]), { width: 200 * k * 1.4, height: 94 * k * 1.4, name: "flame", more: laid(-104 * k - 196 * k * 1.4, -62 * k - 47 * k * 1.4) }) : ""}${stands(snail(rider, burns ? ROCKET : ""), [-112, -152, 204, 158], 0, 0)}</div>` +
      (sees ? `${layer("", { width: 100, height: 2.6, name: "stalk", more: laid(from, eyes - 1.3) })}${layer(drawing(eyeOf(0, 0), [-13, -13, 26, 26]), { width: 6, height: 6, name: "far", more: laid(from - 3, eyes - 3) })}` : "") +
      `<div class="part" style="${laid((width - wide) / 2, upright ? height * 0.07 : (height - (wide * 288) / 280) / 2)}">${photo(lines, seen, wide)}</div><div class="full flash"></div>`;

    const across = (x, more = "") => `translate(${(x * u).toFixed(1)}px, ${(front * u).toFixed(1)}px) ${more}`;
    // It draws itself together and stretches, with every step. Each leg: from where to where, in how many steps, from when on and how long.
    const creeps = (...legs) => {
      const start = legs[0][3];
      const lasts = legs[legs.length - 1][3] + legs[legs.length - 1][4] - start;
      const frames = legs.flatMap(([left, right, steps, begins, takes]) =>
        Array.from({ length: steps * 2 + 1 }, (_, index) => ({ transform: across(left + ((right - left) * index) / (steps * 2), index % 2 ? "scale(.9, 1.07)" : "scale(1.04, .98)"), offset: (begins - start + (takes * index) / (steps * 2)) / lasts }))
      );
      move(find(".snail"), frames, { duration: lasts, delay: start });
      for (const [, , , begins] of legs) later(begins, () => sound("creeps", 0.5));
    };
    const past = goal + 4;
    move(find(".world"), [{ transform: "none" }, { transform: `translateX(${-ROAD * u}px)` }], { duration: HALTS, easing: "cubic-bezier(.25,.3,.45,1)" });
    later(0, () => sound("motors", 0.5));
    stage.querySelectorAll(".car").forEach((car, index) => {
      const stops = HALTS - 220 + index * 130;
      move(car, [{ transform: `translateX(${-14 * u}px)` }, { transform: `translateX(${2 * u}px)`, offset: 0.6 }, { transform: "none" }], { duration: stops, easing: "ease-out" });
      move(car.querySelector(".before"), [{ opacity: 1 }, { opacity: 0 }], { duration: 30, delay: stops });
      move(car.querySelector(".after"), [{ opacity: 0 }, { opacity: 1 }], { duration: 30, delay: stops });
      move(car.querySelector(".smoke"), [{ opacity: 0, transform: "scale(.2)" }, { opacity: 0.95, transform: `translateY(${-3 * u}px)`, offset: 0.3 }, { opacity: 0, transform: `translateY(${-13 * u}px) scale(1.7)`, offset: 0.62 }, { opacity: 0, transform: "scale(.2)", offset: 0.63 }, { opacity: 0.9, transform: `translateY(${-4 * u}px)` }], { duration: 1500, delay: stops });
    });
    later(HALTS - 150, () => sound("coughs", 0.8));
    if (sees) {
      creeps([-24, stays, 3, HALTS - 100, 1150]);
      const stretches = 2800;
      const far = goal + 5 - from;
      move(find(".snail .near"), [{ opacity: 1 }, { opacity: 0 }], { duration: 10, delay: stretches });
      move(find(".stalk"), [{ opacity: 0, transform: "scaleX(.02)" }, { opacity: 1, offset: 0.02 }, { opacity: 1, transform: `scaleX(${((far + 1.5) / 100).toFixed(3)})`, offset: 0.7 }, { opacity: 1, transform: `scaleX(${(far / 100).toFixed(3)})` }], { duration: 480, delay: stretches, easing: "cubic-bezier(.5,0,.3,1)" });
      move(find(".far"), [{ opacity: 0, transform: "none" }, { opacity: 1, offset: 0.02 }, { opacity: 1, transform: `translateX(${(far + 1.5) * u}px)`, offset: 0.7 }, { opacity: 1, transform: `translateX(${far * u}px)` }], { duration: 480, delay: stretches, easing: "cubic-bezier(.5,0,.3,1)" });
      later(stretches, () => sound("stretches", 0.8));
    } else if (burns) {
      const half = goal - 50;
      creeps([-24, half, 4, HALTS - 200, 850], [half, past, 3, 2550, 850]);
      later(2150, () => sound("fuse", 0.6));
      // So much fire, and not a bit faster.
      move(find(".flame"), [{ opacity: 0, transform: "scale(.05, .2)" }, { opacity: 1, transform: "scale(1.25, 1.2)", offset: 0.2 }, { opacity: 1, transform: "scale(.95, .9)", offset: 0.45 }, { opacity: 1, transform: "scale(1.1, 1.05)", offset: 0.7 }, { opacity: 1, transform: "none" }], { duration: 700, delay: 2550 });
      later(2550, () => sound("rocket", 0.9));
    } else creeps([-24, past, 7, HALTS + 100, 1800]);
    return () => {
      later(0, () => sound("shutter"));
      move(find(".flash"), [{ opacity: 0 }, { opacity: 0.95, offset: 0.15 }, { opacity: 0 }], { duration: 420 });
      move(find(".photo"), [{ opacity: 0, transform: `translateY(${-height * 0.9 * u}px) rotate(-26deg)` }, { opacity: 1, transform: "rotate(4deg)", offset: 0.6 }, { opacity: 1, transform: "rotate(-5deg)", offset: 0.8 }, { opacity: 1, transform: "rotate(-3deg)" }], { duration: 620, delay: 380, easing: "ease-out" });
      if (still) return;
      later(700, () => sound("desk-cheer.mp3", 0.7));
      later(1300, () => sound("crowd-laugh.mp3", 0.6));
    };
  },
};
