/*
 * The third weak visit in a row: somebody has to look after the dart. An ambulance comes with a blanket and a cocoa,
 * everybody looks worried, and then there is a diagnosis: it sulks. The second time the whole clinic drives up, for a
 * second opinion. The third time a helicopter brings what helps: a cup, for brave throwing.
 */

import { dies, Sheet } from "./noises.js";
import { at, BLUE, box, CHEERING, circle, CREAM, dart, GOLD, GREY, heart, INK, line, ORANGE, oval, pane, path, PLAIN, RED, SKY, swing, text, WHITE } from "./parts.js";
import { drawing, layer, laid } from "./scene-parts.js";

// When whoever comes has stopped, and when the cup lands, in milliseconds.
const STOPS = 950;
const CUP_LANDS = 2150;
const NURSE = path("M-15 3V-11Q0 -18 15 -11V3Z", WHITE, 'stroke-width="3"') + heart(0, -5, 6);
const SULKS = line("M-14 -33Q-26 -20 -8 -20L10 -25", INK, 4) + circle(11, -25, 4, CREAM, 'stroke-width="3"') + line("M14 -33Q26 -19 8 -17L-9 -21", INK, 4) + circle(-10, -21, 4, CREAM, 'stroke-width="3"');
const BANDAGE = path("M-10 -69H10L15 -57H-15Z", WHITE, 'stroke-width="3"') + line("M-12 -61L9 -66", GREY, 2) + path("M13 -63L27 -72L25 -59Z", WHITE, 'stroke-width="3"') + path("M13 -62L28 -56L19 -50Z", WHITE, 'stroke-width="3"');
const BLANKET =
  path("M-15 -33Q-36 -26 -39 3Q-20 9 0 5T39 3Q36 -26 15 -33Q0 -23 -15 -33Z", RED) +
  line("M-24 -26Q-30 -12 -27 5M-8 -28Q-12 -10 -10 5M8 -28Q12 -10 10 5M24 -26Q30 -12 27 5", CREAM, 2) + line("M-35 -15Q0 -6 35 -15M-38 -4Q0 5 38 -4", CREAM, 2);
const steam = (x, after) => swing(line(`M${x} -28q-5 -6 0 -12t0 -12`, WHITE, 3), { y: -5, o: 0.25, takes: 1.1, after });
const COCOA = steam(-7, 0) + steam(6, 0.4) + line("M15 -14H22Q28 -8 22 -1H14", INK, 9) + line("M15 -14H22Q28 -8 22 -1H14", CREAM, 3.5) + path("M-17 -20H17L14 10H-14Z", CREAM) + oval(0, -20, 17, 5, "#7a4526") + heart(0, -6, 7);
const DART_VIEW = [-46, -134, 92, 142];
const NURSE_VIEW = [-40, -108, 80, 114];

const side = (words, x, y, wide, color) => text(words, x, y, Math.min(23, (wide * 1.62) / words.length).toFixed(1), color, 'text-anchor="middle"');
const vanBody = (words) =>
  box(-14, -80, 38, 20, 7, BLUE) + box(-112, -62, 152, 102, 12, WHITE) + path("M40 -42H70Q82 -42 88 -28L104 2Q112 8 112 20V40H40Z", WHITE) + path("M50 -31H69Q76 -31 80 -22L91 1H50Z", SKY) +
  box(-110, 0, 220, 11, 0, RED, PLAIN) + line("M-110 0H107M-110 11H111", INK, 2.5) + oval(107, 23, 4, 7, GOLD) + line("M40 -40V38M52 18H62M-60 26H-12", INK, 3) + heart(-32, -41, 16) + line("M-32 -48V-34M-39 -41H-25", WHITE, 4.5) + side(words, -34, -8, 122, INK);
const vanWheel = circle(0, 0, 21, "#3b4354") + circle(0, 0, 11, GREY, 'stroke-width="3"') + line("M0 -10V10M-10 0H10", INK, 3);

