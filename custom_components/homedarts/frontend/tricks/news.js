/*
 * Breaking news: somebody hit something. The program is interrupted, a dart reports from the place, and the police
 * fence it off. The second time the board is a witness who wants to stay unknown, and the third time the tape gets the
 * reporter as well.
 */

import { dies, Sheet } from "./noises.js";
import { at, board, box, circle, INK, label, line, path } from "./parts.js";
import { drawing, layer, laid, safe } from "./scene-parts.js";

const STRIPES = "repeating-linear-gradient(-55deg, #ffd21f 0, #ffd21f calc(var(--u) * 5), #15181f calc(var(--u) * 5), #15181f calc(var(--u) * 8))";
const microphone = at(25, -57, line("M0 0V22", INK, 6) + circle(0, -5, 8.5, "#3a4150", 'stroke-width="3"') + line("M-7 -7H7M-6 -2H6", "#8b93a1", 2), -24);
// The board with the dart that is in the news.
const place = board(60, { eyes: "open", mouth: "oh" }) +
  at(0, -50, line("M0 0V-22", "#7f8b9b", 6) + box(-7, -66, 14, 46, 6, "#fff4dc") + path("M0 -62C-26 -74 -24 -100 -16 -104Q-6 -100 0 -88Q6 -100 16 -104C24 -100 26 -74 0 -62Z", "#e5383b"), 16, 0.42);
const proof = (number) => path("M-26 24L-14 -24H14L26 24Z", "#ffd21f") + label(number, 0, 14, 36, INK);

const worthOf = (bed) => (bed === "BULL" ? 50 : { D: 2, T: 3 }[bed[0]] * Number(bed.slice(1)));
// What is worth a report: the bull, or the best treble or double.
const reportOf = (beds = []) => beds.filter((bed) => /^(T|D|BULL)/.test(bed)).sort((one, other) => worthOf(other) - worthOf(one))[0];

