/*
 * Three darts in the wall: this time the last one hits the screen. The glass cracks, the scoreboard hangs askew,
 * nobody breathes, and a plaster fixes it, for as long as plasters do. The second time it takes two of them, and the
 * third time the glass falls.
 */

import { dies, Sheet } from "./noises.js";
import { box, circle, line, PLAIN, text } from "./parts.js";
import { chanceOf, drawing, layer, laid } from "./scene-parts.js";
import { drawnTable } from "./table.js";

// When the dart hits, and when the glass falls, in milliseconds.
const HITS = 260;
const FALLS = 1450;
const dot = ([x, y]) => `${x.toFixed(1)} ${y.toFixed(1)}`;
const wholeSvg = ({ width, height }, what, more = "") => `<svg viewBox="0 0 ${width.toFixed(1)} ${height.toFixed(1)}" ${more}>${what}</svg>`;

// The cracks from the hole outwards, in three steps: lines of light with a dark edge, and between some of them
// glass that breaks the light in another way.
function cracksFrom([x, y], place, chance, wide) {
  const rays = Array.from({ length: 11 }, (_, index) => {
    const angle = ((index + chance(-0.32, 0.32)) * Math.PI * 2) / 11;
    const [cos, sin] = [Math.cos(angle), Math.sin(angle)];
    const long = wide * chance(0.55, 1.25);
    const points = [[x, y]];
    for (let gone = 2.4; gone < long; gone += chance(3.5, 8) * (1 + gone / 60)) {
      const aside = chance(-1, 1) * Math.min(2.6, 0.35 + gone * 0.05);
      points.push([x + cos * gone - sin * aside, y + sin * gone + cos * aside]);
    }
    return points;
  });
  const beside = (index) => rays[(index + 1) % rays.length];
  const shines = rays.map((ray, index) => {
    const [from, to] = chance() < 0.5 ? [0, 2] : [1, 4];
    const clear = chance(-0.1, 0.26).toFixed(2);
    return clear > 0 ? `<path d="M${[ray[from], ray[to], beside(index)[to], beside(index)[from]].map(dot).join("L")}Z" fill="#fff" stroke="none" opacity="${clear}"/>` : "";
  });
  const along = (start, end) => rays.map((ray) => ray.slice(start, end)).filter((ray) => ray.length > 1).map((ray) => `M${ray.map(dot).join("L")}`).join("");
  // From ray to ray, as in a web.
  const across = (...rings) => rings.map((ring) => rays.map((ray, index) => (chance() < 0.7 ? `M${dot(ray[ring])}L${dot(beside(index)[ring])}` : "")).join("")).join("");
  const lit = (d, thick) => `<path d="${d}" stroke="#05070c" stroke-width="${thick * 2.6}" opacity=".55" transform="translate(.25 .35)"/><path d="${d}" stroke="#eef6ff" stroke-width="${thick}"/>`;
  const steps = [
    shines.join("") + lit(along(0, 4) + across(1, 2), 0.42) + `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="1.5" fill="#05070c" stroke="#eef6ff" stroke-width=".4"/>`,
    lit(along(3, 7) + across(3, 4), 0.3),
    lit(along(6), 0.22),
  ];
  return steps.map((what, step) => `<div class="full step" style="animation-delay:${HITS + [0, 330, 720][step]}ms">${wholeSvg(place, what, 'fill="none" stroke-linejoin="round" stroke-linecap="round"')}</div>`).join("");
}

const strip = (words, name) =>
  layer(
    drawing(
      box(-150, -40, 300, 80, 40, "#eebb88") + box(-96, -40, 192, 80, 2, "#ffe0bd", 'stroke="#c98f5c"') +
        [-128, -112, 112, 128].map((x) => [-20, 0, 20].map((y) => circle(x, y, 3.2, "#c98f5c", PLAIN)).join("")).join("") +
        text(words, 0, 12, Math.min(40, 330 / (words.length + 1)).toFixed(1), "#5b3414", 'text-anchor="middle"'),
      [-155, -45, 310, 90]
    ),
    { width: 62, height: 18, name: `strip ${name}` }
  );