// Somebody at each window, who comes up once the house stands.
const nurseAt = (x, y, look) => pane(x, y, 44, 34, `<g class="peeks">${at(x + 22, y + 59, dart(ORANGE, { hat: NURSE, eyes: "open", mouth: "oh", look }), 0, 0.78)}</g>`) + box(x, y, 44, 34, 3);
const clinicBody = (words) =>
  box(-66, -146, 32, 20, 7, BLUE) + box(34, -146, 32, 20, 7, BLUE) + box(-108, -116, 216, 152, 5, "#f3f6fc") + box(-118, -130, 236, 17, 5, RED) + box(-92, -106, 184, 27, 5, BLUE) + side(words, 0, -86, 176, WHITE) +
  [-92, 48].map((x) => [-70, -24].map((y) => box(x, y, 44, 34, 3, "#ffe79a")).join("")).join("") + [-92, 48].map((x) => [-70, -24].map((y) => nurseAt(x, y, [1, 0.6])).join("")).join("") +
  path("M-24 36V-26Q-24 -48 0 -48T24 -26V36Z", SKY) + line("M0 -48V36", INK, 3) + heart(0, -61, 9);

const heliBody =
  path("M-34 -12L-112 -20V-36H-100L-92 -26L-30 -30Z", WHITE) + line("M-20 40H42M-6 28V40M28 28V40", INK, 5) + line("M8 -34V-46", INK, 6) + path("M-44 0Q-44 -34 6 -34Q58 -34 62 4Q62 30 20 30H-14Q-44 30 -44 0Z", WHITE) + path("M18 -24Q48 -24 52 2H18Z", SKY) + heart(-14, -2, 17) + line("M-14 -9V5M-21 -2H-7", WHITE, 5);
const cupOf = (words) =>
  line("M-50 -66H-74Q-80 -22 -40 -14M50 -66H74Q80 -22 40 -14", INK, 15) + line("M-50 -66H-74Q-80 -22 -40 -14M50 -66H74Q80 -22 40 -14", GOLD, 7) +
  path("M-56 -88H56Q58 -4 16 14V40H-16V14Q-58 -4 -56 -88Z", GOLD) + path("M-44 -78H-32Q-32 -20 -16 -2Q-42 -14 -44 -78Z", WHITE, `${PLAIN} opacity=".6"`) + heart(6, -42, 20) +
  box(-86, 36, 172, 60, 7, "#6b4226") + box(-79, 43, 158, 46, 4, CREAM, 'stroke-width="3"') + words.map((line_, index) => side(line_, 0, 62 + index * 20, 140, INK)).join("");

const sheetOf = ([head, says]) =>
  box(-150, -66, 300, 140, 9, "#a9683c") + box(-138, -52, 276, 118, 3, WHITE) + box(-44, -80, 88, 26, 7, GREY) + circle(0, -73, 5, INK, PLAIN) +
  text(head, 0, -10, Math.min(30, 420 / head.length).toFixed(1), INK, 'text-anchor="middle"') + text(says, 0, 40, Math.min(42, 480 / says.length).toFixed(1), RED, 'text-anchor="middle"');

