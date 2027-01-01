/*
 * Three darts at one door, and it stays shut: the dart knocks and knocks, a light goes on, a hatch opens, and somebody
 * inside says what they think of it. The second time it brings a pizza, which is let in. The third time it takes a run
 * at the door, just as somebody opens it.
 */

import { dies, Sheet } from "./noises.js";
import { arms, at, box, BROWN, circle, dart, GOLD, GREEN, INK, label, line, path, PLAIN, puff, RED, SKY, star, times, WHITE } from "./parts.js";
import { chanceOf, laid, put } from "./scene-parts.js";
import { backdrop } from "./scene-ways.js";
import { says } from "./scene-words.js";

// When it is at the door, when it knocks, and when a light goes on.
const REACHES = 850;
const KNOCKS = [1100, 1550, 2000];
const WAKES = 2500;
const OPENS = 3300;

// The door, 0, 0 in the middle of its threshold, and the hatch in it.
const DOOR = [-50, -180, 100, 182];
const HATCH = [-28, -141, 56, 28];
const PANE = [-50, -48, 100, 96];
const VISITOR = [-50, -150, 120, 154];
const leafOf = box(-48, -178, 96, 178, 3, "#2e7d5b", 'stroke-width="5"') + box(-34, -92, 68, 34, 3, "none", 'stroke-width="3" opacity=".45"') + box(-34, -48, 68, 36, 3, "none", 'stroke-width="3" opacity=".45"') + circle(38, -76, 5.5, GOLD, 'stroke-width="3.5"') + box(-17, -104, 34, 6, 2, GOLD, 'stroke-width="3"');
const stare = [-1, 1].map((side) => circle(side * 12, -126, 9.5, WHITE, 'stroke-width="3"') + circle(side * 12 - 3, -123, 4.2, INK, PLAIN) + line(`M${side * 21} -138L${side * 5} -132`, "#c9b6e4", 5)).join("");
const noDarts = circle(0, 0, 15, WHITE, `stroke="${RED}" stroke-width="5"`) + at(0, 13, dart(INK, { features: "" }), 0, 0.24) + line("M-10 -10L10 10", RED, 5);
const houseNumber = (number) => box(-19, -14, 38, 28, 5, "#2f55b5", 'stroke-width="3.5"') + label(number, 0, 9, 24, WHITE);
const lantern = path("M-12 0H12L8 -17H-8Z", "#ffe59a", 'stroke-width="4"') + line("M0 -17V-26M-15 1H15", INK, 5);
const windowOf = (glassy, curtains) => box(-46, -44, 92, 88, 3, WHITE, 'stroke-width="5"') + box(-38, -36, 76, 72, 1, glassy, 'stroke-width="4"') + path("M-36 -34H-6Q-12 -4 -36 18ZM36 -34H6Q12 -4 36 18Z", curtains, 'stroke-width="3"');
const CROSS = line("M0 -36V36M-38 0H38", WHITE, 6);
const HOLED = path("M-37 -35H37V35H-37ZM-24 -26L-14 -8L-31 2L-12 12L-20 30L2 18L18 31L16 10L33 4L16 -8L24 -29L3 -15Z", SKY, 'fill-rule="evenodd" stroke-width="3"');
const hallway = box(-46, -176, 92, 176, 0, "#ffd98a", PLAIN) + path("M44 -2V-22H20V-44H-4V-66H-28V-88H-44V-2Z", "#c98b52", 'stroke-width="4"') + line("M42 -66L-42 -146", BROWN, 7);
// Whoever lives there, once it is dark again.
const resident = box(-46, -176, 92, 176, 0, "#120d1c", PLAIN) + at(15, 0, stare);
const pizza = box(-26, -9, 52, 12, 2, "#e9d3a7", 'stroke-width="4"') + box(-28, -14, 56, 7, 2, RED, 'stroke-width="4"');
const COURIER = path("M-15 4Q-15 -13 0 -13T15 4Z", RED, 'stroke-width="4"') + path("M8 4Q25 0 29 7Q18 10 6 7Z", RED, 'stroke-width="4"');
const BUMPER = path("M-17 6Q-20 -16 0 -17T17 6Z", GOLD, 'stroke-width="4"') + line("M-17 -1H17M0 -17V5", INK, 3);
const grasps = line("M8 3H-30", INK, 21) + line("M8 3H-30", "#7d5ba6", 12) + path("M-26 -12H-48Q-58 -12 -58 -5T-50 3H-58Q-62 8 -56 13H-26Z", WHITE, 'stroke-width="4"');
const splinter = (index) => path(["M-9 6L0 -10L9 4Z", "M-7 -8L9 -3L-3 9Z", "M-10 0L6 -8L8 7Z"][index % 3], SKY, 'stroke-width="2.5"');
const shrub = path("M-66 4Q-72 -30 -40 -30Q-30 -52 -4 -42Q22 -56 32 -32Q62 -34 60 4Z", GREEN, 'stroke-width="5"');