const closed = (lines) =>
  layer(
    drawing(
      line("M-80 -62L0 -112L80 -62", "#d8c7a4", 5) + circle(0, -113, 7, "#8b93a1") + box(-150, -64, 300, 138, 8, "#f4e7c8") +
        lines.map((words, index) => text(words, 0, -22 + index * 40, 35, index === lines.length - 1 ? "#c1121f" : "#1d2433", 'text-anchor="middle"')).join(""),
      [-156, -124, 312, 204]
    ),
    { width: 64, height: 42, name: "notice" }
  );

// The screen in pieces: a grid whose corners were moved a little, each piece with its part of the scoreboard.
function piecesOf(place, chance, screen) {
  const { width, height, upright } = place;
  const [across, down] = upright ? [3, 5] : [5, 3];
  const moved = (index, count) => (index % count ? index + chance(-0.34, 0.34) : index);
  const corners = Array.from({ length: down + 1 }, (_, row) => Array.from({ length: across + 1 }, (__, column) => [(width / across) * moved(column, across), (height / down) * moved(row, down)]));
  return corners.slice(1).flatMap((below, row) =>
    below.slice(1).map((corner, column) => {
      const edge = [corners[row][column], corners[row][column + 1], corner, below[column]];
      const [xs, ys] = [edge.map(([x]) => x), edge.map(([, y]) => y)];
      const [left, top] = [Math.min(...xs), Math.min(...ys)];
      const [wide, high] = [Math.max(...xs) - left, Math.max(...ys) - top];
      const cut = edge.map(([x, y]) => `${((100 * (x - left)) / wide).toFixed(1)}% ${((100 * (y - top)) / high).toFixed(1)}%`).join(",");
      const d = `M${edge.map(dot).join("L")}Z`;
      const shine = `<path d="${d}" fill="#fff" opacity="${(0.03 + (0.09 * (left + top)) / (width + height)).toFixed(2)}"/><path d="${d}" fill="none" stroke="#dcecff" stroke-width=".4" opacity=".8"/>`;
      const drawn = `<svg viewBox="${[left, top, wide, high].map((value) => value.toFixed(2)).join(" ")}" preserveAspectRatio="none">${screen}${shine}</svg>`;
      return layer(drawn, { width: wide.toFixed(2), height: high.toFixed(2), name: "piece", more: `${laid(left, top)}clip-path:polygon(${cut})` });
    })
  );
}

function bricks(place, [x, y], chance) {
  const row = (at) => Array.from({ length: Math.ceil(place.width / 14) + 1 }, (_, column) => `<rect x="${column * 14 - (at % 2) * 7}" y="${at * 6}" width="13.3" height="5.3" rx=".5" fill="${["#9c4a36", "#a9533d", "#8f4331", "#b05c44"][Math.floor(chance(0, 3.99))]}"/>`).join("");
  return `<div class="full wall">${wholeSvg(place, Array.from({ length: Math.ceil(place.height / 6) }, (_, at) => row(at)).join("") + `<ellipse cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" rx="3" ry="2.6" fill="#1a0d09"/>`)}</div>`;
}