export const ambulance = {
  name: "ambulance",
  suits: () => true,
  words: {
    ambulance_van: ["DART RESCUE", "DART-RETTUNG", "SOS DARDOS", "SOS FLÉCHETTES", "DARTREDDING", "LOTKOWE SOS"],
    ambulance_house: ["DART CLINIC", "DART-KLINIK", "CLÍNICA DE DARDOS", "CLINIQUE À FLÉCHETTES", "DARTKLINIEK", "KLINIKA LOTEK"],
    ambulance_1: ["Diagnosis:|the dart is sulking.", "Diagnose:|Dart beleidigt.", "Diagnóstico:|dardo ofendido.", "Diagnostic\u00a0:|fléchette vexée.", "Diagnose:|pijl beledigd.", "Diagnoza|lotka ma focha."],
    ambulance_2: ["Second opinion:|still sulking.", "Zweite Meinung:|immer noch beleidigt.", "Segunda opinión:|sigue ofendido.", "Deuxième avis\u00a0:|toujours vexée.", "Second opinion:|nog steeds beledigd.", "Druga opinia|dalej ma focha."],
    ambulance_3: ["Final report:|cured!", "Abschlussbericht:|geheilt!", "Informe final:|¡curado!", "Bilan final\u00a0:|guérie\u00a0!", "Eindverslag:|genezen!", "Wynik leczenia|zdrowa!"],
    ambulance_cup: ["For very|brave throwing", "Für tapferes|Werfen", "Al dardo|más valiente", "Pour lancer|courageux", "Voor dapper|gooien", "Za wielką|odwagę w rzucie"],
  },
  ms: 6000,
  punch: 3250,
  noises: {
    siren: () => {
      const sheet = new Sheet(1.25, 5);
      const horn = (turn) => Math.sin(turn) + 0.45 * Math.sin(2 * turn) + 0.3 * Math.sin(3 * turn);
      [440, 587, 440].forEach((pitch, index) => sheet.tone(index * 0.3, 0.31, pitch, pitch, 0.25 + 0.15 * index, { fall: 0.15, shape: horn }));
      return sheet.tone(0.9, 0.34, 587, 210, 0.5, { fall: 0.8, shape: horn });
    },
    brakes: () => new Sheet(0.5, 9).hiss(0, 0.4, (gone) => 2500 - 700 * gone, (gone) => 0.8 * (1 - gone), 16).tone(0.36, 0.12, 120, 60, 0.9),
    hops: () => new Sheet(0.5, 13).tone(0, 0.07, 300, 520, 0.6).tone(0.15, 0.07, 330, 560, 0.5).tone(0.3, 0.07, 360, 600, 0.5),
    flop: () => new Sheet(0.3, 17).hiss(0, 0.2, () => 700, dies(1.2)).tone(0, 0.1, 160, 80, 0.7),
    clink: () => new Sheet(0.5, 21).tone(0, 0.4, 1870, 1860, 0.5, { fall: 5 }).tone(0, 0.3, 3120, 3110, 0.3, { fall: 6 }).tone(0, 0.05, 300, 180, 0.4),
    stamps: () => new Sheet(0.4, 25).tone(0, 0.16, 140, 60, 1).hiss(0, 0.07, () => 1400, dies(1.4)),
    humph: () => new Sheet(0.45, 27).tone(0, 0.3, 250, 150, 0.6, { fall: 0.9, shape: (turn) => Math.sin(turn) + 0.6 * Math.sin(2 * turn) + 0.3 * Math.sin(4 * turn) }).hiss(0.1, 0.3, () => 1100, dies(0.35)),
    slurp: () => new Sheet(0.7, 33).hiss(0, 0.6, (gone) => 900 + 1500 * gone + 500 * Math.sin(gone * 60), (gone) => 0.7 * gone ** 0.5, 5).tone(0.6, 0.07, 500, 900, 0.3),
    rotor: () => {
      const sheet = new Sheet(3.4, 35);
      for (let beat = 0; beat < 3.2; beat += 0.092) sheet.hiss(beat, 0.075, () => 190, dies(1.1 * Math.min(1, beat + 0.3) * Math.min(1, 3.3 - beat)), 2);
      return sheet;
    },
    bong: () => new Sheet(1.1, 39).tone(0, 1, 262, 260, 0.7).tone(0, 0.8, 655, 650, 0.35, { fall: 4 }).tone(0, 0.5, 1130, 1120, 0.2, { fall: 5 }).tone(0, 0.2, 90, 50, 0.9),
    fanfare: () => {
      const sheet = new Sheet(0.95, 45);
      const brass = (turn) => Math.sin(turn) + 0.5 * Math.sin(2 * turn) + 0.35 * Math.sin(3 * turn) + 0.2 * Math.sin(5 * turn);
      [[0, 392, 0.11], [0.12, 392, 0.11], [0.24, 523, 0.65]].forEach(([start, pitch, long]) => sheet.tone(start, long, pitch, pitch, 0.6, { fall: 0.8, shape: brass }));
      return sheet;
    },
  },
  css: `
    .ambulance .street { background: linear-gradient(#0a1330 0%, #14245a 58%, #26366e 100%); }
    .ambulance .road { background: #2b3350; border-top: calc(var(--u) * .7) solid #55618c; top: auto; }
    .ambulance .blue { opacity: 0; animation: blue 1s linear infinite; }
    .ambulance .blue.left { background: radial-gradient(circle at 12% 40%, rgba(58, 134, 255, .85), rgba(58, 134, 255, 0) 60%); }
    .ambulance .blue.right { background: radial-gradient(circle at 88% 40%, rgba(58, 134, 255, .85), rgba(58, 134, 255, 0) 60%); animation-delay: .5s; }
    @keyframes blue { 0%, 60%, 100% { opacity: 0; } 25% { opacity: 1; } }
    .ambulance .comes, .ambulance .sits { transform-origin: 80% 95%; }
    .ambulance .me, .ambulance .cured, .ambulance .nurse, .ambulance .cup { transform-origin: 50% 96%; }
    .ambulance .blades { transform-origin: 50% 50%; animation: blades .16s linear infinite; }
    @keyframes blades { 50% { transform: scaleX(.12); } }
    .ambulance .rope { background: ${GREY}; }
    .ambulance .cured { transform: translateY(100%); }
  `,
  play(place, fact, { t, round }) {
    const { width, height, upright, u, still, hero, find, later, move, sound } = place;
    // Whoever comes stops on the street behind, and the dart sulks in front of it.
    const [behind, front] = upright ? [height * 0.62, height * 0.9] : [height * 0.82, height * 0.95];
    const tall = upright ? Math.min(66, height * 0.36) : 47;
    const [middle, broad] = [upright ? 50 : width - 41, (tall * DART_VIEW[2]) / DART_VIEW[3]];
    const mine = { width: broad, height: tall, more: laid(middle - broad / 2, front - tall * 0.95) };
    const me = `<div class="part me" style="width:calc(var(--u) * ${broad});height:calc(var(--u) * ${tall});${mine.more}">` +
      layer(drawing(hero(RED, { eyes: "shut", mouth: "wave", arms: SULKS }) + BANDAGE, DART_VIEW), { width: broad, height: tall, name: "fades" }) +
      layer(drawing(BLANKET, DART_VIEW), { width: broad, height: tall, name: "blanket" }) + "</div>";
    const [mug, mugAt] = [tall * 0.32, middle + tall * 0.2];
    const cocoa = layer(drawing(COCOA, [-30, -56, 60, 70]), { width: mug, height: (mug * 7) / 6, name: "cocoa", more: laid(mugAt, front - mug * 1.1) });
    const says = t(`scene_ambulance_${round}`).split("|");
    const paper = upright ? Math.min(92, height * 0.56) : Math.min(76, width - 58);
    const sheet = layer(drawing(sheetOf(says), [-154, -84, 308, 164]), { width: paper, height: paper * 0.54, name: "sheet", more: `${laid(upright ? 50 - paper / 2 : 4, upright ? height * 0.14 - 14 : height * 0.1)}opacity:0;` });
    const ground = `<div class="full street fades"></div><div class="full road fades" style="height:calc(var(--u) * ${(height - behind + 4).toFixed(2)})"></div><div class="full lights"><div class="full blue left"></div><div class="full blue right"></div></div>`;
    const comes = round > 2 ? this.flies : this.drives;
    const punch = comes(place, { ground, me, mine, cocoa, sheet, middle, front, behind, tall, round, t });
    return () => {
      sound("stamps", 1.1);
      move(find(".sheet"), [{ opacity: 0, transform: `translateY(${-8 * u}px) scale(2.2) rotate(9deg)` }, { opacity: 1, transform: "scale(.96) rotate(-3deg)", offset: 0.6 }, { opacity: 1, transform: "rotate(-2.5deg)" }], { duration: 230, easing: "ease-in" });
      punch();
      if (still) return;
      if (round > 2) return;
      // It turns away, and has a sip all the same.
      later(1000, () => sound("humph", 0.8));
      move(find(".me"), [{ transform: "none" }, { transform: `translateX(${2 * u}px) rotate(13deg)`, offset: 0.2 }, { transform: `translateX(${2 * u}px) rotate(11deg)`, offset: 0.72 }, { transform: `translateX(${u}px) rotate(5deg)` }], { duration: 1500, delay: 1000, easing: "ease-out" });
      later(1950, () => sound("slurp", 0.6));
      move(find(".cocoa"), [{ transform: "none" }, { transform: `translate(${-7 * u}px, ${-tall * 0.2 * u}px) rotate(-24deg)`, offset: 0.35 }, { transform: `translate(${-7 * u}px, ${-tall * 0.2 * u}px) rotate(-34deg)`, offset: 0.8 }, { transform: "none" }], { duration: 1000, delay: 1700, easing: "ease-in-out" });
    };
  },

  // An ambulance with two nurses, or the whole clinic with one at each window.
  drives({ stage, u, upright, still, find, later, move, sound }, { ground, me, cocoa, sheet, middle, front, behind, tall, round, t }) {
    const house = round > 1;
    const [view, body, wheels, wide] = house
      ? [[-122, -150, 244, 210], clinicBody(t("scene_ambulance_house")), [-74, 74], upright ? 96 : 84]
      : [[-118, -84, 234, 146], vanBody(t("scene_ambulance_van")), [-70, 66], upright ? 88 : 74];
    const size = wide / view[2];
    const [left, top] = [upright ? 50 - wide / 2 : 1, behind + 3 - (view[3] + view[1]) * size + view[1] * size];
    const wheel = (x, index) => layer(drawing(vanWheel, [-24, -24, 48, 48]), { width: 48 * size, name: `turns w${index}`, more: laid((x - 24 - view[0]) * size, (38 - 24 - view[1]) * size) });
    const nurses = [-1, 1].map((beside) => {
      const tallOne = tall * 0.7;
      const look = [-beside, 0.4];
      const hands = beside < 0 ? [[-24, -46], [26, -40]] : [[-26, -40], [24, -46]];
      const drawn = dart(ORANGE, { hat: NURSE, eyes: "open", mouth: "flat", look, arms: hands.map(([x, y], index) => line(`M${index ? 13 : -13} -36Q${x} -38 ${x} ${y}`, INK, 4) + circle(x, y, 4.5, CREAM, 'stroke-width="3"')).join("") });
      const across = (tallOne * NURSE_VIEW[2]) / NURSE_VIEW[3];
      return layer(drawing(drawn, NURSE_VIEW), { width: across, height: tallOne, name: `nurse ${beside < 0 ? "one" : "two"}`, more: laid(middle + (beside < 0 ? -0.49 : 0.6) * tall - across / 2, front - tallOne * 0.94 - (beside < 0 ? 1 : 5)) });
    });
    stage.innerHTML =
      `${ground}<div class="part comes" style="width:calc(var(--u) * ${wide});height:calc(var(--u) * ${view[3] * size});${laid(left, top)}">${layer(drawing(body, view), { width: wide, height: view[3] * size, name: "sits" })}${wheels.map(wheel).join("")}</div>` +
      `${house ? "" : nurses.join("")}${me}${cocoa}${sheet}`;
    sound("siren", 0.45);
    later(STOPS - 330, () => sound("brakes", 0.5));
    // It comes from the left, brakes hard, and dips its nose.
    const far = (left + wide + 12) * u;
    move(find(".comes"), [{ transform: `translateX(${-far}px)`, easing: "cubic-bezier(.3,.3,.6,1)" }, { transform: "none" }], { duration: STOPS - 100, delay: 100 });
    const lean = house ? 1.4 : 1;
    move(find(".sits"), [{ transform: "rotate(-1deg)" }, { transform: "rotate(-1deg)", offset: 0.45 }, { transform: `rotate(${5 * lean}deg)`, offset: 0.68 }, { transform: `rotate(${-3 * lean}deg)`, offset: 0.82 }, { transform: `rotate(${lean}deg)`, offset: 0.92 }, { transform: "none" }], { duration: 1500, delay: 0 });
    wheels.forEach((_, index) => move(find(`.w${index}`), [{ transform: "rotate(-1400deg)", easing: "cubic-bezier(.3,.3,.6,1)" }, { transform: "none" }], { duration: STOPS - 100, delay: 100 }));
    move(find(".lights"), [{ opacity: 1 }, { opacity: 0 }], { duration: 250, delay: STOPS + 250 });
    // The wind of it makes the dart stagger; it sulks on.
    move(find(".me"), [{ transform: "none" }, { transform: "rotate(9deg)", offset: 0.35 }, { transform: "rotate(-3deg)", offset: 0.7 }, { transform: "none" }], { duration: 700, delay: STOPS - 350, easing: "ease-out" });
    if (house) {
      stage.querySelectorAll(".peeks").forEach((nurse, index) => move(nurse, [{ transform: "translateY(64px)" }, { transform: "translateY(-5px)", offset: 0.7 }, { transform: "none" }], { duration: 260, delay: STOPS + 550 + index * 170 }));
      for (const index of [0, 1, 2, 3]) later(STOPS + 580 + index * 170, () => sound("clink", 0.25));
    } else {
      later(STOPS + 260, () => sound("hops", 0.5));
      [".one", ".two"].forEach((nurse, index) => {
        const from = (upright ? [18, 62] : [40, 70])[index] * u;
        const hop = (share, offset) => ({ transform: `translate(${-from * (1 - share)}px, ${-7 * u}px)`, offset });
        const lands = (share, offset) => ({ transform: `translate(${-from * (1 - share)}px, 0)`, offset });
        move(find(nurse), [{ opacity: 0, ...lands(0, 0) }, { opacity: 1, ...lands(0, 0.01) }, { opacity: 1, ...hop(0.17, 0.17) }, { opacity: 1, ...lands(0.33, 0.33) }, { opacity: 1, ...hop(0.5, 0.5) }, { opacity: 1, ...lands(0.67, 0.67) }, { opacity: 1, ...hop(0.83, 0.83) }, { opacity: 1, ...lands(1, 1) }], { duration: 520, delay: STOPS + 230 + index * 60, easing: "linear" });
      });
    }
    // The blanket and the cocoa; then nobody says a word.
    const cared = STOPS + (house ? 400 : 850);
    later(cared + 130, () => sound("flop", 0.8));
    move(find(".blanket"), [{ opacity: 0, transform: `translateY(${-tall * u}px) rotate(-20deg)` }, { opacity: 1, transform: `translateY(${-tall * 0.4 * u}px) rotate(10deg)`, offset: 0.4 }, { opacity: 1, transform: "translateY(3%) scaleY(.92)", offset: 0.8 }, { opacity: 1, transform: "none" }], { duration: 300, delay: cared, easing: "ease-in" });
    later(cared + 400, () => sound("clink", 0.6));
    move(find(".cocoa"), [{ opacity: 0, transform: `translate(${10 * u}px, ${-18 * u}px)` }, { opacity: 1, transform: `translateY(${u * 0.6}px)`, offset: 0.8 }, { opacity: 1, transform: "none" }], { duration: 230, delay: cared + 270, easing: "ease-in" });
    // They lean in, to hear better.
    if (!house && !still) later(2450, () => [".one", ".two"].forEach((nurse, index) => move(find(nurse), [{ transform: "none" }, { transform: `rotate(${index ? -9 : 9}deg)` }], { duration: 350, easing: "ease-out" })));
    return () => {};
  },

  // From above, with a cup: it lands on the dart, which is quiet for a moment, and then looks out of it.
  flies({ stage, height, u, upright, still, hero, find, later, move, sound }, { ground, me, mine, sheet, middle, front, tall, t }) {
    const [flier, cup] = [upright ? 78 : 58, upright ? Math.min(64, height * 0.35) : 45];
    const [cupHigh, sky] = [(cup * 200) / 180, upright ? height * 0.2 : 1];
    const cupTop = front - cupHigh + 2;
    const rope = cupTop - sky - flier * 0.42;
    // It comes up from the inside of the cup, whose rim hides the rest of it.
    const rim = cupTop + (cup * 30) / 180;
    const cured = `<div class="part inside" style="overflow:hidden;width:calc(var(--u) * ${mine.width});height:calc(var(--u) * ${rim});${laid(middle - mine.width / 2, 0)}">${layer(drawing(hero(RED, { arms: CHEERING }), DART_VIEW), { width: mine.width, height: mine.height, name: "cured", more: laid(0, rim - tall * 0.8 - cup * 0.1) })}</div>`;
    stage.innerHTML =
      `${ground}${me}<div class="part heli" style="${laid(middle - flier / 2, sky)}">` +
      layer(drawing(heliBody, [-116, -52, 182, 100]), { width: flier, height: (flier * 100) / 182, name: "body" }) +
      `<div class="part blades" style="left:calc(var(--u) * ${(flier * 0.13).toFixed(2)});top:calc(var(--u) * ${(flier * 0.005).toFixed(2)});width:calc(var(--u) * ${flier * 1.1});height:calc(var(--u) * 1.6);border-radius:9em;background:#dfe7f5"></div></div>` +
      `<div class="part hangs" style="${laid(middle - cup / 2, cupTop)}"><div class="part rope" style="left:calc(var(--u) * ${cup / 2 - 0.4});top:calc(var(--u) * ${-rope});width:calc(var(--u) * .8);height:calc(var(--u) * ${rope + 3})"></div></div>${cured}` +
      `${layer(drawing(cupOf(t("scene_ambulance_cup").split("|")), [-90, -98, 180, 200]), { width: cup, height: cupHigh, name: "cup", more: laid(middle - cup / 2, cupTop) })}${sheet}`;
    sound("rotor", 0.8);
    // It comes down with the cup below it, and the wind of the blades bends the dart.
    const away = -(cupTop + cupHigh + 6) * u;
    const down = { duration: CUP_LANDS - 250, delay: 250, easing: "cubic-bezier(.3,.1,.5,1)" };
    const sways = [{ transform: `translate(${-12 * u}px, ${away}px) rotate(5deg)` }, { transform: `translate(${4 * u}px, ${away * 0.45}px) rotate(-4deg)`, offset: 0.5 }, { transform: `translate(${-u}px, ${away * 0.3}px) rotate(1deg)`, offset: 0.78 }, { transform: "none" }];
    for (const part of [".heli", ".hangs"]) move(find(part), sways, down);
    move(find(".cup"), sways, down);
    move(find(".me"), [{ transform: "none", opacity: 1 }, { transform: "rotate(-6deg)", offset: 0.4, opacity: 1 }, { transform: "rotate(7deg)", offset: 0.6, opacity: 1 }, { transform: "scaleY(.9)", offset: 0.8, opacity: 1 }, { transform: "scaleY(.9)", opacity: 0 }], { duration: CUP_LANDS - 300, delay: 300 });
    later(CUP_LANDS, () => sound("bong", 1));
    return () => {
      sound("fanfare", 0.7);
      move(find(".cured"), [{ transform: `translateY(${tall * 0.9 * u}px)` }, { transform: `translateY(${-tall * 0.08 * u}px)`, offset: 0.55 }, { transform: "none" }], { duration: 420, delay: 120, easing: "ease-out" });
      move(find(".cup"), [{ transform: "none" }, { transform: "scale(1.06, .92)", offset: 0.4 }, { transform: "scale(.98, 1.03)", offset: 0.7 }, { transform: "none" }], { duration: 380, delay: 60 });
      for (const part of [".heli", ".hangs"]) move(find(part), [{ transform: "none" }, { transform: `translate(${8 * u}px, ${-(height * 0.8) * u}px) rotate(-5deg)` }], { duration: 1100, delay: 200, easing: "ease-in" });
      if (!still) later(700, () => move(find(".cured"), [0, 1, 2, 3, 4].map((step) => ({ transform: `rotate(${[0, -7, 7, -5, 0][step]}deg)` })), { duration: 1300 }));
    };
  },
};
