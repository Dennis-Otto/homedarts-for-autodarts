/*
 * Much more than usual, right after next to nothing: from the ashes, something with golden wings rises. Then the light
 * goes on, and it is a roast chicken. The second time it is the player's own dart, on fire. The third time it is a
 * phoenix, really, until the smoke alarm goes off.
 */

import { dies, Sheet } from "./noises.js";
import { arms, at, box, circle, CREAM, face, GOLD, INK, line, ORANGE, oval, path, PLAIN, RED, SKY, swing, times, WHITE } from "./parts.js";
import { chanceOf, drawing, layer, laid } from "./scene-parts.js";
import { says } from "./scene-words.js";

// When it gets dark, when something rises, and how long that takes.
const GLOOM = 400;
const RISES = 900;
const LONG = 1500;

const HEAP = "M-120 0Q-112 -18 -82 -22Q-66 -42 -34 -38Q-6 -56 24 -42Q58 -44 74 -24Q108 -20 120 0Z";
const ash = (embers) =>
  path(HEAP, "#6d6a74", 'stroke-width="4"') + path("M-70 -14Q-40 -26 -12 -16M16 -28Q36 -34 52 -20M66 -8Q82 -14 96 -8", "none", 'stroke="#918e99" stroke-width="5"') +
  (embers ? [[-62, -14, 5], [-24, -30, 6], [8, -14, 5], [38, -30, 6], [70, -12, 5], [-40, -6, 4]].map(([x, y, size], index) => swing(circle(x, y, size, ORANGE, PLAIN), { o: 0.2, takes: 0.6 + index * 0.13 })).join("") : "");
// The left wing, from where it grows out of the body.
const WING = "M6 14C-14 -44 -62 -104 -138 -122Q-130 -100 -112 -88Q-128 -86 -142 -92Q-128 -62 -98 -54Q-114 -46 -132 -50Q-112 -22 -80 -22Q-92 -12 -108 -12Q-70 18 6 30Z";
const plume = (outer, inner) => path(WING, outer, 'stroke-width="5"') + `<g transform="scale(.62) translate(2 8)">${path(WING, inner, PLAIN)}</g>`;
const TRAIN = "M-14 6C-26 40 -44 58 -58 66C-36 68 -20 60 -10 46C-8 62 -4 74 0 82C4 74 8 62 10 46C20 60 36 68 58 66C44 58 26 40 14 6Z";
const phoenixOf = ({ body, belly, crest, looks }) =>
  path("M-4 -88Q-26 -106 -22 -126Q-10 -112 -2 -108Q-6 -124 4 -138Q10 -122 8 -108Q18 -114 28 -122Q28 -102 10 -88Z", crest, 'stroke-width="4"') + path("M0 -96C30 -96 26 -62 28 -40C38 -6 20 22 0 22S-38 -6 -28 -40C-26 -62 -30 -96 0 -96Z", body, 'stroke-width="5"') +
  path("M0 -44C18 -40 20 8 0 12C-20 8 -18 -40 0 -44Z", belly, PLAIN) + at(0, -74, face({ size: 7, gap: 10, mouth: "none", ...looks })) + path("M-8 -64H8L0 -50Z", ORANGE, 'stroke-width="3.5"');

const LEG = path("M-20 14C-26 -20 -10 -40 0 -42C10 -40 26 -20 20 14Z", "#c56a1c", 'stroke-width="5"') + box(-5, -62, 10, 24, 3, CREAM, 'stroke-width="3.5"') + times(3, (index) => circle(-9 + index * 9, -66 - (index % 2) * 4, 7, WHITE, 'stroke-width="3.5"')) + line("M-8 -4Q-10 -18 -3 -28", "#eda95a", 5);
const chicken =
  oval(0, 0, 128, 15, "#dfe6ef", 'stroke-width="5"') + path("M-104 -4Q-112 -20 -92 -20Q-88 -34 -70 -26H70Q90 -34 92 -20Q112 -18 104 -4Q50 6 0 4T-104 -4Z", "#7cc254", 'stroke-width="4"') +
  at(54, -58, LEG, 34) + path("M-86 -20C-98 -70 -44 -98 4 -92C58 -90 88 -58 82 -26C76 -4 38 -4 0 -4S-82 -2 -86 -20Z", "#d9822b", 'stroke-width="6"') + path("M-66 -52Q-40 -80 0 -80", "none", 'stroke="#f7c07a" stroke-width="8"') + at(26, -44, LEG, 62) +
  path("M-58 -26C-66 -50 -34 -62 -18 -48Q-6 -36 -22 -26T-58 -26Z", "#c56a1c", 'stroke-width="5"') + at(-96, -10, circle(0, 0, 12, "#ffe36e", 'stroke-width="3.5"') + line("M-7 0H7M0 -7V7", WHITE, 2.5));
