/*
 * Each dart brings less than the one before: the three numbers go down a slide, one after the other. The last one gets
 * stuck half-way and looks around, until the first one has walked all the way up again and helps. The second time it
 * is a water slide, and the third time a ski jump with a jury.
 */

import { dies, Sheet } from "./noises.js";
import { box, circle, cloud, dart, INK, line, loud, oval, path, PLAIN, text, times, WHITE } from "./parts.js";
import { drawing, layer, laid, safe } from "./scene-parts.js";
import { backdrop, curveOf, flies, hops, journey, rides, settles } from "./scene-ways.js";

// When each number starts, how long it slides, and when the last one is stuck, in milliseconds.
const STARTS = [200, 720, 1180];
const SLIDES = 540;
const STUCK = 1780;
const PUSHED = 330;
const COLORS = ["#f2545b", "#ffb52e", "#8b5cf6"];
const NUMERAL = [-80, -140, 160, 146];

// What a dart was worth, by its bed.
const worth = (bed) => (bed === "BULL" ? 50 : (Number(bed.replace(/\D/g, "")) || 0) * ({ D: 2, T: 3 }[bed[0]] ?? 1));

const broad = (points) => 26 + 48 * String(points).length;

// A number on two feet, which looks out of its own top edge, in what one wears here.
const lens = (x) => circle(x, -108, 17, WHITE, 'stroke-width="5"') + `<g class="pupil">${circle(x, -108, 7.5, INK, PLAIN)}</g>`;
function numeral(points, color, wears) {
  const wide = broad(points);
  const arm = (side) => line(`M${side * (wide / 2 - 4)} -58L${side * (wide / 2 + 15)} -92`, INK, 7) + circle(side * (wide / 2 + 16), -96, 7, "#fff4dc", 'stroke-width="4"');
  return (
    arm(-1) + arm(1) + oval(-wide / 4, 0, 13, 7, INK, PLAIN) + oval(wide / 4, 0, 13, 7, INK, PLAIN) +
    box(-wide / 2, -102, wide, 101, 24, color, 'stroke-width="6"') + box(-wide / 2 + 8, -94, wide - 16, 26, 13, WHITE, `${PLAIN} opacity=".28"`) +
    `<g class="look">${lens(-17)}${lens(17)}</g>` + loud(points, 0, -21, 86) + (WORN[wears]?.(wide) ?? "")
  );
}
const WORN = {
  ring: (wide) => path(`M${-wide / 2 - 13} -20Q0 8 ${wide / 2 + 13} -20Q${wide / 2 + 18} -4 0 6T${-wide / 2 - 13} -20Z`, "#ff6fae", 'stroke-width="5"') + line(`M${-wide / 4} -9v12M${wide / 4} -9v12`, WHITE, 9),
  skis: () => line("M-64 5H56Q70 5 74 -7", "#1f6feb", 9) + line("M-58 -126L-66 -40M58 -126L66 -40", "#8b93a1", 4),
};

// Where everything is: the slide from its top to its end, the floor, and where the numbers land.
function spotsOf({ width, height, upright }, round, beds) {
  const ski = round > 2;
  // Side by side up to the right edge; on skis the first one flies furthest, and the last one falls where it stood.
  const landsOf = (sizes, falls) => {
    const wide = sizes.map((size, index) => (size * broad(worth(beds[index]))) / 102);
    if (falls) return [width - 3 - wide[0] / 2, width - 4 - wide[0] - wide[1] / 2, falls];
    return [width - wide[2] - wide[1] - wide[0] / 2, width - 1 - wide[2] - wide[1] / 2, width - 2 - wide[2] / 2];
  };
  // On a phone everything stands lower, and the sign has the room above.
  if (upright) {
    const floor = Math.round(height * 0.73 + 24);
    return { top: [21, floor - 78], end: ski ? [44, floor - 45] : [54, floor - 18], floor, lands: landsOf([23, 17, 13], ski && 40), sizes: [23, 17, 13], sign: [50, Math.max(-6, floor - 140), 84], tower: [73, floor - 68] };
  }
  const floor = Math.round(height - 7);
  return { top: [30, floor - 44], end: ski ? [57, floor - 25] : [78, floor - 7], floor, lands: landsOf([21, 16, 11.5], ski && 66), sizes: [21, 16, 11.5], sign: ski ? [55.5, -4, 54] : [width - 34, -3, 62], tower: [width - 28, 6] };
}

