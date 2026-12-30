/*
 * A dart beside the double, by the width of a wire: the referee runs to the monitor and looks at it once more, slowly
 * and from close up. The second time slow motion doesn't help either, and the third time he calls the wire itself.
 */

import { dies, Sheet } from "./noises.js";
import { arms, box, circle, CREAM, dart, GOLD, INK, line, ORANGE, path, PLAIN, RED, times, WHITE } from "./parts.js";
import { drawing, layer, laid } from "./scene-parts.js";
import { backdrop, hops, journey } from "./scene-ways.js";

const BLACK = "#20242f";
const peaked = path("M-14 4Q-15 -11 0 -12T14 4Z", BLACK) + path("M8 4Q25 2 27 7Q17 9 6 7Z", BLACK);
const whistle = path("M9 -33H24V-26H19Q19 -18 11 -19T5 -29Z", ORANGE, 'stroke-width="2.5"') + circle(12, -25, 2.2, INK, PLAIN);
const phone = box(17, -62, 9, 20, 3, "#3b4354", 'stroke-width="2.5"') + line("M20 -58H23", "#8fd3ff", 2);
const referee = (round) =>
  dart(GOLD, { arms: arms([-25, -26], round > 2 ? [22, -46] : [32, -44]), look: [1, -0.4], mouth: round > 2 ? "oh" : "none", hat: peaked }) + (round > 2 ? phone : whistle);

// What the monitor shows: the double, its wire, and the number of the picture.
const replay =
  box(-80, -50, 80, 100, 0, RED, PLAIN) + box(0, -50, 80, 100, 0, CREAM, PLAIN) + box(-80, 24, 160, 26, 0, "#1f7a49", PLAIN) + box(0, 24, 80, 26, 0, "#2b3140", PLAIN) +
  line("M-80 24H80", "#c6ccd6", 3) + line("M0 -50V50", "#d9dee6", 4) + line("M1.6 -50V50", "#8d95a3", 1);
const offside = `<g class="offside">${line("M0 -50V50", "#3a86ff", 1.6).replace("/>", ' stroke-dasharray="4 3"/>')}${path("M0 -50H80V50H0Z", "#3a86ff", `${PLAIN} opacity=".22"`)}</g>`;

