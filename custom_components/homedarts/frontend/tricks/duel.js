/*
 * Two have the same score: high noon in the main street. They look each other in the eyes for a long time, and then
 * both draw. The first time there are two flags and nobody hits, the second time it is water, and the third time they
 * make it up.
 */

import { HERO_HATS } from "./hero.js";
import { dies, Sheet } from "./noises.js";
import { arms, at, box, BLUE, BROWN, circle, CREAM, dart, heart, INK, line, mirrored, oval, path, PLAIN, RED, SKY, text, times, WHITE } from "./parts.js";
import { drawing, layer, laid, safe } from "./scene-parts.js";
import { backdrop, hops, journey } from "./scene-ways.js";

const GUNMAN = [-46, -124, 92, 128];
const ready = arms([-24, -18], [24, -18]);
const aims = arms([-24, -18], [36, -46]);
// `up` turns it upwards: on a narrow screen, two of them have no room beside each other.
const flag = (bang, turned, up) => at(36, -46, line("M0 0L34 -6", BROWN, 5) + path("M34 -30L74 -34V-2L34 2Z", WHITE, 'stroke-width="3"') + at(54, -11, ((word) => (turned ? mirrored(word) : word))(text(bang, 0, 0, Math.min(17, 54 / bang.length).toFixed(1), RED, 'text-anchor="middle"'))), up);
const pistol = at(36, -46, path("M-4 8L0 -10H26V-2H12L8 10Z", "#2ec4b6", 'stroke-width="3"') + circle(16, -14, 5, "#ff8fc0", 'stroke-width="2.5"'));
const jet = path("M0 0Q50 -26 104 6", "none").replace("/>", ` stroke="${SKY}" stroke-width="9" stroke-dasharray="16 7"/>`);

// The eyes of one of them, as wide as the screen.
const glare = (brow, iris) =>
  box(-150, -30, 300, 60, 0, CREAM, PLAIN) +
  [-1, 1].map((side) => at(side * 46, 6, oval(0, 0, 26, 17, WHITE) + `<g class="stares">${circle(0, 1, 11, iris, 'stroke-width="3"')}${circle(0, 1, 5, INK, PLAIN)}${circle(3, -2, 2.4, WHITE, PLAIN)}</g>` + path(`M-32 ${side > 0 ? -8 : -22}L32 ${side > 0 ? -22 : -8}V-34H-32Z`, brow))).join("") +
  path("M-150 -30H150V-20Q0 -34 -150 -20Z", brow);

const front = (wide, high, color, sign, dark) =>
  box(0, -high, wide, high, 0, color, 'stroke-width=".7"') + box(-1.5, -high - 4, wide + 3, 6, 0.6, dark, 'stroke-width=".7"') +
  (sign ? box(wide * 0.16, -high + 4, wide * 0.68, 7, 0.5, CREAM, 'stroke-width=".6"') + text(sign, wide / 2, -high + 9.3, 5, INK, 'text-anchor="middle"') : "") +
  [0.14, 0.62].map((share) => box(wide * share, -high + 15, wide * 0.24, 9, 0.4, "#40281a", 'stroke-width=".6"')).join("") + box(wide * 0.36, -16, wide * 0.28, 16, 0.4, "#40281a", 'stroke-width=".6"') + line(`M${wide / 2} -14V-4`, dark, 0.8);