const tree = (x, y, size) => `<g transform="translate(${x} ${y}) scale(${size})">${box(-1.4, -9, 2.8, 9, 0.5, "#7a4b2a", PLAIN)}${circle(0, -15, 8, "#4fae5a", PLAIN)}${circle(-5, -11, 6, "#459c50", PLAIN)}${circle(5, -11, 6, "#5bbd66", PLAIN)}</g>`;
const fir = (x, y, size) => `<g transform="translate(${x} ${y}) scale(${size})">${box(-1.2, -4, 2.4, 4, 0.3, "#5b3a22", PLAIN)}${path("M-8 -3L0 -13L8 -3ZM-6.4 -9L0 -18L6.4 -9ZM-4.6 -15L0 -23L4.6 -15Z", "#2f6f4f", PLAIN)}${path("M-2.4 -20L0 -23L2.4 -20L0 -18.6ZM-3 -11.5L-6.4 -9H-1Z", WHITE, PLAIN)}</g>`;
const airy = (x, y, size) => `<g transform="translate(${x} ${y}) scale(${size})">${cloud(0, 0, 1).replace(/stroke-width="3"/g, PLAIN)}</g>`;

// The ground of each round, behind and before the numbers.
function groundOf(place, { top, end, floor, tower }, curve, round) {
  const { width, height, upright } = place;
  const [w, h] = [width.toFixed(1), height.toFixed(1)];
  const post = (share, down) => {
    const { x, y } = curve.place(share);
    return line(`M${x.toFixed(1)} ${(y + 2).toFixed(1)}V${down}`, "#6b7688", 1.8);
  };
  const ladder = line(`M${top[0] - 10} ${top[1] - 9}V${floor}M${top[0] - 3} ${top[1] - 9}V${floor}`, "#6b7688", 1.8) + times(Math.floor((floor - top[1]) / 6.5), (index) => line(`M${top[0] - 10} ${(top[1] + 5 + index * 6.5).toFixed(1)}h7`, "#6b7688", 1.5));
  const chute = (edge, inside) => `<path d="M${top[0] - 11} ${top[1]}H${top[0]}${curve.d.replace("M", "L")}" fill="none" stroke="${INK}" stroke-width="5.4"/><path d="M${top[0] - 11} ${top[1]}H${top[0]}${curve.d.replace("M", "L")}" fill="none" stroke="${edge}" stroke-width="4.4"/><path d="M${top[0] - 11} ${top[1] - 0.9}H${top[0]}${curve.d.replace("M", "L")}" fill="none" stroke="${inside}" stroke-width="1.3" transform="translate(0 -.9)"/>`;
  const pit = [end[0] - (upright ? 8 : 5), width - 1.5];
  const deep = Math.min(height + 2, floor + 13).toFixed(1);
  const wave = (y, high) => `M${pit[0]} ${y}${times(6, (index) => `q${((pit[1] - pit[0]) / 12).toFixed(2)} ${index % 2 ? high : -high} ${((pit[1] - pit[0]) / 6).toFixed(2)} 0`)}V${deep}H${pit[0]}Z`;
  const pool = line(`M${pit[0]} ${floor - 5}V${deep}H${pit[1]}V${floor - 5}`, "#f2fbff", 1.8);
  if (round > 2) {
    const hill = `M${end[0] - 1} ${end[1] + 8}Q${end[0] + 8} ${floor - 6} ${width * 0.72} ${floor - 1}T${w} ${floor}V${h}H0V${end[1] + 14}Z`;
    return {
      sky: "linear-gradient(#5fb4ee, #dff3ff 75%)",
      behind: path(`M0 ${floor - 14}L${width * 0.2} ${floor - 48}L${width * 0.34} ${floor - 26}L${width * 0.56} ${floor - 58}L${width * 0.8} ${floor - 20}L${width * 0.92} ${floor - 34}L${w} ${floor - 22}V${h}H0Z`, "#a9cbe6", PLAIN) + path(`M${width * 0.56} ${floor - 58}l-9 14 5 -2 4 5 4 -6 6 3ZM${width * 0.2} ${floor - 48}l-6 12 5 -3 4 4 5 -3Z`, WHITE, PLAIN) +
        path(hill, "#f4faff", PLAIN) + fir(upright ? 6 : 72, floor - 9, 0.7) + fir(upright ? 47 : 130, floor - 4, 0.6) + standOf(tower, floor) + ladder + post(0.45, floor) + post(0.98, floor) + chute("#e8f1fa", "#9cc3e6"),
      before: path(`M0 ${floor + 2.4}Q${width * 0.3} ${floor + 1.2} ${width * 0.55} ${floor + 2.4}T${w} ${floor + 2}V${h}H0Z`, "#e6f1fb", PLAIN),
    };
  }
  const grass = path(`M0 ${floor - 4}Q${width * 0.25} ${floor - 8} ${width * 0.5} ${floor - 4}T${w} ${floor - 5}V${h}H0Z`, "#7ccf6b", PLAIN);
  if (round > 1)
    return {
      sky: "linear-gradient(#36a9f0, #c8f0ff 80%)",
      behind: circle(width * 0.44, 12, 7, "#ffe36e", PLAIN) + airy(width * 0.1, 13, 0.22) + grass + path(wave(floor - 4, 1.2), "#3fb6ee", PLAIN) + ladder + post(0.4, floor) + post(0.75, floor) + chute("#2f7df0", "#c6ecff"),
      before: path(wave(floor - 1.6, 1.5), "#1594db", `${PLAIN} opacity=".88"`) + line(wave(floor - 1.6, 1.5).split("V")[0], WHITE, 0.9) + pool,
    };
  return {
    sky: "linear-gradient(#7fd0ff, #e6f8ff 80%)",
    behind: circle(width * 0.44, 12, 7, "#ffe36e", PLAIN) + airy(width * 0.1, 12, 0.26) + airy(width * 0.62, upright ? 72 : 40, 0.2) + grass + tree(width * 0.07, floor - 3, upright ? 1.2 : 1) + path(`M${pit[0]} ${floor + 1}Q${(pit[0] + pit[1]) / 2} ${floor - 7} ${pit[1]} ${floor + 1}V${floor + 5}H${pit[0]}Z`, "#e9c67c", PLAIN) + ladder + post(0.4, floor) + post(0.75, floor) + chute("#ff7a3d", "#ffd2b0"),
    before: path(`M${pit[0]} ${floor + 0.6}${times(7, () => `q${((pit[1] - pit[0]) / 14).toFixed(2)} -2.2 ${((pit[1] - pit[0]) / 7).toFixed(2)} 0`)}V${floor + 5}H${pit[0]}Z`, "#f3d692", PLAIN) + box(pit[0] - 1, floor + 3.6, pit[1] - pit[0] + 2, 3.4, 1, "#a8683a", `stroke="${INK}" stroke-width=".7"`),
  };
}