export const crack = {
  name: "crack",
  // Not for a visit that somebody let pass: there, no dart has hit anything.
  suits: (fact, { beds }) => beds?.length === 3,
  words: {
    crack_1: ["Good as new.", "Geht noch.", "Como nuevo.", "Comme neuf.", "Kan nog net.", "Jak nowa."],
    crack_2: ["Still good.", "Geht immer noch.", "Aún aguanta.", "Ça tient encore.", "Kan nog steeds.", "Jeszcze działa."],
    crack_3: ["No picture.|No sound.|No points.", "Kein Bild.|Kein Ton.|Kein Treffer.", "Sin imagen.|Sin sonido.|Sin puntos.", "Pas d’image.|Pas de son.|Pas de points.", "Geen beeld.|Geen geluid.|Geen punten.", "Brak obrazu.|Brak dźwięku.|Brak punktów."],
  },
  ms: 5000,
  punch: 2100,
  noises: {
    whoosh: () => new Sheet(0.3, 3).hiss(0, 0.28, (gone) => 500 + 2600 * gone, (gone) => gone ** 2, 2),
    crack: () => new Sheet(1.1, 7).tone(0, 0.16, 150, 55, 0.9).cracks(0, 0.03, 8, 1.5).cracks(0, 0.42, 34, 1.2).glass(0.01, 0.35, 26, 0.13),
    creak: () => {
      const sheet = new Sheet(0.8, 11);
      for (let at = 0; at < 0.7; at += sheet.chance(0.018, 0.048)) sheet.hiss(at, 0.02, () => 700 + 1300 * at, dies(0.9 - at / 2), 6);
      return sheet.cracks(0.2, 0.5, 9, 0.7);
    },
    drop: () => new Sheet(0.5, 23).tone(0, 0.09, 420, 260, 0.6).cracks(0, 0.02, 3, 0.7).tone(0.17, 0.07, 520, 330, 0.35).tone(0.29, 0.05, 610, 420, 0.2),
    // A plaster and a flat hand, and the plaster that comes off again.
    slap: () => new Sheet(0.35, 29).hiss(0, 0.13, () => 1500, dies(2.2, 3)).tone(0, 0.12, 210, 110, 0.8).hiss(0.02, 0.1, () => 3800, dies(0.6)),
    rip: () => new Sheet(0.45, 73).hiss(0, 0.42, (gone) => 1200 + 2600 * gone, (gone) => 0.4 + gone, 2),
    shatter: () => new Sheet(2.2, 19).tone(0, 0.35, 120, 38, 1).hiss(0, 0.5, () => 2600, dies(1.2)).cracks(0, 0.3, 40, 1.2).glass(0, 1.5, 150, 0.12, 1.6).glass(0.9, 1, 30, 0.08),
    wood: () => new Sheet(0.9, 31).tone(0, 0.09, 330, 240, 0.8).hiss(0, 0.03, () => 1200, dies(1)).tone(0.3, 0.16, 640, 760, 0.12, { fall: 1 }).tone(0.62, 0.18, 760, 640, 0.09, { fall: 1 }),
  },
  css: `
    .crack .step { opacity: 0; animation: step 30ms linear forwards; }
    @keyframes step { to { opacity: 1; } }
    .crack.still .step { opacity: 1; }
    .crack .comes { animation: thrown ${HITS}ms cubic-bezier(.6,0,1,.7) both, trembles .5s ease-out ${HITS}ms both; }
    @keyframes thrown { from { transform: translate(calc(var(--u) * 46), calc(var(--u) * 58)) scale(7) rotate(24deg); opacity: .2; } 25% { opacity: 1; } }
    @keyframes trembles { 0% { transform: rotate(-9deg); } 20% { transform: rotate(7deg); } 40% { transform: rotate(-5deg); } 60% { transform: rotate(3deg); } 80% { transform: rotate(-1.5deg); } }
    .crack .strip { left: calc(var(--u) * -31); top: calc(var(--u) * -9); opacity: 0; transform-origin: 9% 50%; }
    .crack .strip.under { transform-origin: 50% 50%; }
    .crack .wall { background: #6d3327; opacity: 0; }
    .crack .piece { will-change: transform; }
    .crack .notice { left: calc(50% - var(--u) * 32); top: calc(50% - var(--u) * 21); transform-origin: 50% 4%; opacity: 0; }
  `,
  play(place, { visit, seat }, { main, t, table, round }) {
    const { stage, width, height, upright, u, still, hero, later, move, sound } = place;
    const chance = chanceOf(visit * 7919 + seat * 104729);
    const breaks = round > 2;
    const hole = [width * (upright ? 0.5 : chance(0.52, 0.66)), height * chance(0.36, 0.46)];
    // The dart of the player in the glass: its tip is in the hole, and it leans to whoever threw it.
    const dart = `<div class="part dart" style="${laid(...hole)}"><div class="part comes"><div class="part leaves">${layer(drawing(`<g transform="rotate(28)">${hero("#e5383b", { eyes: "dizzy", mouth: "wave" })}</g>`, [-20, -110, 100, 120]), { width: 30, height: 36, more: laid(-6, -33) })}</div></div></div>`;
    const strips = `<div class="part" style="${laid(...hole)}">${round > 1 ? strip("", "under") : ""}${strip(t(`scene_crack_${round}`), "over")}</div>`;
    stage.innerHTML =
      (breaks ? `${bricks(place, hole, chance)}<div class="full pieces" style="opacity:0">${piecesOf(place, chance, drawnTable(place, table())).join("")}</div>` : "") +
      `<div class="full glass">${cracksFrom(hole, place, chance, breaks ? 90 : 44 + 8 * round)}</div>` +
      (breaks ? "" : strips) + dart + (breaks ? closed(t("scene_crack_3").split("|")) : "");
    sound("whoosh", 0.6);
    later(HITS - 20, () => sound("crack", 1.2));
    later(HITS + 330, () => sound("creak", 0.6));
    // The scoreboard gets the blow, and hangs askew from then on.
    const askew = { transform: `translateY(${u * 0.9}px) rotate(1.5deg)` };
    if (!still) move(main, [{ transform: "none" }, { transform: `translate(${-u * 1.6}px, ${-u * 1.2}px) rotate(-1.4deg)`, offset: 0.12 }, { transform: `translate(${u}px, ${u * 0.8}px) rotate(1.9deg)`, offset: 0.3 }, { transform: `translate(${-u * 0.5}px, 0) rotate(.7deg)`, offset: 0.55 }, askew], { duration: 620, delay: HITS });
    return breaks ? this.shatters(place, hole, chance) : this.holds(place, hole, askew, { main, two: round > 1 });
  },

  // A plaster on it, or two, and for a moment everything is fine.
  holds({ height, u, still, find, later, move, sound }, [, y], askew, { main, two }) {
    const falls = [{ transform: "none", easing: "cubic-bezier(.5,0,.9,.5)" }, { transform: `translate(${u * 5}px, ${(height - y + 40) * u}px) rotate(200deg)` }];
    const drops = () => {
      sound("drop", 0.8);
      move(find(".leaves"), falls, { duration: 520 });
    };
    if (still) drops();
    else later(1600, drops);
    const slaps = (part, turn, delay) => {
      later(delay + 90, () => sound("slap", 1.2));
      move(part, [{ opacity: 0, transform: `rotate(${turn - 16}deg) scale(2.6)` }, { opacity: 1, transform: `rotate(${turn}deg) scale(.94)`, offset: 0.6 }, { opacity: 1, transform: `rotate(${turn}deg)` }], { duration: 190, delay, easing: "ease-in" });
    };
    return () => {
      if (two) slaps(find(".under"), 38, 0);
      slaps(find(".over"), -11, two ? 260 : 0);
      if (still) return;
      move(main, [askew, { transform: "rotate(-.5deg)", offset: 0.5 }, { transform: "none" }], { duration: 260, delay: 130 });
      later(1750, () => {
        sound("rip", 0.5);
        move(find(".over"), [{ opacity: 1, transform: "rotate(-11deg)" }, { opacity: 1, transform: "rotate(84deg)", offset: 0.45 }, { opacity: 1, transform: "rotate(58deg)", offset: 0.65 }, { opacity: 1, transform: "rotate(74deg)", offset: 0.85 }, { opacity: 1, transform: "rotate(68deg)" }], { duration: 900, easing: "ease-in" });
      });
    };
  },

  // No plaster helps: the pieces fall, those at the hole first, and behind them is a wall.
  shatters({ stage, width, height, u, still, find, later, move, sound }, hole, chance) {
    const falls = () => {
      for (const [part, clear] of [[".pieces", 1], [".wall", 1], [".glass", 0], [".dart", 0]]) find(part).style.opacity = clear;
      sound("shatter", 1.2);
      for (const part of stage.querySelectorAll(".piece")) {
        const [x, y] = ["left", "top"].map((side) => Number(part.style[side].match(/[\d.]+/)[0]));
        const far = Math.hypot(x + 12 - hole[0], y + 12 - hole[1]) / Math.hypot(width, height);
        move(part, [{ transform: "none", easing: "cubic-bezier(.45,0,.9,.55)" }, { transform: `translate(${chance(-9, 9) * u}px, ${height * 1.25 * u}px) rotate(${chance(-65, 65)}deg)` }], { duration: chance(620, 860), delay: far * 520 + (1 - y / height) * 120 });
      }
    };
    if (still) falls();
    else later(FALLS, falls);
    later(HITS + 760, () => sound("creak", 0.8));
    return () => {
      later(260, () => sound("wood"));
      move(find(".notice"), [{ opacity: 0, transform: `translateY(${-height * 0.7 * u}px) rotate(-12deg)` }, { opacity: 1, transform: "rotate(9deg)", offset: 0.3 }, { opacity: 1, transform: "rotate(-6deg)", offset: 0.52 }, { opacity: 1, transform: "rotate(3.5deg)", offset: 0.74 }, { opacity: 1, transform: "rotate(-2deg)" }], { duration: 1100, delay: 200, easing: "ease-out" });
    };
  },
};