export const review = {
  name: "var",
  suits: () => true,
  words: {
    var_title: ["VAR CHECK", "VAR PRÜFT", "REVISIÓN VAR", "VAR EN COURS", "VAR KIJKT", "ANALIZA VAR"],
    var_no_1: ["NO HIT", "KEIN TREFFER", "NO ENTRA", "PAS DEDANS", "NIET RAAK", "PUDŁO"],
    var_no_2: ["STILL NO HIT", "IMMER NOCH NICHT", "SIGUE SIN ENTRAR", "TOUJOURS PAS", "NOG STEEDS NIET", "NADAL PUDŁO"],
    var_no_3: ["THE WIRE SAYS NO", "DER DRAHT SAGT NEIN", "EL ALAMBRE DICE NO", "LE FIL DIT NON", "DE DRAAD ZEGT NEE", "DRUT MÓWI NIE"],
    var_why_1: ["By a wire.", "Um einen Draht.", "Por un alambre.", "À un fil près.", "Op een draadje na.", "O drut."],
    var_why_2: ["Not even in slow motion.", "Auch in Zeitlupe nicht.", "Ni a cámara lenta.", "Même au ralenti.", "Ook niet in slow motion.", "Nawet w zwolnieniu nic."],
    var_why_3: ["It was there.", "Er war dabei.", "Estaba allí.", "Il était là.", "Die was erbij.", "Przecież tam była."],
  },
  ms: 5900,
  punch: 3700,
  noises: {
    whistle: () => {
      const trill = (at, long) => new Array(3).fill(0).reduce((sheet, _, index) => sheet.hiss(at, long, (gone) => 2850 + 40 * index + 170 * Math.sin(gone * long * 260), (gone) => 0.5 * Math.min(1, gone * 14) * (1 - gone) ** 0.4, 60), sheet);
      const sheet = new Sheet(1, 201);
      trill(0, 0.16);
      return trill(0.24, 0.6);
    },
    rewind: () => new Sheet(0.5, 203).hiss(0, 0.45, (gone) => 700 + 3000 * gone, (gone) => 0.5 * Math.sin(Math.PI * gone), 4).tone(0, 0.45, 300, 1100, 0.2, { fall: 0.4, shape: (turn) => Math.sign(Math.sin(turn)) * 0.5 }),
    slowly: () => new Sheet(1.5, 205).tone(0, 1.45, 190, 62, 0.7, { fall: 0.8 }).hiss(0, 1.4, (gone) => 500 - 260 * gone, (gone) => 0.5 * Math.sin(Math.PI * gone), 3),
    verdict: () => new Sheet(1.1, 207).tone(0, 0.36, 233, 228, 0.5, { fall: 0.4, shape: (turn) => Math.sin(turn) + 0.6 * Math.sin(2 * turn) + 0.4 * Math.sin(3 * turn) }).tone(0.42, 0.62, 174, 166, 0.6, { fall: 0.6, shape: (turn) => Math.sin(turn) + 0.6 * Math.sin(2 * turn) + 0.4 * Math.sin(3 * turn) }).hiss(0, 0.05, () => 900, dies(1)),
  },
  css: `
    .var .arena { background: linear-gradient(#0a1022 0%, #17233f 40%, #25365a 46%); }
    .var .beam { border-radius: 50%; background: radial-gradient(circle, rgba(255, 255, 240, .95) 0, rgba(205, 225, 255, .5) 16%, rgba(205, 225, 255, 0) 66%); }
    .var .screen { overflow: hidden; border: calc(var(--u) * 1.6) solid #11151f; border-radius: calc(var(--u) * 2); background: #11151f; box-shadow: 0 0 calc(var(--u) * 9) rgba(140, 190, 255, .5); }
    .var .zoom { left: 0; top: 0; transform-origin: 50% 66%; }
    .var .offside { opacity: 0; }
    .var .badge { left: 0; right: 0; text-align: center; font-size: calc(var(--u) * 5); letter-spacing: .08em; }
    .var .badge b { padding: .16em .7em; border-radius: .25em; background: #5b2bd9; }
    .var .badge i { display: inline-block; width: .5em; height: .5em; margin-right: .5em; border-radius: 50%; background: #ff4d5e; animation: checks .5s steps(2) infinite; }
    @keyframes checks { 50% { opacity: .15; } }
    .var .sign { left: 0; right: 0; background: #c1121f; border-top: calc(var(--u) * 1) solid #fff; border-bottom: calc(var(--u) * 1) solid #fff; text-align: center; opacity: 0; line-height: 1.15; }
    .var .sign small { display: block; font-size: max(.42em, calc(var(--u) * 4.6)); font-weight: 700; }
    .var .dims { background: #04060c; opacity: 0; }
  `,
  play(place, fact, { t, round }) {
    const { stage, width, height, upright, u, still, hero, find, later, move, sound } = place;
    const grass = height * (upright ? 0.66 : 0.7);
    const [wide, high] = upright ? [88, 60] : [66, 43];
    const [left, top] = [upright ? 6 : width * 0.57 - wide / 2, upright ? height * 0.2 : 12];
    const size = upright ? 48 : 34;
    const floor = height * (upright ? 0.86 : 0.97);
    const stands = { x: upright ? 4 : left - size * 0.98, y: floor - size * 1.3 };
    const seen = { width: wide - 3.2, height: high - 3.2 };
    const crowd = times(90, (index) => circle(((index * 37) % 101) * (width / 100), grass - 21 + ((index * 53) % 17), 1.5, ["#33456d", "#3d5180", "#2b3b60", "#4a5f91"][index % 4], PLAIN));
    const pitch = times(8, (index) => box((index * width) / 8, grass, width / 8 + 0.3, height - grass, 0, index % 2 ? "#2c8a4b" : "#26793f", PLAIN));
    const letters = t(`scene_var_no_${round}`);
    const large = Math.min(upright ? 12 : 15, (width - 8) / (letters.length * 0.72));
    // The player's dart stands on its tip, just on the wrong side of the wire.
    const flown = layer(drawing(hero(RED, { mouth: "oh" }), [-40, -108, 80, 112]), { width: 25, height: 35, name: "flown", more: laid(seen.width / 2 - 12.5 + 1.5, seen.height * 0.66 - 33.6) });
    stage.innerHTML =
      `<div class="full arena fades"></div>${backdrop(place, crowd + pitch + line(`M0 ${grass}H${width}`, WHITE, 1.2), "fades")}` +
      [0.04, 0.96].map((share) => layer("", { width: 46, name: "beam fades", more: laid(width * share - 23, (upright ? 8 : -12)) })).join("") +
      layer(drawing(box(-5, 0, 10, 100, 0, "#3a4354") + box(-34, 88, 68, 14, 6, "#2a3140"), [-40, -2, 80, 104]), { width: 30, height: floor - top - high + 2, name: "fades", more: laid(left + wide / 2 - 15, top + high - 1) }) +
      `<div class="part screen" style="${laid(left, top)}width:calc(var(--u) * ${wide});height:calc(var(--u) * ${high})"><div class="part zoom" style="width:100%;height:100%">` +
      `<svg viewBox="-80 -50 160 100" preserveAspectRatio="none">${replay}${offside}</svg>${flown}</div></div>` +
      `<div class="part badge" style="top:calc(var(--u) * ${(top - 9).toFixed(1)});left:calc(var(--u) * ${left.toFixed(1)});width:calc(var(--u) * ${wide})"><b><i></i>${t("scene_var_title")}</b></div>` +
      `<div class="part runs" style="left:0;top:0">${layer(drawing(referee(round), [-36, -112, 72, 116]), { width: size, height: (size * 116) / 72, name: "nods" })}</div>` +
      '<div class="full dims"></div>' +
      `<div class="part sign" style="top:calc(var(--u) * ${(height * 0.5 - large * 0.85).toFixed(1)});font-size:calc(var(--u) * ${large.toFixed(2)});padding:.12em 0 .2em">${letters}<small>${t(`scene_var_why_${round}`)}</small></div>`;
    const referees = { x: stands.x, y: floor - (size * 116) / 72 + size * 0.03 };
    sound("whistle", 0.55);
    const outside = { x: -size * 1.2, y: referees.y };
    move(find(".runs"), ...journey(u, outside, [[350, [outside]], [900, hops(outside, referees, 4, 4)]]));
    // The dart comes twice, and the second time slowly.
    const falls = (from) => [{ transform: `translate(${14 * u}px, ${-from * u}px) rotate(14deg)`, opacity: 1 }, { transform: "none", opacity: 1 }];
    const zoom = find(".zoom");
    move(find(".flown"), falls(high), { duration: 200, delay: 500, easing: "ease-in" });
    later(1000, () => sound("rewind", 0.4));
    later(1450, () => {
      move(find(".flown"), falls(high), { duration: 1450, easing: "cubic-bezier(.2,.5,.6,1)" });
      sound("slowly", 0.5);
    });
    const close = round > 1 ? 2.7 : 2.1;
    move(zoom, [{ transform: "none" }, { transform: `scale(${close})` }], { duration: 1500, delay: 1600, easing: "cubic-bezier(.5,0,.3,1)" });
    move(find(".offside"), [{ opacity: 0 }, { opacity: 1 }, { opacity: 0.2 }, { opacity: 1 }], { duration: 480, delay: 3000 });
    // He bends towards the picture.
    move(find(".nods"), [{ transform: "none" }, { transform: `translateX(${2.5 * u}px) rotate(9deg)` }], { duration: 500, delay: 1700, easing: "ease-in-out" });
    return () => {
      sound("verdict", 0.6);
      move(find(".dims"), [{ opacity: 0 }, { opacity: 0.55 }], { duration: 160 });
      move(find(".sign"), [{ opacity: 1, transform: "scale(1, 0)" }, { opacity: 1, transform: "scale(1, 1.12)", offset: 0.7 }, { opacity: 1, transform: "none" }], { duration: 260, easing: "ease-out" });
      if (still) return;
      // No, says the referee.
      move(find(".nods"), [0, -9, 9, -9, 9, 0].map((turn) => ({ transform: `translateX(${turn / 6}%) rotate(${turn}deg)` })), { duration: 800, delay: 150 });
      later(300, () => sound("crowd-groan.mp3", 0.6));
    };
  },
};