const vapour = [-46, 0, 46].map((left, index) => at(left, 0, swing(line("M-5 0Q-14 -14 -5 -25T-5 -50", WHITE, 8), { y: -14, o: 0.15, takes: 1, after: index * 0.25 }))).join("");
const fire = (x, y, size, after) => at(x, y, swing(path("M0 14C-15 14 -16 -1 -7 -10Q-7 -2 -1 -3Q-6 -16 6 -26Q5 -14 11 -7C18 3 14 14 0 14Z", ORANGE, 'stroke-width="3"') + path("M0 13C-8 12 -7 3 -1 -3C0 3 4 -2 5 -7C10 4 8 12 0 13Z", GOLD, PLAIN), { s: 0.8, y: -3, takes: 0.4, after }), 0, size);
const parasol = line("M0 0V-66", INK, 5) + path("M-54 -58Q-46 -104 0 -106T54 -58Q40 -70 27 -58Q14 -70 0 -58Q-14 -70 -27 -58Q-40 -70 -54 -58Z", RED, 'stroke-width="5"');
const alarm = box(-34, -14, 68, 16, 8, WHITE, 'stroke-width="5"') + path("M-24 2H24L16 14H-16Z", "#dfe6ef", 'stroke-width="5"') + circle(0, 5, 5, "#ff2b2b", 'stroke-width="2.5"') + line("M-46 14Q-56 24 -50 38M46 14Q56 24 50 38M-60 8Q-76 26 -66 48M60 8Q76 26 66 48", "#ff5a5a", 5);

// Something of the scene with its feet at x, y.
const put = (what, [left, top, wide, high], k, x, y, name = "") => layer(drawing(what, [left, top, wide, high]), { width: wide * k, height: high * k, name, more: laid(x + left * k, y + top * k) });