export const duel = {
  name: "duel",
  suits: ({ value }) => value !== null && value !== undefined,
  words: {
    duel_1: ["One of you has to|hit something today.", "Einer muss heute|noch treffen.", "Hoy alguno tendrá|que acertar.", "Il faudra bien que|l’un de vous touche.", "Eén van jullie moet|vandaag nog raken.", "Ktoś z was musi|dziś w coś trafić."],
    duel_2: ["Two aim.|Nobody hits.", "Zwei zielen.|Keiner trifft.", "Dos apuntan.|Nadie acierta.", "Deux visent.|Personne ne touche.", "Twee mikken.|Niemand raakt.", "Dwóch celuje.|Nikt nie trafia."],
    duel_3: ["Shall we just|be friends?", "Wollen wir uns|vertragen?", "¿Y si hacemos|las paces?", "Et si on faisait|la paix ?", "Zullen we het|goedmaken?", "Może zostaniemy|przyjaciółmi?"],
    duel_bang: ["BANG", "PENG", "PUM", "PAN", "PANG", "BUM"],
  },
  ms: 6300,
  punch: 3500,
  noises: {
    strum: () => {
      const sheet = new Sheet(2.4, 231);
      const string = (turn) => Math.sin(turn) + 0.55 * Math.sin(2 * turn) + 0.4 * Math.sin(3 * turn) + 0.22 * Math.sin(5 * turn);
      for (const [start, pitch] of [[0, 220], [0.16, 330], [0.32, 440], [0.62, 392], [0.92, 330]]) sheet.tone(start, 1.3, pitch, pitch * 0.996, 0.24, { fall: 2.4, shape: string });
      return sheet;
    },
    tocks: () => {
      const sheet = new Sheet(1.9, 233);
      for (let index = 0; index < 4; index += 1) sheet.tone(index * 0.46, 0.05, index % 2 ? 1150 : 1500, 1000, 0.7, { fall: 4 }).hiss(index * 0.46, 0.02, () => 3000, dies(0.6));
      return sheet;
    },
    bang: () => new Sheet(0.5, 235).tone(0, 0.09, 700, 180, 0.9).hiss(0, 0.07, () => 1900, dies(1.3)).tone(0.1, 0.3, 880, 440, 0.16, { fall: 2 }),
    squirt: () => new Sheet(0.9, 237).hiss(0, 0.8, (gone) => 2600 - 900 * gone, (gone) => 0.6 * Math.min(1, gone * 12) * (1 - gone) ** 0.6, 3).tone(0, 0.14, 500, 1300, 0.2),
    aww: () => new Sheet(0.9, 239).tone(0, 0.85, 392, 523, 0.3, { fall: 0.8, shape: (turn) => Math.sin(turn) + 0.3 * Math.sin(2 * turn) }).tone(0.05, 0.8, 494, 659, 0.22, { fall: 0.8 }),
    creaks: () => new Sheet(0.7, 241).hiss(0, 0.6, (gone) => 700 + 500 * Math.sin(gone * 5), (gone) => 0.6 * Math.max(0, Math.sin(gone * 130)) * (1 - gone), 14).tone(0.52, 0.16, 140, 60, 1),
  },
  css: `
    .duel .noon { background: linear-gradient(#2f8fd0 0%, #a9dcef 45%, #ffe7b0 66%); }
    .duel .blaze { border-radius: 50%; background: radial-gradient(circle, #fff 0, #fff7cf 30%, rgba(255, 240, 170, 0) 68%); }
    .duel .bar { left: 0; right: 0; background: #07080c; }
    .duel .glare { left: 0; right: 0; overflow: hidden; border-top: calc(var(--u) * .8) solid #07080c; border-bottom: calc(var(--u) * .8) solid #07080c; opacity: 0; }
    .duel .glare > .part { left: 0; }
    .duel .stares { animation: stares 1s steps(2) infinite; }
    @keyframes stares { 50% { transform: translateX(1.6px); } }
    .duel .with { opacity: 0; }
    .duel .water { transform-origin: 0 50%; opacity: 0; }
    .duel .love { opacity: 0; }
    .duel .board-sign { transform-origin: 8% 0; }
    .duel .low { display: flex; align-items: center; justify-content: center; text-align: center; line-height: 1.1; color: #ffe9b8; }
    .duel .low > span { opacity: 0; }
  `,
  play(place, { value }, { t, round }) {
    const { stage, width, height, upright, u, still, hero, find, later, move, sound } = place;
    const street = height * (upright ? 0.66 : 0.68);
    const floor = height * (upright ? 0.84 : 0.9);
    const size = upright ? 31 : 32;
    const tall = (size * 128) / 92;
    const [mine, other] = [upright ? 1 : width * 0.11, width - size - (upright ? 1 : width * 0.11)];
    const words = t(`scene_duel_${round}`).replaceAll("|", upright ? "<br>" : " ");
    const bang = safe(t("scene_duel_bang"));
    const score = safe(value);
    const sheriff = { hat: HERO_HATS.cowboy, eyes: "open" };
    const extra = (turned) => ["", flag(bang, turned, upright && turned ? -42 : 0), pistol, ""][round];
    const held = round > 2 ? ready : aims;
    // Each stands there twice: with the hands down, and as it is once both have drawn.
    const figure = (name, make, left, turned) => {
      const both = [make(ready), make(held) + extra(turned)].map((one, index) => layer(drawing(turned ? mirrored(one) : one, GUNMAN), { width: size, height: tall, name: index ? "with" : "without", more: laid(0, 0) }));
      return `<div class="part ${name}" style="${laid(left, floor - tall * 0.97)}width:calc(var(--u) * ${size});height:calc(var(--u) * ${tall})">${both.join("")}</div>`;
    };
    const houses = upright
      ? at(-4, street, front(34, 58, "#c98d56", "SALOON", "#7b4a28")) + at(32, street, front(26, 44, "#a86f49", "", "#6b3f22")) + at(76, street, front(30, 52, "#d1a06a", "BANK", "#7b4a28"))
      : at(-6, street, front(36, 46, "#c98d56", "SALOON", "#7b4a28")) + at(30, street, front(26, 34, "#a86f49", "", "#6b3f22")) + at(width - 58, street, front(24, 36, "#b67a4c", "", "#6b3f22")) + at(width - 34, street, front(38, 44, "#d1a06a", "BANK", "#7b4a28"));
    const middle = width / 2;
    const wide = upright ? 44 : 40;
    const strip = upright ? 34 : 27;
    const eyes = (kind, top, brow, iris) => `<div class="part glare ${kind}" style="top:calc(var(--u) * ${top.toFixed(1)});height:calc(var(--u) * ${strip})">${layer(drawing(glare(brow, iris), [-100, -30, 200, 60]), { width, height: strip }).replace("<svg", '<svg preserveAspectRatio="xMidYMid slice"')}</div>`;
    const [bars, low] = upright ? [14, 26] : [7, 11];
    const signTop = street - (upright ? 62 : 47);
    stage.innerHTML =
      `<div class="full noon fades"></div>${layer("", { width: 60, name: "blaze fades", more: laid(middle - 30, upright ? 6 : -16) })}` +
      backdrop(place, `<g stroke="${INK}">${houses}</g>` + box(0, street, width, height - street, 0, "#dcae6c", PLAIN) + path(`M${middle - 8} ${street}H${middle + 8}L${middle + 44} ${height}H${middle - 44}Z`, "#e9c68b", PLAIN) + times(16, (index) => oval(((index * 43) % 97) * (width / 97), street + 3 + ((index * 17) % 23) * ((height - street) / 26), 1.4, 0.5, "#b98748", PLAIN)), "fades") +
      layer(drawing(line("M-52 0V150", BROWN, 9) + line("M-56 8H52", BROWN, 8), [-60, -2, 116, 156]), { width: wide * 1.18, height: wide * 1.587, name: "fades", more: laid(middle - wide * 0.61, signTop - 4) }) +
      layer(drawing(line("M-34 -34V-20M34 -34V-20", INK, 3) + box(-50, -21, 100, 40, 4, "#8a5a33") + text(`${score} : ${score}`, 0, 10, Math.min(27, 150 / (2 * score.length + 3)).toFixed(1), CREAM, 'text-anchor="middle"'), [-52, -36, 104, 58]), { width: wide, height: (wide * 58) / 104, name: "board-sign fades", more: laid(middle - wide * 0.45, signTop) }) +
      figure("mine", (hands) => hero(RED, { ...sheriff, look: [1, 0], mouth: "flat", arms: hands }), mine, false) +
      figure("other", (hands) => dart(BLUE, { ...sheriff, look: [1, 0], mouth: "flat", arms: hands }), other, true) +
      (round === 2 ? [[mine + size * 0.96, 1], [other + size * 0.04, -1]].map(([left, side], index) => `<div class="part" style="${laid(left, floor - tall * 0.52)}transform:scaleX(${side})">${layer(drawing(jet, [0, -16, 106, 26]), { width: upright ? 24 : 40, height: upright ? 6 : 10, name: `water w${index}` })}</div>`).join("") : "") +
      (round === 3 ? layer(drawing(heart(0, 2, 17), [-20, -22, 40, 40]), { width: 14, name: "love", more: laid(middle - 7, floor - tall - (upright ? 9 : -1)) }) : "") +
      eyes("one", height * 0.5 - strip - 0.4, RED, "#7a5230") + eyes("two", height * 0.5 + 0.4, BLUE, "#2b6cb0") +
      `<div class="part bar" style="top:0;height:calc(var(--u) * ${bars})"></div><div class="part bar low" style="bottom:0;height:calc(var(--u) * ${low});font-size:calc(var(--u) * ${upright ? 8.4 : 6.6})"><span>${words}</span></div>`;
    sound("strum", 0.6);
    for (const [part, side] of [[".bar", -1], [".low", 1]]) move(find(part), [{ transform: `translateY(${side * 100}%)` }, { transform: "none" }], { duration: 500, delay: 200, easing: "ease-out" });
    // First one looks, then the other, and nothing happens.
    for (const [part, side, delay] of [[".one", -1, 1150], [".two", 1, 1650]]) {
      const hidden = { opacity: 1, transform: `translateX(${side * 102}%)` };
      const shown = { opacity: 1, transform: "none" };
      const all = still ? [{ opacity: 0 }, { opacity: 0 }] : [hidden, { ...shown, offset: 0.1 }, { ...shown, offset: 0.9 }, hidden];
      move(find(part), all, { duration: 3250 - delay, delay, fill: "none", easing: "ease-in-out" });
    }
    later(1200, () => sound("tocks", 0.6));
    move(find(".low > span"), [{ opacity: 0 }, { opacity: 1 }], { duration: 220, delay: 4250 });
    return () => {
      for (const part of stage.querySelectorAll(".without")) move(part, [{ opacity: 1 }, { opacity: 0 }], { duration: 40 });
      for (const part of stage.querySelectorAll(".with")) move(part, [{ opacity: 0 }, { opacity: 1 }], { duration: 40 });
      if (round === 3) {
        // They come together, and it is no duel any more.
        const [to, from] = [middle - size * 0.86, middle - size * 0.14];
        const walks = (part, way) => move(find(part), ...journey(u, { x: 0, y: 0 }, [[650, hops({ x: 0, y: 0 }, { x: way, y: 0, r: 0 }, 3, 3)], [160, [{ x: way, y: 0, r: Math.sign(way) * 9 }]]]));
        walks(".mine", to - mine);
        walks(".other", from - other);
        later(700, () => sound("aww", 0.5));
        move(find(".love"), [{ opacity: 0, transform: "scale(.2)" }, { opacity: 1, transform: "scale(1.2)", offset: 0.6 }, { opacity: 1, transform: "none" }], { duration: 420, delay: 720 });
        later(1500, () => sound("crowd-applause.mp3", 0.5));
        return;
      }
      const jolt = [0, -7, 3, 0].map((turn) => ({ transform: `rotate(${turn}deg)` }));
      move(find(".mine"), jolt, { duration: 260 });
      move(find(".other"), jolt.map(({ transform }) => ({ transform: transform.replace("(", "(-").replace("--", "") })), { duration: 260 });
      if (round === 1) {
        sound("bang", 0.8);
        later(130, () => sound("bang", 0.7));
      } else {
        sound("squirt", 0.6);
        for (const part of stage.querySelectorAll(".water")) move(part, [{ opacity: 0, transform: "scaleX(0)" }, { opacity: 1, transform: "none", offset: 0.3 }, { opacity: 1, transform: "none", offset: 0.85 }, { opacity: 0, transform: "none" }], { duration: 900 });
      }
      // Something was hit after all: the sign, which hangs on one nail now.
      move(find(".board-sign"), [0, 34, 17, 29, 23].map((turn) => ({ transform: `rotate(${turn}deg)` })), { duration: 620, delay: 420, easing: "ease-in-out" });
      later(420, () => sound("creaks", 0.6));
      later(1300, () => sound("crowd-laugh.mp3", 0.6));
    };
  },
};