export const news = {
  name: "news",
  suits: (fact, { beds }) => Boolean(reportOf(beds)),
  words: {
    news_title: ["BREAKING NEWS", "EILMELDUNG", "ÚLTIMA HORA", "FLASH SPÉCIAL", "EXTRA NIEUWS", "PILNE"],
    // For whoever plays without a name.
    news_who: ["Somebody", "Jemand", "Alguien", "Quelqu’un", "Iemand", "Ktoś"],
    news_T: ["treble {n}", "Triple-{n}", "triple {n}", "triple {n}", "triple {n}", "potrójne {n}"],
    news_D: ["double {n}", "Doppel-{n}", "doble {n}", "double {n}", "dubbel {n}", "podwójne {n}"],
    news_B: ["bullseye", "Bullseye", "bull", "bull", "bull", "sam środek"],
    news_head_1: ["{name} hits it!", "{name} trifft!", "¡{name} acierta!", "{name} touche !", "{name} raakt iets!", "{name} trafia!"],
    news_head_2: ["{name} did it again!", "{name} trifft schon wieder!", "¡{name} acierta otra vez!", "{name} récidive !", "{name} raakt wéér iets!", "{name} znów trafia!"],
    news_head_3: ["{name} can’t stop!", "{name} hört nicht auf!", "¡{name} no para!", "{name} ne s’arrête plus !", "{name} is niet te stoppen!", "{name} nie odpuszcza!"],
    news_end_1: ["Police investigate.", "Polizei ermittelt.", "La policía investiga.", "La police enquête.", "Politie onderzoekt.", "Policja bada sprawę."],
    news_end_2: ["Witness: “I saw it all.”", "Zeuge: „Ich hing nur da.“", "Testigo: «Lo vi todo.»", "Témoin : « J’ai tout vu. »", "Getuige: ‘Ik hing daar maar.’", "Świadek „Widziałem!”"],
    news_end_3: ["Reporter under arrest.", "Reporter auch verhaftet.", "Reportero detenido.", "Le reporter est arrêté.", "Verslaggever ook opgepakt.", "Reporter w areszcie."],
    news_tape: ["DO NOT CROSS", "BITTE NICHT BETRETEN", "NO PASAR", "NE PAS FRANCHIR", "NIET BETREDEN", "NIE WCHODZIĆ"],
    news_1: ["Neighbours in shock", "Nachbarn unter Schock", "Vecinos en shock", "Voisins sous le choc", "Buren in shock", "Sąsiedzi w szoku"],
    news_2: ["Experts call it luck", "Experten: „Zufall“", "Expertos: «Pura suerte»", "Experts : « Un hasard »", "Experts: ‘Toeval’", "Eksperci mówią o farcie"],
    news_3: ["Wall sighs with relief", "Wand atmet auf", "La pared respira", "Le mur respire", "Muur haalt opgelucht adem", "Ściana oddycha z ulgą"],
  },
  ms: 6000,
  punch: 3300,
  noises: {
    alarm: () => {
      const sheet = new Sheet(1.7, 71);
      const brass = (turn) => Math.sin(turn) + 0.6 * Math.sin(2 * turn) + 0.45 * Math.sin(3 * turn) + 0.25 * Math.sin(4 * turn);
      for (const [start, long, pitch] of [[0, 0.13, 523], [0.15, 0.13, 523], [0.3, 0.13, 523], [0.45, 0.42, 784], [0.9, 0.7, 622]])
        for (const more of [1, 1.5, 0.5]) sheet.tone(start, long, pitch * more, pitch * more, 0.17, { fall: 1, shape: brass });
      return sheet.tone(0.45, 0.4, 90, 45, 0.7).tone(0.9, 0.5, 80, 40, 0.7);
    },
    tape: () => new Sheet(0.5, 75).hiss(0, 0.42, (gone) => 1200 + 2600 * gone, (gone) => 0.4 + gone, 2).hiss(0.42, 0.05, () => 1800, dies(1.8)),
    stamp: () => new Sheet(0.4, 77).tone(0, 0.09, 330, 240, 0.8).hiss(0, 0.03, () => 1200, dies(1)),
  },
  css: `
    .news .studio { background: linear-gradient(#0c1d3f, #15356b 60%, #0a1730); }
    .news .light { top: calc(var(--u) * -60); border-radius: 50%; opacity: 0; animation: beacon 1.1s ease-in-out .3s infinite; }
    .news .light.one { left: calc(var(--u) * -50); background: radial-gradient(circle, #2f7bff, rgba(47, 123, 255, 0) 65%); }
    .news .light.two { right: calc(var(--u) * -50); background: radial-gradient(circle, #ff2f45, rgba(255, 47, 69, 0) 65%); animation-delay: .85s; }
    @keyframes beacon { 0%, 100% { opacity: 0; } 35% { opacity: .75; } }
    .news.still .light { opacity: .45; }
    .news .live { left: calc(var(--u) * 4); top: calc(var(--u) * 4); padding: .18em .6em; border-radius: .2em; background: #e10f2b; font-size: calc(var(--u) * 4.6); letter-spacing: .08em; }
    .news .bar { left: 0; right: 0; bottom: calc(var(--u) * 7.4); }
    .news .red { background: #d90d28; font-size: calc(var(--u) * 6.4); padding: .12em calc(var(--u) * 4); letter-spacing: .07em; }
    .news .head { background: #fff; color: #10131b; padding: .1em calc(var(--u) * 4) .14em; white-space: nowrap; overflow: hidden; }
    .news .ticker { left: 0; right: 0; bottom: 0; height: calc(var(--u) * 7.4); background: #ffd21f; color: #10131b; overflow: hidden; font-size: calc(var(--u) * 4.6); line-height: calc(var(--u) * 7.4); white-space: nowrap; }
    .news .ticker > span { position: absolute; left: 0; }
    .news .tape { left: -20%; width: 140%; height: calc(var(--u) * 7.4); background: ${STRIPES}; display: flex; align-items: center; justify-content: space-around; opacity: 0; }
    .news .tape > b { background: #ffd21f; color: #15181f; padding: 0 .7em; font-size: calc(var(--u) * 4.6); line-height: calc(var(--u) * 7.4); letter-spacing: .1em; white-space: nowrap; }
    .news .proof, .news .hides { opacity: 0; }
    .news .hides { background: #05070c; }
  `,
  play({ stage, width, height, upright, u, still, hero, find, later, soon, move, sound }, fact, { name, beds, t, round }) {
    const found = reportOf(beds);
    const bed = t(`scene_news_${found[0]}`).replace("{n}", found.slice(1));
    const who = name || t("scene_news_who");
    const words = (key) => safe(t(`scene_news_${key}`).replace("{name}", who));
    const [head, end] = [words(`head_${round}`), words(`end_${round}`)];
    const [size, reporter] = upright ? [74, 56] : [39, 33];
    const middle = upright ? height * 0.32 : 31;
    const [x, stands] = upright ? [width * 0.54, width * 0.3] : [width * 0.66, width * 0.24];
    const large = Math.min(upright ? 13 : 11.5, (width - 8) / (Math.max(head.length, end.length) * 0.6));
    // A witness has to be seen above the tape.
    const low = middle + size * (round > 1 ? 0.2 : 0.06);
    const floor = height - 17.4 - large * 1.4;
    const crossed = (kind, top, turn) => `<div class="part tape ${kind}" data-turn="${turn}" style="top:calc(var(--u) * ${top.toFixed(1)})">${`<b>${words("tape")}</b>`.repeat(3)}</div>`;
    // One more of each with every round.
    const proofs = [[0.12, -0.5], [-0.5, -0.36], [0.34, -0.1]].slice(0, round);
    const line = [`${safe(`${who}: ${bed}`)}`, words("1"), words("2"), words("3")].join(" +++ ");
    stage.innerHTML =
      `<div class="full studio fades"></div>${layer("", { width: 120, name: "light one" })}${layer("", { width: 120, name: "light two" })}` +
      `<div class="part scene-board" style="${laid(x - size / 2, middle - size / 2)}">${layer(drawing(place, [-66, -100, 132, 166]), { width: size, height: (size * 166) / 132, more: `top:calc(var(--u) * ${((-size * 34) / 132).toFixed(1)});` })}` +
      `${round > 1 ? layer("", { width: size * 0.42, height: size * 0.11, name: "hides", more: laid(size * 0.29, size * 0.405) }) : ""}</div>` +
      proofs.map(([left, top], index) => layer(drawing(proof(index + 1), [-30, -30, 60, 60]), { width: 13, name: "proof", more: laid(x + size * left, middle + size * top) })).join("") +
      crossed("under", low + size * 0.04, 10) + crossed("over", low, -7) +
      `<div class="part reporter" style="${laid(stands - reporter / 2, floor - reporter * 1.3)}">${layer(drawing(hero("#3a86ff", { mouth: "oh" }) + microphone, [-50, -128, 100, 132]), { width: reporter, height: reporter * 1.32, name: "talks" })}</div>` +
      (round > 2 ? crossed("round-him", floor - reporter * 0.3, 4) : "") +
      `<div class="part live">LIVE</div>` +
      `<div class="part bar"><div class="red">${words("title")}</div><div class="head" style="font-size:calc(var(--u) * ${large.toFixed(2)})">${head}</div></div>` +
      `<div class="part ticker"><span>+++ ${line} +++ ${line} +++</span></div>`;
    sound("alarm", 0.75);
    const slides = (part, from, delay, duration = 420) => move(find(part), [{ transform: from }, { transform: "none" }], { duration, delay, easing: "cubic-bezier(.2,.9,.3,1)" });
    slides(".bar", `translateX(${-width * 1.05 * u}px)`, 120);
    slides(".ticker", `translateY(${8 * u}px)`, 420);
    slides(".live", `translateX(${-30 * u}px)`, 350);
    slides(".reporter", `translateY(${height * 0.8 * u}px)`, 500, 520);
    move(find(".scene-board"), [{ transform: "scale(.2)", opacity: 0 }, { transform: "scale(1.08)", opacity: 1, offset: 0.7 }, { transform: "none", opacity: 1 }], { duration: 420, delay: 300 });
    move(find(".ticker > span"), still ? [{}, {}] : [{ transform: `translateX(${width * 0.5 * u}px)` }, { transform: `translateX(${-width * 0.75 * u}px)` }], { duration: 6000, easing: "linear" });
    // The reporter talks: small nods, as long as the news are new.
    const nods = [0, 3, 0, -3, 0, 3, 0, -3, 0, 3, 0, -3, 0].map((turn) => ({ transform: turn ? `rotate(${turn}deg) scaleY(.97)` : "none" }));
    move(find(".talks"), nods, { duration: 2100, delay: 1050 });
    return () => {
      const tapes = ["under", "over", ...(round > 2 ? ["round-him"] : [])];
      tapes.forEach((kind, index) => {
        const tape = find(`.${kind}`);
        const { turn } = tape.dataset;
        later(index * 260, () => sound("tape", 0.7));
        move(tape, [{ opacity: 1, transform: `translateX(${(index % 2 ? 1 : -1) * width * 1.5 * u}px) rotate(${turn}deg)` }, { opacity: 1, transform: `rotate(${turn}deg)` }], { duration: 420, delay: index * 260, easing: "cubic-bezier(.3,.8,.4,1)" });
      });
      move(find(".hides"), [{ opacity: 0 }, { opacity: 1 }], { duration: 60, delay: 300 });
      stage.querySelectorAll(".proof").forEach((one, index) => {
        later(900 + index * 180, () => sound("stamp", 0.6));
        move(one, [{ opacity: 0, transform: "scale(2.4)" }, { opacity: 1, transform: "none" }], { duration: 160, delay: 900 + index * 180 });
      });
      soon(620, () => (find(".head").innerHTML = end));
      later(1250, () => sound("crowd-laugh.mp3", 0.7));
    };
  },
};