// The sign hangs from above, in front of everything.
const signs = (lines, wide) =>
  layer(
    drawing(
      line("M-90 -700V-46M90 -700V-46", "#8b93a1", 5) + box(-150, -48, 300, 100, 12, "#ffd23f", 'stroke-width="7"') + box(-140, -38, 280, 80, 7, "none", 'stroke-width="3"') +
        lines.map((words, index) => text(words, 0, -5 + index * 34, Math.min(34, 510 / Math.max(...lines.map((one) => one.length))).toFixed(1), INK, 'text-anchor="middle"')).join(""),
      [-154, -120, 308, 176]
    ),
    { width: wide, height: (wide * 176) / 308, name: "sign" }
  );

// Where the jury sits, over everybody's heads.
const standOf = ([x, y], floor) =>
  box(x - 20, y + 20, 5, floor - y - 20, 0.6, "#8d5a34", 'stroke="#1d2433" stroke-width=".8"') + box(x + 15, y + 20, 5, floor - y - 20, 0.6, "#8d5a34", 'stroke="#1d2433" stroke-width=".8"') +
  line(`M${x - 16} ${y + 32}L${x + 16} ${floor - 8}M${x + 16} ${y + 32}L${x - 16} ${floor - 8}`, "#8d5a34", 2);

// The jury: three darts behind their table, each with a mark.
const jury = (marks) =>
  layer(
    drawing(
      marks.map((mark, index) => `<g transform="translate(${index * 76 - 76} 40)">${dart(["#3a86ff", "#ffc21a", "#9b5de5"][index], { mouth: ["flat", "oh", "grin"][index] })}<g class="mark mark${index}">${line("M27 -20V-60", "#7a4b2a", 6)}${box(0, -112, 54, 58, 6, WHITE, 'stroke-width="5"')}${text(mark, 27, -68, 42, INK, 'text-anchor="middle"')}</g></g>`).join("") +
        box(-124, 14, 262, 34, 5, "#c0392b", 'stroke-width="5"'),
      [-128, -84, 270, 136]
    ),
    { width: 50, height: 25.2, name: "jury" }
  );

