/*
 * The match is over, and whoever came last gets a ceremony of the same size: a curtain, a drum roll, and a place.
 * The second time there is a cup as well, a very small one, and the third time a speech.
 */

import { dies, Sheet } from "./noises.js";
import { arms, at, box, circle, dart, GOLD, INK, label, line, path, PLAIN, RED, text, times, WHITE } from "./parts.js";
import { drawing, layer, laid, safe } from "./scene-parts.js";
import { backdrop } from "./scene-ways.js";

const BRONZE = "#cd7f32";
const FIGURE = [-46, -124, 92, 128];
const medal = (place) => line("M-10 -30L0 -10M10 -30L0 -10", "#3a86ff", 5) + circle(0, 2, 14, BRONZE) + circle(0, 2, 10, "#e09a55", 'stroke-width="2"') + label(place, 0, 7.5, 15, INK);
const cup = path("M-14 -20H14V-6Q12 10 0 10T-14 -6Z", BRONZE) + line("M-14 -15H-23Q-23 0 -11 0M14 -15H23Q23 0 11 0M0 10V18", INK, 3.5) + box(-9, 17, 18, 6, 2, BRONZE, 'stroke-width="3"');
const cushion = path("M-46 4Q-52 -10 -36 -8H36Q52 -10 46 4Q52 22 36 18H-36Q-52 22 -46 4Z", "#7b2ff2") + [-44, 44].map((x) => circle(x, 17, 5, GOLD, 'stroke-width="2.5"')).join("");
// Somebody small brings it, on a cushion.
const carrier = dart("#3a86ff", { arms: arms([-30, -98], [30, -98]), mouth: "oh", look: [0.6, -1] }) + at(0, -122, cushion + at(0, -13, cup, 0, 0.55));
const speaker = line("M0 0V64M-16 64H16", INK, 5) + line("M0 0L10 -14", INK, 5) + circle(13, -20, 8, "#3a4150", 'stroke-width="3"');
// A speech without an end: it hangs down the podium.
const speech = path("M-15 -14H15V150Q8 158 0 150T-15 150Z", WHITE, 'stroke-width="3"') + times(17, (index) => line(`M-9 ${-6 + index * 9}H${9 - (index % 3) * 4}`, "#9aa7ba", 2.4));

// Folds of velvet, as wide as half of the stage.
const curtain = (width, height) => {
  const folds = 7;
  const each = width / folds;
  return box(0, 0, width, height, 0, "#a3122a", PLAIN) + times(folds, (index) => box(index * each, 0, each * 0.42, height, 0, index % 2 ? "#7d0c1f" : "#8b0f24", PLAIN) + box((index + 0.62) * each, 0, each * 0.16, height, 0, "#c4253f", PLAIN)) + box(0, height - 3.4, width, 3.4, 0, GOLD, PLAIN);
};