export const shop = {
  name: "shop",
  suits: () => true,
  words: {
    shop_1: ["We don’t|want any.", "Wir kaufen|nichts.", "No queremos|nada.", "On n’achète|rien.", "Wij kopen|niets.", "Niczego|nie chcemy."],
    shop_2: ["The pizza, yes.|You, no.", "Die Pizza ja.|Du nicht.", "La pizza, sí.|Tú, no.", "La pizza, oui.|Toi, non.", "De pizza wel.|Jij niet.", "Pizza tak.|Ty nie."],
    shop_3: ["Way out:|the window.", "Ausgang:|Fenster.", "Salida:|la ventana.", "Sortie :|la fenêtre.", "Uitgang:|het raam.", "Wyjście|przez okno."],
  },
  ms: 6500,
  punch: OPENS,
  noises: {
    raps: () => new Sheet(0.4, 401).tone(0, 0.09, 210, 130, 1).hiss(0, 0.025, () => 1300, dies(0.9)).tone(0.02, 0.2, 95, 70, 0.5),
    rings: () => new Sheet(1.6, 409).tone(0, 0.9, 659, 659, 0.6, { fall: 2.4 }).tone(0, 0.7, 1318, 1318, 0.18).tone(0.42, 1.1, 523, 523, 0.6, { fall: 2.2 }).tone(0.42, 0.8, 1046, 1046, 0.18),
    lamps: () => new Sheet(0.08, 419).cracks(0, 0.006, 4, 1).tone(0, 0.025, 800, 600, 0.4),
    hatch: () => new Sheet(0.35, 421).hiss(0, 0.13, (gone) => 700 + 900 * gone, (gone) => 0.7 * gone, 4).tone(0.13, 0.08, 330, 180, 0.9).hiss(0.13, 0.03, () => 2100, dies(1)),
    snatches: () => new Sheet(0.4, 431).hiss(0, 0.2, (gone) => 600 + 2200 * gone, (gone) => 0.8 * Math.sin(Math.PI * gone)).tone(0.2, 0.06, 260, 160, 0.7),
    munch: () => {
      const sheet = new Sheet(1, 433);
      for (const start of [0, 0.24, 0.5, 0.74]) sheet.cracks(start, 0.1, 9, 0.8).hiss(start, 0.12, () => 480, dies(0.9));
      return sheet;
    },
    gallop: () => {
      const sheet = new Sheet(0.7, 439);
      for (let index = 0; index < 7; index += 1) sheet.tone(index * 0.095, 0.06, 150 + index * 8, 80, 0.4 + index * 0.09).hiss(index * 0.095, 0.03, () => 700, dies(0.5));
      return sheet;
    },
    // What falls over in there, and who minds.
    rummage: () => new Sheet(1, 443).tone(0.02, 0.2, 130, 60, 1).cracks(0.02, 0.25, 14, 0.8).tone(0.3, 0.15, 210, 90, 0.8).glass(0.3, 0.3, 8, 0.4).tone(0.52, 0.12, 700, 1050, 0.4, { fall: 1 }).tone(0.64, 0.14, 1050, 620, 0.4, { fall: 1 }).tone(0.8, 0.18, 110, 50, 1).cracks(0.8, 0.1, 8, 0.8),
    smash: () => new Sheet(1.2, 449).hiss(0, 0.1, () => 2600, dies(1.4)).glass(0, 0.7, 34, 0.5).tone(0, 0.12, 140, 70, 0.6),
    plumps: () => new Sheet(0.4, 457).tone(0, 0.16, 140, 55, 1).hiss(0, 0.06, () => 500, dies(1)),
  },
  css: `
    .shop .lit, .shop .hit, .shop .last, .shop .arm, .shop .burst, .shop .out, .shop .splinter, .shop .dust, .shop .who { opacity: 0; }
    .shop .hatch { overflow: hidden; background: #120d1c; outline: calc(var(--u) * .7) solid ${INK}; }
    .shop .lid { background: #1f5a40; border-right: calc(var(--u) * .7) solid ${INK}; }
    .shop .leaf { transform-origin: 0 50%; }
    .shop .arm { transform-origin: 0 0; }
    .shop .last { transform-origin: calc(var(--u) * 36) calc(var(--u) * 24); }
  `,
  play(place, { trick, value, visit }, { beds, t, round }) {
    const { stage, width, height, upright, u, still, hero, find, later, soon, move, sound } = place;
    const [brings, storms] = [round === 2, round > 2];
    const k = upright ? 0.42 : 0.34;
    const floor = upright ? height * 0.74 : height - 8;
    const door = upright ? 66 : width * 0.52;
    const [px, py, pk] = upright ? [66, floor - 108, 0.4] : [door + 41, floor - 36, 0.36];
    const size = upright ? 0.46 : 0.36;
    // Where it stands before the door.
    const near = door - (upright ? 41 : 32);
    // Whose door it is: the double that was missed, or the number that is closed.
    const number = trick === "closed_shop" ? beds[beds.length - 1].replace(/^\D+$/, "25").replace(/\D/, "") : value;
    const [edge, eaves] = upright ? [-2, floor - 140] : [door - 42, -2];
    const small = (what, x, y, scale) => at(x, y, `<g stroke="${INK}">${what}</g>`, 0, scale);
    const bricks = times(28, (index) => box(edge + 2 + ((index * 37) % (width - edge - 8)), eaves + 5 + ((index * 23) % (floor - eaves - 10)), 6, 2.4, 0.4, index % 2 ? "#d17d62" : "#ad5842", PLAIN));
    const scenery =
      box(-1, -1, width + 2, height + 2, 0, "#38406f", PLAIN) + box(-1, floor * 0.5, width + 2, floor * 0.5, 0, "#5a5590", PLAIN) + circle(13, 13, 6.5, "#ffeeb0", PLAIN) + circle(16, 11.4, 5.6, "#38406f", PLAIN) + times(6, (index) => circle((index * 29 + 26) % width, 5 + ((index * 17) % 22), 0.5, WHITE, PLAIN)) +
      box(edge, eaves, width - edge + 2, floor - eaves, 0, "#c46a50", `stroke="${INK}" stroke-width=".9"`) + bricks + (upright ? path(`M-4 ${eaves + 2}L6 ${eaves - 20}H94L104 ${eaves + 2}Z`, "#6b3f3a", `stroke="${INK}" stroke-width=".9"`) : small(shrub, door - 56, floor + 0.4, 0.3)) +
      box(-1, floor, width + 2, height - floor + 2, 0, "#6f7a63", PLAIN) + path(`M${door - 60 * k} ${floor}H${door + 60 * k}L${door + 80 * k} ${height + 2}H${door - 80 * k}Z`, "#a8a29a", PLAIN) + line(`M-1 ${floor}H${width + 1}`, INK, 0.9) +
      small(box(-59, -188, 118, 188, 3, WHITE, 'stroke-width="5"') + box(-50, -180, 100, 180, 0, "#120d1c", PLAIN), door, floor, k) + small(lantern, door, floor - 190 * k, k * 0.9) +
      small(houseNumber(number), door + (upright ? -80 : 82) * k, floor - (upright ? 168 : 164) * k, k) + small(noDarts, door - 80 * k, floor - 122 * k, k) + small(box(-5, -9, 10, 18, 3, GOLD, 'stroke-width="3"') + circle(0, -2, 2.6, RED, 'stroke-width="2"'), door - 76 * k, floor - 86 * k, k);
    const lit = put(windowOf("#ffd766", "#ff9d6b") + CROSS, PANE, pk, px, py, "lit");
    const doorway = storms
      ? put(hallway, DOOR, k, door, floor) + put(resident, DOOR, k, door, floor, "who") + put(leafOf, DOOR, k, door, floor, "leaf")
      : put(leafOf, DOOR, k, door, floor) +
        `<div class="part hatch" style="${laid(door + HATCH[0] * k, floor + HATCH[1] * k)}width:calc(var(--u) * ${HATCH[2] * k});height:calc(var(--u) * ${HATCH[3] * k})">${put(stare, [-30, -146, 60, 40], k, -HATCH[0] * k, -HATCH[1] * k, "stare")}<div class="full lid"></div></div>`;
    // The box is as high above it as the hatch is above the ground.
    const held = -(126 * k) / size;
    const visitor = brings
      ? hero("#3a86ff", { mouth: "smile", look: [1, 0], hat: COURIER, arms: arms([-24, -30], [26, held + 12]) }) + `<g class="box">${at(28, held, pizza)}</g>`
      : hero("#3a86ff", { mouth: "smile", look: [1, 0], arms: arms([-24, -34], [30, -48]), ...(storms ? { hat: BUMPER } : {}) });
    const lands = upright ? [26, floor + 20] : [Math.min(width - 26, door + 50), floor - 6];
    const chance = chanceOf(visit * 7919 + round);
    const wide = upright ? 56 : 50;
    stage.innerHTML =
      `<div class="full all fades">${backdrop(place, scenery)}${put(windowOf("#2b3558", "#46507a") + CROSS, PANE, pk, px, py)}${lit}` +
      (storms ? put(windowOf("#ffd766", "#ff9d6b") + HOLED, PANE, pk, px, py, "burst") : "") + doorway +
      `<div class="part visitor" style="${laid(near, floor + 2.5)}"><div class="part feet">${put(visitor, VISITOR, size, 0, 0)}</div></div>` +
      (brings ? `<div class="part arm" style="${laid(door - 8 * k, floor - 126 * k)}">${put(grasps, [-70, -30, 84, 60], size, 0, 0)}<div class="part loot" style="opacity:0">${put(pizza, [-34, -20, 68, 30], size, -56 * size, 2 * size)}</div></div>` : "") +
      times(3, (index) => put(star(0, 0, 15) + line("M-22 -6L-30 -10M-18 -18L-23 -26M22 -8L30 -13", GOLD, 5), [-34, -30, 68, 50], k, door - (34 - index * 5) * k, floor - (58 + index * 16) * k, `hit h${index}`)) +
      (storms
        ? times(9, (index) => put(splinter(index), [-12, -12, 24, 24], pk * 1.3, px, py, `splinter s${index}`)) + times(4, (index) => put(puff(0, 0, 15 + index * 3), [-30, -30, 60, 60], size, near - 14 - index * 9, floor, `dust d${index}`)) +
          `<div class="part out" style="${laid(...lands)}">${put(hero("#3a86ff", { eyes: "dizzy", mouth: "wave", hat: BUMPER, arms: arms([-28, -54], [28, -58]) }), VISITOR, size, 0, 60 * size)}</div>`
        : "") +
      `</div><div class="part last" style="${laid(upright ? 3 : door - wide * 0.79, floor - 141 * k - (wide * 144) / 300)}">${says(t(`scene_shop_${round}`).split("|"), wide, upright ? 88 : 80)}</div>`;

    // On its way it hops; { x, y } are units from where it stands before the door.
    const goes = (from, to, duration, easing = "linear") => move(find(".visitor"), [from, to].map(([x, y = 0]) => ({ transform: `translate(${x * u}px, ${y * u}px)` })), { duration, easing });
    const hops = (count, duration, tilt = 0) => move(find(".feet"), Array.from({ length: count * 2 + 1 }, (_, index) => ({ transform: index % 2 ? `translateY(${-size * 16 * u}px) rotate(${tilt + (index % 4 === 1 ? 5 : -5)}deg)` : `rotate(${tilt}deg)` })), { duration });
    const lights = (on) => {
      sound("lamps", 0.8);
      move(find(".lit"), [{ opacity: on }, { opacity: on }], { duration: 10 });
    };
    const flips = (from, to) => {
      sound("hatch", 0.9);
      move(find(".lid"), [from, to].map((share) => ({ transform: `translateX(${share}%)` })), { duration: 130, easing: "ease-in" });
    };
    const speaks = (after) => {
      move(find(".last"), [{ opacity: 0, transform: "scale(.2)" }, { opacity: 1, transform: "scale(1.1)", offset: 0.6 }, { opacity: 1, transform: "none" }], { duration: 250, delay: after });
      if (!still) later(after + 450, () => sound("crowd-laugh.mp3", 0.8));
    };
    const outside = -near - 25;

    goes([outside], [0], REACHES, "ease-out");
    hops(5, REACHES);
    if (storms) {
      // It looks at the door, goes back a long way, and runs.
      soon(1150, () => (goes([0], [-0.8 * near], 650, "ease-in-out"), hops(3, 650)));
      soon(2050, () => {
        goes([-0.8 * near], [door - near, -2], 560, "ease-in");
        hops(6, 560, 24);
        sound("gallop", 0.9);
        for (let index = 0; index < 4; index += 1) move(find(`.d${index}`), [{ opacity: 0.9, transform: "scale(.4)" }, { opacity: 0, transform: `translate(${-8 * u}px, ${-5 * u}px) scale(1.5)` }], { duration: 600, delay: 380 - index * 90 });
      });
      soon(2470, () => move(find(".leaf"), [0, -80].map((turned) => ({ transform: `perspective(${(150 * u).toFixed(0)}px) rotateY(${turned}deg)` })), { duration: 130, easing: "ease-in" }));
      soon(2610, () => {
        move(find(".visitor"), [{ opacity: 1 }, { opacity: 0 }], { duration: 60 });
        sound("rummage");
        lights(1);
        move(find(".all"), [0, 1, -1, 0, 1, -1, 0, 0, 1, 0].map((by) => ({ transform: `translate(${by * 0.6 * u}px, 0)` })), { duration: 620 });
      });
    } else {
      if (brings) later(KNOCKS[0], () => sound("rings", 0.7));
      else
        KNOCKS.forEach((moment, index) => {
          later(moment, () => {
            move(find(".feet"), [{ transform: "none" }, { transform: `translateX(${10 * size * u}px) rotate(15deg)`, offset: 0.4 }, { transform: "none" }], { duration: 280 });
            move(find(`.h${index}`), [{ opacity: 0, transform: "scale(.2)" }, { opacity: 1, transform: "scale(1.15)", offset: 0.4 }, { opacity: 0, transform: "scale(1.3)" }], { duration: 380, delay: 90 });
          });
          later(moment + 110, () => sound("raps", 0.8 + index * 0.1));
        });
      soon(WAKES, () => lights(1));
    }
    return () => {
      if (storms) {
        sound("smash");
        move(find(".burst"), [{ opacity: 1 }, { opacity: 1 }], { duration: 10 });
        for (let index = 0; index < 9; index += 1) move(find(`.s${index}`), [{ opacity: 1, transform: "none" }, { opacity: 1, transform: `translate(${(index - 4) * 4 * u}px, ${-chance(3, 12) * u}px) rotate(${chance(-200, 200)}deg)`, offset: 0.4 }, { opacity: 0, transform: `translate(${(index - 4) * 8 * u}px, ${chance(24, 40) * u}px) rotate(${chance(-500, 500)}deg)` }], { duration: chance(700, 1000), easing: "ease-in" });
        const [dx, dy] = [(px - lands[0]) * u, (py - lands[1]) * u];
        move(find(".out"), [{ opacity: 1, transform: `translate(${dx}px, ${dy}px) rotate(-30deg) scale(.7)` }, { opacity: 1, transform: `translate(${dx * 0.5}px, ${dy * 1.15}px) rotate(150deg)`, offset: 0.4 }, { opacity: 1, transform: "rotate(270deg)", offset: 0.85 }, { opacity: 1, transform: `translateY(${-2 * u}px) rotate(266deg)`, offset: 0.93 }, { opacity: 1, transform: "rotate(270deg)" }], { duration: 640 });
        later(540, () => sound("plumps"));
        soon(850, () => {
          lights(0);
          move(find(".who"), [{ opacity: 1 }, { opacity: 1 }], { duration: 10 });
        });
        speaks(1250);
        return;
      }
      flips(0, -100);
      move(find(".stare"), [{ transform: `translate(${3 * k * u}px, 0)` }, { transform: `translate(${3 * k * u}px, 0)`, offset: 0.4 }, { transform: `translate(${-5 * k * u}px, 0)`, offset: 0.55 }, { transform: `translate(${-5 * k * u}px, 0)` }], { duration: 600, delay: 100 });
      if (!brings) {
        speaks(600);
        // Whoever wants less motion sees who it is that doesn't buy anything.
        if (still) return;
        later(2100, () => flips(-100, 0));
        later(2400, () => lights(0));
        return;
      }
      // Out comes a hand, and it goes back with the box.
      move(find(".arm"), [{ opacity: 1, transform: "scaleX(0)" }, { opacity: 1, transform: "none", offset: 0.35 }, { opacity: 1, transform: "none", offset: 0.6 }, { opacity: 1, transform: "scale(.1, .6)", offset: 0.98 }, { opacity: 0, transform: "scale(.1, .6)" }], { duration: 560, delay: 550, easing: "ease-in-out" });
      later(560, () => sound("snatches"));
      soon(870, () => {
        move(find(".box"), [{ opacity: 0 }, { opacity: 0 }], { duration: 10 });
        move(find(".loot"), [{ opacity: 1 }, { opacity: 1 }], { duration: 10 });
      });
      soon(1200, () => flips(-100, 0));
      later(1450, () => sound("munch", 0.8));
      speaks(1650);
    };
  },
};