export const phoenix = {
  name: "phoenix",
  suits: (fact, { points }) => points > 0,
  words: {
    phoenix_1: ["A phoenix.|Nearly.", "Ein Phönix.|Fast.", "Un fénix.|Casi.", "Un phénix.|Presque.", "Een feniks.|Bijna."],
    phoenix_2: ["No phoenix.|But on fire.", "Kein Phönix.|Aber on fire.", "Fénix, no.|Pero ardo.", "Pas un phénix.|Mais en feu.", "Geen feniks.|Wel on fire."],
    phoenix_3: ["Smoke alarm|works fine.", "Rauchmelder|funktioniert.", "La alarma|funciona.", "L'alarme|fonctionne.", "Rookmelder|doet het."],
  },
  ms: 6600,
  punch: 2900,
  noises: {
    // One voice after the other joins in.
    choir: () => {
      const sheet = new Sheet(3, 263);
      const voice = (turned) => Math.sin(turned + 0.9 * Math.sin(turned / 57)) + 0.3 * Math.sin(2 * turned) + 0.12 * Math.sin(3 * turned);
      for (const [start, pitch] of [[0, 130.8], [0.3, 196], [0.8, 261.6], [1.2, 329.6], [1.6, 392], [1.9, 523.3]]) sheet.tone(start, 2.7 - start, pitch, pitch, 0.3, { fall: 0.3, shape: voice });
      return sheet.hiss(0, 2.5, (gone) => 300 + 900 * gone, (gone) => 0.25 * gone);
    },
    switches: () => new Sheet(0.1, 269).cracks(0, 0.008, 5, 1).tone(0, 0.03, 900, 700, 0.4),
    wrong: () => new Sheet(0.9, 271).tone(0, 0.26, 330, 311, 0.6, { fall: 0.5 }).tone(0.28, 0.55, 247, 220, 0.7, { fall: 0.9 }),
    flares: () => new Sheet(0.8, 277).hiss(0, 0.7, (gone) => 400 + 900 * gone, dies(1, 0.8)).cracks(0, 0.7, 30, 0.5),
    beeps: () => {
      const sheet = new Sheet(1.1, 281);
      for (const start of [0, 0.18, 0.36, 0.7, 0.88]) sheet.tone(start, 0.11, 3100, 3100, 0.5, { fall: 0.2 });
      return sheet;
    },
    showers: () => new Sheet(1.4, 283).hiss(0, 1.3, (gone) => 3600 - 1400 * gone, (gone) => Math.min(1, gone * 9) * (1 - gone)).cracks(0.1, 1, 60, 0.3),
    drips: () => new Sheet(0.7, 293).tone(0, 0.08, 700, 1500, 0.6).tone(0.34, 0.08, 620, 1300, 0.45),
  },
  css: `
    .phoenix .gloom { background: #0b0714; }
    .phoenix .glow { background: radial-gradient(circle closest-side, rgba(255,190,70,.95), rgba(255,120,30,.55) 45%, rgba(255,90,20,0)); opacity: 0; }
    .phoenix .risen, .phoenix .lit, .phoenix .ray, .phoenix .spark, .phoenix .guest, .phoenix .says, .phoenix .alert, .phoenix .rain { opacity: 0; }
    .phoenix .plume { transform-origin: 96% 84%; }
    .phoenix .right { transform: scaleX(-1); }
    .phoenix .rain { background: repeating-linear-gradient(97deg, rgba(190,230,255,0) 0 calc(var(--u) * 2.2), rgba(190,230,255,.75) calc(var(--u) * 2.5), rgba(190,230,255,0) calc(var(--u) * 2.9)), rgba(90,150,200,.35); }
  `,
  play(place, { visit }, { t, round }) {
    const { stage, width, height, upright, u, still, hero, find, later, move, sound } = place;
    const [dartly, real] = [round === 2, round > 2];
    const chance = chanceOf(visit * 7919 + round);
    const ground = upright ? Math.max(height * 0.66, 114) : height - 9;
    const x = upright ? 42 : width * 0.43;
    const [k, wings] = upright ? [0.29, 0.29] : [0.33, 0.34];
    const heart = ground - (real ? 26 : 16);
    // Two wings that rise from the ash: the left one, and its mirror image.
    const pair = (outer, inner) => [["", 1], ["right", -1]].map(([side]) => `<div class="part ${side}">${put(plume(outer, inner), [-146, -128, 156, 164], wings, 0, 0, "plume")}</div>`).join("");
    const wide = upright ? 56 : Math.min(50, width - x - 25);
    const over = upright ? x : x - 27;
    const stands = upright ? (real ? 78 : 84) : width - 24;
    const guest = dartly ? "" : put(hero("#e5383b", { mouth: "flat", look: [-1, 0], arms: arms([-24, -30], [22, real ? -44 : -30]) }) + (real ? at(22, -44, parasol) : ""), [-60, -156, 140, 160], 0.27, stands, ground + 2, "guest");
    const risen = real
      ? `<div class="part risen" style="${laid(x, heart)}">${pair(ORANGE, GOLD)}${put(path(TRAIN, RED, 'stroke-width="5"') + phoenixOf({ body: GOLD, belly: "#fff0b3", crest: RED, looks: { look: [0, -0.4] } }), [-64, -142, 128, 228], wings, 0, 0)}</div>`
      : `<div class="part risen" style="${laid(x, heart)}">${pair(ORANGE, GOLD)}</div>`;
    const wet = `<div class="part" style="${laid(x, heart + 6)}"><div class="part" style="transform:rotate(-68deg) scale(.85)">${put(plume("#b3856b", "#d0aa8e"), [-146, -128, 156, 164], wings, 0, 0)}</div><div class="part" style="transform:scaleX(-1) rotate(-68deg) scale(.85)">${put(plume("#b3856b", "#d0aa8e"), [-146, -128, 156, 164], wings, 0, 0)}</div>${put(phoenixOf({ body: "#d9b48f", belly: "#efdcc4", crest: "#b3856b", looks: { eyes: "open", look: [0.8, 0.6], gap: 10 } }) + swing(path("M-26 -30Q-31 -20 -26 -16Q-21 -20 -26 -30Z", SKY, 'stroke-width="2.5"'), { y: 34, o: 0, takes: 0.8 }) + swing(path("M24 -10Q19 0 24 4Q29 0 24 -10Z", SKY, 'stroke-width="2.5"'), { y: 34, o: 0, takes: 1.1 }), [-64, -142, 128, 228], wings, 0, 0)}</div>`;
    const lit = real
      ? put(oval(0, 0, 158, 16, "#7cc4ee", 'stroke-width="4"'), [-164, -20, 328, 40], k, x, ground + 3) + wet + put(ash(false), [-124, -60, 248, 64], k, x, ground + 3)
      : dartly
        ? put(fire(-30, -78, 1.5, 0) + fire(30, -78, 1.5, 0.15) + hero("#e5383b", { mouth: "grin", arms: arms([-30, -62], [30, -62]) }) + fire(-13, -100, 1.1, 0.1) + fire(15, -102, 1, 0.2), [-64, -156, 128, 160], upright ? 0.5 : 0.46, x, ground - 2, "self") + put(ash(true), [-124, -60, 248, 64], k, x, ground + 3)
        : put(vapour, [-64, -70, 128, 76], k, x, ground - 94 * k) + put(chicken, [-134, -136, 268, 154], k * 0.95, x, ground - 1, "roast");
    const floor = `<div class="part" style="left:0;top:calc(var(--u) * ${(ground - 5).toFixed(1)});width:100%;height:calc(var(--u) * ${(height - ground + 6).toFixed(1)});background:${real ? "#7e8aa0" : "#c98b52"};border-top:calc(var(--u) * .6) solid ${INK}"></div>`;
    const sparks = times(9, (index) => layer("", { width: 1.6, name: `spark k${index}`, more: `${laid(x + chance(-30, 30), ground - 6)}border-radius:50%;background:${index % 2 ? GOLD : ORANGE};` }));
    const lines = t(`scene_phoenix_${round}`).split("|");
    const mouth = dartly ? [upright ? 42 : x + 24, ground - (upright ? 96 : 66)] : [width - wide - 1, ground - (real ? (upright ? 58 : 43) : 34) - (wide * 144) / 300];
    stage.innerHTML =
      `<div class="full lit"><div class="full" style="background:linear-gradient(${real ? "#aebdd0, #dfe8f2" : "#ffe7b8, #ffd28a"})"></div>${floor}${lit}${guest}${real ? put(alarm, [-80, -18, 160, 70], 0.22, over, 5) : ""}</div>` +
      `<div class="full dusk"><div class="full gloom fades"></div>${layer("", { width: 150, name: "glow", more: laid(x - 75, heart - 90) })}<div class="part" style="${laid(x, heart)}">${times(10, (index) => `<div class="part" style="transform:rotate(${index * 36 + 8}deg)">${layer("", { width: 7, height: 110, name: "ray", more: `left:calc(var(--u) * -3.5);top:calc(var(--u) * -110);background:linear-gradient(0deg, rgba(255,205,100,.6), rgba(255,205,100,0));clip-path:polygon(35% 100%, 65% 100%, 100% 0, 0 0);` })}</div>`)}</div>${risen}${sparks}<div class="fades full">${put(ash(true), [-124, -60, 248, 64], k * 1.1, x, ground + 3)}<div class="part" style="left:0;top:calc(var(--u) * ${(ground + 3).toFixed(1)});width:100%;height:calc(var(--u) * ${(height - ground).toFixed(1)});background:#1a1420"></div></div></div>` +
      (real ? `<div class="full alert">${put(alarm, [-80, -18, 160, 70], 0.22, over, 5)}</div><div class="part rain" style="left:-20%;top:-120%;width:140%;height:120%"></div>` : "") +
      `<div class="part" style="${laid(...mouth)}">${says(lines, wide, dartly ? (upright ? -50 : -110) : 40)}</div>`;

    // From the ash, slowly, as if it were the greatest thing that this evening has seen.
    move(find(".lit"), [{ opacity: 0 }, { opacity: 1 }], { duration: 20, delay: GLOOM + 60 });
    move(find(".glow"), [{ opacity: 0, transform: "scale(.2)" }, { opacity: 0.45, transform: "scale(.55)", offset: 0.35 }, { opacity: 0.35, transform: "scale(.5)", offset: 0.5 }, { opacity: 1, transform: "scale(1)" }], { duration: LONG + 500, delay: GLOOM });
    for (const [index, ray] of [...stage.querySelectorAll(".ray")].entries()) move(ray, [{ opacity: 0, transform: "scaleY(.3)" }, { opacity: 1, transform: "scaleY(1)" }], { duration: 700, delay: RISES + 500 + (index % 3) * 130 });
    for (let index = 0; index < 9; index += 1) move(find(`.k${index}`), [{ opacity: 0, transform: "none" }, { opacity: 1, transform: `translate(${chance(-4, 4) * u}px, ${-14 * u}px)`, offset: 0.2 }, { opacity: 0, transform: `translate(${chance(-14, 14) * u}px, ${-chance(45, 70) * u}px) scale(.3)` }], { duration: 1300, delay: GLOOM + 200 + index * 120, easing: "ease-out" });
    move(find(".risen"), [{ opacity: 0, transform: `translateY(${30 * u}px)` }, { opacity: 1, offset: 0.01 }, { opacity: 1, transform: `translateY(${18 * u}px)`, offset: 0.4 }, { opacity: 1, transform: `translateY(${19 * u}px)`, offset: 0.55 }, { opacity: 1, transform: "none" }], { duration: LONG, delay: RISES, easing: "ease-in-out" });
    for (const wing of stage.querySelectorAll(".risen .plume"))
      move(wing, [{ transform: "rotate(-88deg) scale(.45)" }, { transform: "rotate(-70deg) scale(.6)", offset: 0.45 }, { transform: "rotate(9deg) scale(1.04)", offset: 0.8 }, { transform: "none" }], { duration: LONG + 100, delay: RISES, easing: "ease-in-out" });
    later(GLOOM, () => sound("choir", 0.8));
    const speaks = (after) => {
      move(find(".says"), [{ opacity: 0, transform: "scale(.2)" }, { opacity: 1, transform: "scale(1.12)", offset: 0.6 }, { opacity: 1, transform: "none" }], { duration: 260, delay: after });
      if (!still) later(after + 400, () => sound("crowd-laugh.mp3", 0.8));
    };
    const enters = (after) => dartly || move(find(".guest"), [{ opacity: 1, transform: `translateX(${30 * u}px)` }, { opacity: 1, transform: `translateX(${-2 * u}px) rotate(-6deg)`, offset: 0.7 }, { opacity: 1, transform: "none" }], { duration: 380, delay: after });
    // Somebody has found the light switch.
    const lights = (after) => move(find(".dusk"), [{ opacity: 1 }, { opacity: 0 }], { duration: 40, delay: after });
    return () => {
      if (real) {
        move(find(".alert"), [0, 1, 0, 1, 0, 1, 1, 0, 1, 1, 1].map((opacity) => ({ opacity })), { duration: 900 });
        move(find(".rain"), [{ opacity: 1, transform: "none" }, { opacity: 1, transform: `translateY(${height * 1.15 * u}px)`, offset: 0.3 }, { opacity: 1, transform: `translateY(${height * 1.2 * u}px)`, offset: 0.7 }, { opacity: 0, transform: `translateY(${height * 1.25 * u}px)` }], { duration: 1200, delay: 850 });
        lights(1250);
        enters(2050);
        speaks(2500);
        later(0, () => sound("beeps", 0.6));
        later(850, () => sound("showers", 0.8));
        later(2050, () => sound("drips", 0.7));
        return;
      }
      lights(0);
      move(find(dartly ? ".self" : ".roast"), [{ transform: "scale(1, .9)" }, { transform: "scale(1, 1.05)", offset: 0.5 }, { transform: "none" }], { duration: 300 });
      later(0, () => sound("switches"));
      later(300, () => sound(dartly ? "flares" : "wrong", 0.7));
      enters(650);
      speaks(1050);
    };
  },
};