export const award = {
  name: "award",
  // Only over the numbers of the match: above them is the winner, with the button for the rematch.
  part: ".summary",
  suits: ({ value }) => value > 2,
  words: {
    award_place: ["PLACE {n} OF {n}", "PLATZ {n} VON {n}", "PUESTO {n} DE {n}", "PLACE {n} SUR {n}", "PLAATS {n} VAN {n}", "MIEJSCE {n} Z {n}"],
    award_3: ["Bronze!", "Bronze!", "¡Bronce!", "Du bronze !", "Brons!", "Brąz!"],
    award_more: ["Almost bronze!", "Fast Bronze!", "¡Casi bronce!", "Presque du bronze !", "Bijna brons!", "Prawie brąz!"],
    award_2nd: ["Small, but all yours.", "Klein, aber deiner.", "Pequeña, pero tuya.", "Petite, mais à toi.", "Klein, maar van jou.", "Małe, ale własne."],
    award_3rd: ["“I’d like to thank the wall.”", "„Ich danke der Wand.“", "«Doy las gracias a la pared.»", "« Je remercie le mur. »", "‘Ik bedank de muur.’", "„Dziękuję ścianie”."],
  },
  ms: 6500,
  punch: 3300,
  noises: {
    curtain: () => new Sheet(1.1, 251).hiss(0, 1, (gone) => 500 + 900 * Math.sin(Math.PI * gone), (gone) => 0.6 * Math.sin(Math.PI * gone), 1.4),
    trumpet: () => {
      const sheet = new Sheet(1.7, 253);
      const brass = (turn) => Math.sin(turn) + 0.55 * Math.sin(2 * turn) + 0.4 * Math.sin(3 * turn) + 0.2 * Math.sin(4 * turn);
      for (const [start, long, pitch] of [[0, 0.16, 392], [0.18, 0.16, 392], [0.36, 0.16, 392], [0.54, 1.1, 523]]) for (const more of [1, 1.26, 1.5]) sheet.tone(start, long, pitch * more, pitch * more, 0.16, { fall: 0.8, shape: brass });
      return sheet;
    },
    medal: () => new Sheet(0.7, 255).tone(0, 0.65, 2093, 2090, 0.5, { fall: 3 }).tone(0, 0.4, 4186, 4180, 0.2, { fall: 4 }),
    unrolls: () => new Sheet(0.8, 257).hiss(0, 0.7, (gone) => 2400 - 1300 * gone, (gone) => 0.5 * Math.abs(Math.sin(gone * 60)) * (1 - gone) ** 0.4, 2).tone(0.7, 0.08, 220, 120, 0.7).hiss(0.7, 0.04, () => 900, dies(0.6)),
  },
  css: `
    .award .hall { background: radial-gradient(circle at 50% 34%, #54307a 0, #2a1546 52%, #150a26 100%); }
    .award .cone { background: linear-gradient(rgba(255, 246, 200, .66), rgba(255, 246, 200, .1)); clip-path: polygon(44% 0, 56% 0, 100% 100%, 0 100%); transform-origin: 50% 0; }
    .award .drape { top: 0; bottom: 0; }
    .award .drape.right { right: 0; }
    .award .plate, .award .line { left: 0; right: 0; text-align: center; opacity: 0; text-shadow: 0 calc(var(--u) * .5) 0 rgba(0, 0, 0, .55); }
    .award .line { color: #ffcf8a; }
    .award .falls, .award .brings { opacity: 0; }
    .award .paper { clip-path: inset(0 0 88% 0); }
    .award .bit { opacity: 0; }
  `,
  play(place, { value }, { t, round }) {
    const { stage, width, height, upright, u, still, hero, find, later, move, sound } = place;
    const floor = height * (upright ? 0.86 : 0.92);
    const size = upright ? 38 : 29;
    const tall = (size * 128) / 92;
    const [step, rise] = upright ? [27, 13] : [31, 9];
    const middle = width / 2;
    // The others have gone already: only the lowest place is taken.
    const heights = [rise * 1.8, rise * 2.6, rise];
    const stands = middle + step;
    const steps = heights.map((high, index) => box(middle + (index - 1.5) * step, floor - high, step, high, 0.8, ["#8894a8", "#d3a92a", BRONZE][index], `stroke="${INK}" stroke-width=".7"`) + text([2, 1, value][index], middle + [-1, 0, 0.68][index] * step, floor - high + rise * 0.76, rise * 0.72, WHITE, 'text-anchor="middle"')).join("");
    const top = floor - rise;
    const words = t("scene_award_place").replaceAll("{n}", safe(value));
    const end = [t(value > 3 ? "scene_award_more" : "scene_award_3"), t("scene_award_2nd"), t("scene_award_3rd")][round - 1];
    const large = Math.min(upright ? 12 : 11.5, (width - 10) / (words.length * 0.68));
    const small = Math.min(large * 0.86, (width - 8) / (end.length * 0.6));
    const title = height * (upright ? 0.12 : 0.03);
    const half = width / 2 + 1;
    // On an upright screen the speech is on its other side, where there is room.
    const side = upright ? -1 : 1;
    const holds = round < 3 ? arms([-28, -58], [28, -58]) : upright ? arms([-24, -44], [26, -40]) : arms([-26, -40], [24, -44]);
    const person = hero(RED, { mouth: "smile", arms: holds }) + `<g class="falls">${at(0, -5, medal(value), 0, 0.82)}</g>`;
    const lonely = [[-30, 0], [18, 500], [2, 1100]].slice(0, round);
    stage.innerHTML =
      `<div class="full hall"></div>${backdrop(place, box(0, floor, width, height - floor, 0, "#6d4226", PLAIN) + line(`M0 ${floor}H${width}`, "#c08a4a", 1) + steps)}` +
      layer("", { width: size * 2.1, height: floor + 1, name: "cone", more: laid(stands - size * 1.05, 0) }) +
      layer(drawing(person, FIGURE), { width: size, height: tall, name: "stands", more: laid(stands - size / 2, top - tall * 0.97) }) +
      (round === 2 ? layer(drawing(carrier, [-54, -160, 108, 164]), { width: size, height: (size * 164) / 108, name: "brings", more: laid(stands - size * (upright ? 1.3 : 1.45), floor - size * 1.42) }) : "") +
      (round === 3 ? layer(drawing(speaker, [-20, -34, 46, 102]), { width: size * 0.42, height: size * 0.93, name: "fades", more: laid(stands + size * (upright ? -0.94 : 0.52), top - size * 0.93) }) + layer(drawing(speech, [-18, -18, 36, 180]), { width: size * 0.24, height: size * 1.2, name: "paper", more: laid(stands + size * (side * 0.29 - 0.12), top - tall * 0.44) }) : "") +
      lonely.map(([x, _], index) => layer("", { width: 2.6, height: 1.6, name: `bit b${index}`, more: `${laid(stands + x, -4)}background:${[GOLD, "#ff5d8f", "#4dd0a5"][index]};` })).join("") +
      `<div class="part drape left" style="left:0;width:calc(var(--u) * ${half.toFixed(1)})">${backdrop({ width: half, height }, curtain(half, height))}</div><div class="part drape right" style="width:calc(var(--u) * ${half.toFixed(1)})">${backdrop({ width: half, height }, curtain(half, height))}</div>` +
      `<div class="part plate" style="top:calc(var(--u) * ${title.toFixed(1)});font-size:calc(var(--u) * ${large.toFixed(2)})">${words}</div>` +
      `<div class="part line" style="top:calc(var(--u) * ${(title + large * 1.2).toFixed(1)});font-size:calc(var(--u) * ${small.toFixed(2)})">${end}</div>`;
    const open = (kind, way) => move(find(kind), [{ transform: "none" }, { transform: `translateX(${way * (upright ? 94 : 88)}%)` }], { duration: 1050, delay: 450, easing: "cubic-bezier(.5,0,.3,1)" });
    open(".left", -1);
    open(".right", 1);
    later(400, () => sound("curtain", 0.5));
    // The light looks for the winner first, and nobody is there.
    const turns = [26, 26, 9, 17, 0];
    move(find(".cone"), turns.map((turn) => ({ transform: `rotate(${turn}deg)` })), { duration: 1500, delay: 900, easing: "ease-in-out" });
    later(1300, () => sound("desk-roll.mp3", 0.4));
    const shows = (kind, delay) => move(find(kind), [{ opacity: 0, transform: "scale(1.6)" }, { opacity: 1, transform: "scale(.96)", offset: 0.75 }, { opacity: 1, transform: "none" }], { duration: 260, delay });
    shows(".plate", 2450);
    return () => {
      sound("trumpet", 0.6);
      shows(".line", 0);
      move(find(".falls"), [{ opacity: 1, transform: `translateY(-90px)` }, { opacity: 1, transform: "translateY(3px)", offset: 0.75 }, { opacity: 1, transform: "none" }], { duration: 380, delay: 120, easing: "ease-in" });
      later(420, () => sound("medal", 0.5));
      const jumps = [0, -6, 0, -4, 0].map((high) => ({ transform: `translateY(${high * u * 0.6}px)` }));
      move(find(".stands"), jumps, { duration: 700, delay: 520 });
      if (round === 2) {
        move(find(".brings"), [{ opacity: 1, transform: `translateX(${-width * 0.7 * u}px)` }, { opacity: 1, transform: "none" }], { duration: 700, delay: 500, easing: "ease-out" });
      } else if (round === 3) {
        move(find(".paper"), [{ clipPath: "inset(0 0 88% 0)" }, { clipPath: "inset(0 0 0 0)" }], { duration: 700, delay: 900, easing: "ease-in" });
        later(900, () => sound("unrolls", 0.6));
      }
      if (still) return;
      // The confetti: all of it.
      lonely.forEach(([, delay], index) => move(find(`.b${index}`), [0, 1, 2, 3, 4, 5].map((at_) => ({ opacity: 1, transform: `translate(${(at_ % 2 ? 3 : -3) * u}px, ${(at_ / 5) * (floor + 2) * u}px) rotate(${at_ * 130}deg)` })), { duration: 1900, delay: 700 + delay * 0.4 }));
      later(700, () => sound("crowd-applause.mp3", 0.6));
    };
  },
};