export const slide = {
  name: "slide",
  // Only where every dart is known, and what it brought.
  suits: (fact, { beds }) => beds?.length === 3 && beds.every(Boolean),
  words: {
    slide_1: ["It’s all downhill|from here.", "Ab hier|geht’s bergab.", "A partir de aquí,|cuesta abajo.", "À partir d’ici,|ça descend.", "Vanaf hier|gaat het bergaf.", "Teraz już tylko|z górki."],
    slide_2: ["Still going down.|Now wetter.", "Weiter bergab.|Jetzt mit Wasser.", "Sigue bajando.|Ahora, mojado.", "Ça descend encore.|Mais mouillé.", "Nog steeds bergaf.|Nu met water.", "Dalej w dół.|Teraz mokro."],
    slide_3: ["Distance: 0|Style: 10", "Weite: 0,0 Meter.|Haltung: sehr gut.", "Distancia: cero.|Estilo: divino.", "Distance : zéro.|Style : parfait.", "Afstand: nul.|Stijl: prachtig.", "Dystans 0|Styl 10"],
  },
  ms: 6300,
  punch: 3450,
  noises: {
    wheeLow: () => new Sheet(0.7, 101).tone(0, 0.62, 620, 300, 0.5, { fall: 0.5, shape: (turn) => Math.sin(turn + 2.2 * Math.sin(turn / 46)) }).hiss(0, 0.6, () => 2400, dies(0.12, 1)),
    wheeMid: () => new Sheet(0.7, 103).tone(0, 0.62, 960, 480, 0.5, { fall: 0.5, shape: (turn) => Math.sin(turn + 2.2 * Math.sin(turn / 60)) }).hiss(0, 0.6, () => 2900, dies(0.12, 1)),
    wheeHigh: () => new Sheet(0.7, 107).tone(0, 0.5, 1500, 1150, 0.5, { fall: 0.4, shape: (turn) => Math.sin(turn + 2.2 * Math.sin(turn / 80)) }),
    // Rubber on metal, which stops at once.
    sticks: () => new Sheet(0.4, 109).tone(0, 0.16, 900, 2300, 0.6, { fall: 0.4, shape: (turn) => Math.sign(Math.sin(turn)) * 0.4 + Math.sin(turn) }).tone(0.2, 0.05, 2100, 2500, 0.3),
    poof: () => new Sheet(0.45, 113).tone(0, 0.14, 130, 60, 0.7).hiss(0, 0.4, (gone) => 1900 - 1300 * gone, dies(1.2)),
    splashes: () => new Sheet(0.9, 127).tone(0, 0.12, 180, 70, 0.6).hiss(0, 0.8, (gone) => 2600 - 1500 * gone, dies(1.4)).cracks(0.1, 0.7, 40, 0.3),
    stomp: () => new Sheet(0.16, 131).tone(0, 0.13, 120, 62, 0.9).hiss(0, 0.05, () => 500, dies(0.5)),
    boing: () => new Sheet(0.8, 137).tone(0, 0.08, 240, 120, 0.8).tone(0.02, 0.7, 190, 560, 0.6, { fall: 1.4, shape: (turn) => Math.sin(turn + 3 * Math.sin(turn / 9)) }),
  },
  css: `
    .slide .way { left: 0; top: 0; }
    .slide .sign { opacity: 0; transform-origin: 50% 0; }
    .slide .mark { opacity: 0; }
    .slide .burst { opacity: 0; transform-origin: 50% 100%; }
    .slide .flood { opacity: 0; }
  `,
  play(place, _fact, { beds, t, round }) {
    const { stage, height, upright, u, still, find, later, move, sound } = place;
    const spots = spotsOf(place, round, beds);
    const { top, end, floor, lands, sizes, sign } = spots;
    const [ski, wet] = [round > 2, round === 2];
    const curve = curveOf(top, end, ski ? 5 : 0);
    const ground = groundOf(place, spots, curve, round);
    const wears = [null, "ring", "skis"][round - 1];
    const deep = wet ? 3 : 1.4;
    const number = (index) => {
      const [wide, high] = [(sizes[index] * 160) / 102, (sizes[index] * 146) / 102];
      const drawnNumber = layer(drawing(numeral(safe(worth(beds[index])), COLORS[index], wears), NUMERAL), { width: wide, height: high, name: `way n${index}`, more: `margin:calc(var(--u) * ${(-high * 140) / 146}) 0 0 calc(var(--u) * ${-wide / 2});transform-origin:50% 95.9%;opacity:0;` });
      return drawnNumber;
    };
    const burst = (index) => {
      const size = sizes[index] * 1.5;
      const drops = wet
        ? path("M-50 0Q-46 -44 -58 -62Q-30 -44 -24 -10Q-20 -60 -6 -88Q6 -50 10 -10Q22 -54 44 -70Q34 -40 50 0Z", "#d8f4ff", 'stroke="#1594db" stroke-width="4"')
        : times(7, (one) => circle(one * 16 - 48, -Math.abs(Math.sin(one * 2 + 1)) * 42 - 8, 9 + (one % 3) * 4, ski ? WHITE : "#f3d692", PLAIN));
      return layer(drawing(drops, [-60, -95, 120, 95]), { width: size, height: (size * 95) / 120, name: `burst b${index}`, more: laid(lands[index] - size / 2, floor + 2 - (size * 95) / 120) });
    };
    const lines = t(`scene_slide_${round}`).split("|");
    const high = (sign[2] * 176) / 308;
    stage.innerHTML =
      `<div class="full fades" style="background:${ground.sky}"></div>${backdrop(place, ground.behind, "fades")}` +
      (ski ? `<div class="part" style="${laid(spots.tower[0] - 25, spots.tower[1])}">${jury(["0", "1", "10"])}</div>` : "") +
      [1, 0, 2].map(number).join("") + backdrop(place, ground.before) + [0, 1, 2].map(burst).join("") +
      (wet ? `<div class="full flood" style="background:linear-gradient(rgba(180,232,255,.92), rgba(21,148,219,.95))"></div>` : "") +
      `<div class="part" style="${laid(sign[0] - sign[2] / 2, sign[1])}">${signs(lines, sign[2])}</div>`;
    const begins = { x: top[0] - 5, y: top[1] - 1.5, r: 0 };
    const down = (index, turned = 0) => ({ x: lands[index], y: floor + deep, r: turned });
    const goes = (index, legs, from, delay = 0) => {
      const [frames, options] = journey(u, from, legs);
      move(find(`.n${index}`), frames, { ...options, delay });
    };
    const bursts = (index, after) => {
      move(find(`.b${index}`), [{ opacity: 0, transform: "scale(.5, .2)" }, { opacity: 1, transform: "scale(1, 1.1)", offset: 0.35 }, { opacity: 0, transform: "scale(1.35, .5)" }], { duration: 480, delay: after });
      later(after, () => sound(wet ? "splashes" : "poof", 0.8));
    };
    const last = curve.place(1);
    const speeds = (gone) => gone ** 1.7;
    const slideDown = (index) => [[90, [{ ...begins, clear: 1, x: begins.x + 2 }]], [SLIDES - 90, rides(curve, 0, 1, speeds)], [ski ? 420 : 230, flies(last, down(index), ski ? 10 : 5)], [260, settles(down(index))]];
    const stops = ski ? 0.93 : 0.52;
    const stuck = curve.place(stops);
    if (still) goes(1, [[1, [down(1)]]], down(1));
    else {
      for (const index of [0, 1]) {
        goes(index, slideDown(index), { ...begins, x: begins.x - 6, y: begins.y, clear: 0 }, STARTS[index]);
        later(STARTS[index], () => sound(["wheeLow", "wheeMid"][index], 0.5));
        bursts(index, STARTS[index] + SLIDES + (ski ? 420 : 230));
      }
      const jolts = [{ ...stuck, r: stuck.r + 13 }, { ...stuck, r: stuck.r - 7 }, stuck];
      goes(2, [[90, [{ ...begins, clear: 1, x: begins.x + 2 }]], [STUCK - STARTS[2] - 90, rides(curve, 0, stops, (gone) => 1 - (1 - gone) ** 1.5)], [260, jolts]], { ...begins, x: begins.x - 6, clear: 0 }, STARTS[2]);
      later(STARTS[2], () => sound("wheeHigh", 0.45));
      later(STUCK - 60, () => sound("sticks", 0.6));
      // It looks down, back up, and at whoever is watching.
      const turns = [[0, 0], [6, 5], [6, 5], [-7, -4], [-7, -4], [0, 1], [0, 1]].map(([x, y]) => ({ transform: `translate(${x}px, ${y}px)` }));
      for (const pupil of stage.querySelectorAll(".n2 .pupil")) move(pupil, turns, { duration: 1150, delay: STUCK + 120 });
      // Meanwhile the first one goes up again.
      const ladder = { x: top[0] - 7, y: floor };
      later(STUCK + 620, () => goes(0, [[640, hops(down(0), ladder, 5, 4)], [360, hops(ladder, { ...begins, x: begins.x - 3 }, 3, 1)]], down(0)));
      for (const step of [0, 1, 2, 3, 4, 5, 6]) later(STUCK + 740 + step * 132, () => sound("stomp", 0.35 + step * 0.06));
    }
    return () => {
      // It helps: down it comes again, and the small one flies.
      const hit = curve.place(stops - (ski ? 0.12 : 0.17));
      goes(0, [[PUSHED, rides(curve, 0, stops - (ski ? 0.12 : 0.17), speeds)], [60, [hit]], [ski ? 160 : 300, rides(curve, stops - (ski ? 0.12 : 0.17), 1)], [ski ? 420 : 230, flies(last, down(0), ski ? 10 : 5)], [260, settles(down(0))]], { ...begins, x: begins.x - 3 });
      if (!ski) bursts(0, PUSHED + 590);
      // Head first, with its feet in the air.
      const tall = sizes[2] * (ski ? 0.8 : 1);
      const headlong = { ...down(2), y: floor + deep - tall, r: ski ? 180 : 540 };
      const kicks = [172, 189, 173, 187, 176, 180].map((turned) => ({ ...headlong, r: turned + (ski ? 0 : 360) }));
      const way = ski ? [[260, flies(stuck, { x: lands[2], y: end[1] - 4, r: 60 }, 3)], [360, flies({ x: lands[2], y: end[1] - 4, r: 60 }, headlong, 0)]] : [[760, flies(stuck, headlong, upright ? 34 : 25)]];
      const air = way.reduce((sum, [takes]) => sum + takes, 0);
      goes(2, [...way, [900, kicks]], stuck, PUSHED);
      bursts(2, PUSHED + air);
      const drops = [{ opacity: 1, transform: `translateY(${-(sign[1] + high) * 1.1 * u}px) rotate(-4deg)` }, { opacity: 1, transform: "rotate(5deg)", offset: 0.4 }, { opacity: 1, transform: "rotate(-3deg)", offset: 0.65 }, { opacity: 1, transform: "rotate(1.5deg)", offset: 0.85 }, { opacity: 1, transform: "none" }];
      move(find(".sign"), drops, { duration: 800, delay: PUSHED + air + 120 });
      for (const [index, mark] of [...stage.querySelectorAll(".mark")].entries()) move(mark, [{ opacity: 0, transform: "translateY(60px)" }, { opacity: 1, transform: "translateY(-10px)", offset: 0.7 }, { opacity: 1, transform: "none" }], { duration: 240, delay: PUSHED + air + [60, 260, 760][index] });
      if (still) return;
      sound("wheeLow", 0.7);
      later(PUSHED, () => {
        sound("boing");
        sound("wheeHigh", 0.5);
      });
      if (wet)
        later(PUSHED + air, () => {
          sound("splashes", 1);
          move(find(".flood"), [{ opacity: 1, transform: `translateY(${height * u}px)` }, { opacity: 1, transform: `translateY(${height * 0.18 * u}px)`, offset: 0.35, easing: "ease-in" }, { opacity: 1, transform: `translateY(${height * u}px)` }], { duration: 620, easing: "ease-out" });
        });
      later(PUSHED + air + 420, () => sound("crowd-laugh.mp3", 0.8));
    };
  },
};
