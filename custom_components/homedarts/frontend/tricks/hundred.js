/*
 * "Your 180": the best visit of the match gets the show of a real one, whatever it was worth. The number runs up to
 * 180, the hall goes wild, and then a small star appears beside it, with its footnote. The number that it really was
 * has the last word.
 */

import { Sheet } from "./noises.js";
import { CHEERING, circle, GOLD, INK, text } from "./parts.js";
import { chanceOf, drawing, layer, laid, safe } from "./scene-parts.js";

// When the number is there, in milliseconds.
const LANDS = 1650;
const COUNTS = 26;
const PAPER = ["#ff4d6d", "#ffd166", "#4cc9f0", "#80ed99", "#f72585", "#ffffff"];
const RED_STAR = 'text-anchor="middle" style="stroke:#fff;stroke-width:9px;paint-order:stroke"';

export const hundred = {
  name: "hundred",
  // Games without sums have no such number, and a real 180 has a show of its own.
  suits: ({ value }) => value > 0 && value < 180,
  // The footnotes of a 180 that was none, and the end of it.
  words: {
    hundred_1: ["* felt like it", "* gefühlt", "* o eso parecía", "* ressenti", "* gevoelsmatig", "* tak się zdawało"],
    hundred_2: ["** felt even more like it", "** noch mehr gefühlt", "** ahora más todavía", "** très, très ressenti", "** nog meer gevoeld", "** prawie na pewno"],
    hundred_3: ["*** getting closer", "*** langsam wird es echt", "*** ya casi, casi", "*** ça se rapproche", "*** het begint erop te lijken", "*** coraz bliżej"],
    hundred_best: ["Your best so far!", "Dein Bester bis jetzt!", "¡Tu mejor turno!", "Ta meilleure volée !", "Jouw beste tot nu toe!", "Twój nowy rekord!"],
  },
  ms: 6900,
  punch: 3400,
  noises: {
    tick: () => new Sheet(0.06, 59).tone(0, 0.05, 1250, 1250, 0.4, { fall: 4 }).hiss(0, 0.012, () => 3000, () => 0.3),
    // The needle of a record player that somebody takes off.
    scratch: () => new Sheet(0.4, 61).hiss(0, 0.13, (gone) => 700 + 2600 * gone, () => 1.1, 5).hiss(0.15, 0.2, (gone) => 3200 - 2700 * gone, (gone) => 1.3 - gone, 5),
    pling: () => new Sheet(0.9, 67).tone(0, 0.85, 1568, 1568, 0.4).tone(0, 0.6, 3136, 3136, 0.16).tone(0, 0.3, 4710, 4710, 0.08),
  },
  css: `
    .hundred .dark { background: radial-gradient(circle at 50% 45%, #1b1440 0, #07060f 70%); }
    .hundred .cone { height: 150%; opacity: .34; transform-origin: 50% 0; -webkit-clip-path: polygon(47% 0, 53% 0, 100% 100%, 0 100%); clip-path: polygon(47% 0, 53% 0, 100% 100%, 0 100%); background: linear-gradient(#fff, rgba(255, 255, 255, 0) 88%); }
    .hundred .number text { stroke-width: 9px; paint-order: stroke; }
    .hundred .burst { background: #fff; opacity: 0; }
    .hundred .bit { border-radius: 12%; opacity: 0; }
    .hundred .star { opacity: 0; }
    .hundred .note { left: 6%; right: 6%; text-align: center; opacity: 0; }
    .hundred .note > span { display: inline-block; padding: .32em .8em; border-radius: .35em; background: #fff8e4; color: #1d2433; font-size: calc(var(--u) * 5.4); line-height: 1.22; transform: rotate(-1deg); }
    .hundred .who { left: 0; right: 0; text-align: center; font-size: calc(var(--u) * 8.4); letter-spacing: .06em; text-transform: uppercase; color: #ffe9a8; opacity: 0; white-space: nowrap; }
    .hundred .face { opacity: 0; }
  `,
  play(place, { visit, value }, { name, t, round }) {
    const { stage, width, height, upright, u, still, hero, find, later, move, sound } = place;
    const chance = chanceOf(visit * 31 + 11);
    // More stars are smaller, and all of them stay on the screen.
    const star = [150, 120, 100][round - 1];
    const stars = star * 0.055 * round;
    const high = upright ? 46 : 41;
    const size = high * 2.05;
    const top = upright ? height * 0.42 - high / 2 : 19.5;
    const middle = width / 2;
    const bits = Array.from({ length: still ? 0 : 30 }, (_, index) => layer("", { width: chance(1.4, 3), height: chance(2, 3.8), name: "bit", more: `${laid(middle, top + high / 2)}background:${PAPER[index % PAPER.length]};` }));
    const gold = `<linearGradient id="gold" x2="0" y2="1"><stop offset="0" stop-color="#fff6c9"/><stop offset=".48" stop-color="#ffd23f"/><stop offset=".52" stop-color="#f09a00"/><stop offset="1" stop-color="#ffe27a"/></linearGradient>`;
    const digits = `<svg viewBox="-150 -74 300 148"><defs>${gold}</defs><text y="50" font-size="142" text-anchor="middle" fill="url(#gold)" stroke="${INK}" stroke-linejoin="round">0</text></svg>`;
    const face = circle(0, 0, 48, "#2a2350", `stroke="${GOLD}" stroke-width="7"`) + `<g transform="translate(0 47) scale(.82)">${hero("#e5383b", { arms: CHEERING, mouth: "grin" })}</g>`;
    const cone = (side, share) => `<div class="part cone ${side}" style="${laid(width * share - 28, -12)}width:calc(var(--u) * 56);"></div>`;
    stage.innerHTML =
      `<div class="full dark fades"></div>${cone("left", 0.08)}${cone("right", 0.92)}` +
      layer(drawing(face, [-52, -52, 104, 104]), { width: 20, name: "face", more: laid(middle - 10, top - 17.5) }) +
      layer(digits, { width: size, height: high, name: "number", more: laid(middle - size / 2, top) }) +
      `<div class="part who" style="top:calc(var(--u) * ${(top + high - 1).toFixed(1)})">${safe(name)}</div>` +
      layer(drawing(text("*".repeat(round), 0, star * 0.52, star, "#ff3b4e", RED_STAR), [-40, -40, 80, 80]), { width: 17, name: "star", more: laid(Math.min(middle + (upright ? 31 : size * 0.41), width - stars - 10), top - (upright ? 11 : 4)) }) +
      `<div class="part note" style="top:calc(var(--u) * ${(top + high + (upright ? 12 : 10.5)).toFixed(1)})"><span>${safe(t(`scene_hundred_${round}`))}</span></div>` +
      `${bits.join("")}<div class="full burst"></div>`;
    const number = find(".number text");
    const shows = (points) => (number.textContent = points);
    for (const [side, from, to] of [["left", -34, 4], ["right", 34, -4]])
      move(find(`.${side}`), [from, to - from * 0.4, from * 0.6, to].map((turn) => ({ transform: `rotate(${turn}deg)` })), { duration: 3300, easing: "ease-in-out" });
    let roars = null;
    const lands = () => {
      shows(180);
      sound("desk-boom.mp3");
      roars = sound("desk-cheer-180.mp3");
      const pops = (part, from, delay) => move(find(part), [{ opacity: 0, transform: from }, { opacity: 1, transform: "scale(1.08)", offset: 0.6 }, { opacity: 1, transform: "none" }], { duration: 440, delay });
      move(find(".number"), [{ transform: "scale(1.7)" }, { transform: "scale(.93)", offset: 0.45 }, { transform: "scale(1.04)", offset: 0.7 }, { transform: "none" }], { duration: 420, easing: "ease-out" });
      move(find(".burst"), [{ opacity: 0.5 }, { opacity: 0 }], { duration: 380 });
      pops(".face", `translateY(${14 * u}px) scale(.3)`, 90);
      pops(".who", "scale(.4)", 160);
      for (const bit of stage.querySelectorAll(".bit")) {
        const [side, up] = [chance(-0.57, 0.57) * width, height * chance(0.25, 0.65)];
        const flies = [{ opacity: 1, transform: "scale(.4)", easing: "cubic-bezier(.1,.7,.4,1)" }, { opacity: 1, transform: `translate(${side * 0.8 * u}px, ${-up * u}px) rotate(${chance(0, 400)}deg)`, offset: 0.24, easing: "cubic-bezier(.4,0,.8,.8)" }, { opacity: 1, transform: `translate(${side * u}px, ${height * 0.75 * u}px) rotate(${chance(-750, 750)}deg)` }];
        move(bit, flies, { duration: chance(2300, 3400), delay: chance(0, 120) });
      }
    };
    const truly = () => {
      find(".note > span").textContent = t("scene_hundred_best");
      shows(value);
    };
    if (still) {
      // The number that it was, at once: nobody has to read two things.
      lands();
      return () => {
        truly();
        move(find(".note"), [{ opacity: 0 }, { opacity: 1 }], { duration: 1 });
      };
    }
    sound("desk-roll.mp3", 0.8);
    // Faster and faster, up to the number that everybody waits for.
    for (let step = 1; step <= COUNTS; step += 1)
      later(LANDS * (step / COUNTS) ** 0.72 * 0.94, () => {
        shows(Math.round(179 * (step / COUNTS) ** 1.25));
        if (step % 3 === 0) sound("tick", 0.35);
      });
    move(find(".number"), [{ transform: "scale(.42)", opacity: 0 }, { transform: "scale(.46)", opacity: 1, offset: 0.1 }, { transform: "scale(.7)", opacity: 1 }], { duration: LANDS - 60, easing: "ease-in" });
    later(LANDS, lands);
    return () => {
      // The hall falls silent at once: what is that star?
      roars.then((roar) => roar?.volume(0, 0.08));
      sound("scratch", 0.7);
      move(find(".star"), [{ opacity: 0, transform: "scale(4) rotate(-90deg)" }, { opacity: 1, transform: "scale(.85) rotate(10deg)", offset: 0.6 }, { opacity: 1, transform: "none" }], { duration: 340, delay: 260 });
      later(400, () => sound("pling", 0.6));
      move(find(".note"), [{ opacity: 0, transform: `translateY(${16 * u}px)` }, { opacity: 1, transform: `translateY(${-1.2 * u}px)`, offset: 0.7 }, { opacity: 1, transform: "none" }], { duration: 380, delay: 620 });
      later(850, () => sound("crowd-laugh.mp3", 0.7));
      later(1900, () => {
        truly();
        sound("desk-button.mp3", 0.8);
        sound("crowd-applause.mp3", 0.8);
        move(find(".star"), [{ opacity: 1, transform: "none" }, { opacity: 0, transform: `translateY(${30 * u}px) rotate(160deg)` }], { duration: 420, easing: "ease-in" });
        move(find(".number"), [{ transform: "scaleY(.05)" }, { transform: "scale(1.12)", offset: 0.55 }, { transform: "none" }], { duration: 340, easing: "ease-out" });
      });
    };
  },
};
