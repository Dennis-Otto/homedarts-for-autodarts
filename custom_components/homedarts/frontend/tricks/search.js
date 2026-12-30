/*
 * All three darts missed, so they are missing: at night, a search party goes over the dark scoreboard with a torch,
 * finds a poster of them, and at last a hole in the wall, where they are playing cards. The second time a helicopter
 * comes along, and they have moved in there. The third time everybody helps, the three missing ones as well.
 */

import { HERO_HATS } from "./hero.js";
import { dies, Sheet } from "./noises.js";
import { arms, at, box, BROWN, circle, GOLD, GREEN, GREY, INK, line, oval, path, PLAIN, RED, star, swing, text, times, WHITE } from "./parts.js";
import { drawing, layer, laid, safe } from "./scene-parts.js";
import { hops, journey } from "./scene-ways.js";
import { says } from "./scene-words.js";

// How far the light reaches, in units. The night around it is drawn small and shown four times as large.
const LIGHT = 29;
const NIGHT = 4;
// How long it takes to get dark, until everybody is there, and to read the poster, in milliseconds.
const DARK = 300;
const WALKS = 600;
const READS = 1500;
const TEAM = ["#e5383b", "#ffc21a", "#3a86ff"];
const SHADE = "#202d4f";
const EDGE = "#6176ab";

// Somebody in the dark: an outline with eyes, a cap and a torch.
const TORCH = at(25, -44, box(-15, -5, 20, 10, 3, "#5d6b85", `stroke="${EDGE}" stroke-width="3"`) + path("M4 -6L15 -10V10L4 6Z", "#8d9bb5", `stroke="${EDGE}" stroke-width="3"`) + oval(15, 0, 3.5, 9, "#fff6c9", PLAIN), -38);
const shade = () =>
  `<g stroke="${EDGE}" stroke-width="3.5">${path("M0 -68C-32 -76 -28 -104 -20 -108Q-8 -104 0 -92Q8 -104 20 -108C28 -104 32 -76 0 -68Z", SHADE)}${line("M0 0V-22M0 -66V-98", EDGE, 4)}${line("M12 -38L22 -44", EDGE, 5)}${path("M-7 -18Q-15 -26 -15 -42T-7 -66H7Q15 -54 15 -42T7 -18Z", SHADE)}${path("M-14 -62Q-15 -79 0 -79T14 -62ZM8 -62Q26 -65 29 -59Q18 -56 6 -59Z", "#2f416f")}</g>` +
  at(2, -48, `<g class="blinks">${circle(-6, 0, 5.5, WHITE, PLAIN)}${circle(6, 0, 5.5, WHITE, PLAIN)}${circle(-4.4, -1, 2.6, INK, PLAIN)}${circle(7.6, -1, 2.6, INK, PLAIN)}</g>`);

// The dog, its nose on the ground.
const FUR = "#a9764a";
const dog = () =>
  at(-52, 24, swing(path("M4 0Q-26 -8 -22 -36Q-8 -30 8 -10Z", FUR), { r: 34, takes: 0.22 })) + path("M-54 80V30Q-56 6 -28 6H16Q34 10 32 34V80H16V52H-34V80Z", FUR) + at(8, 22, box(-5, -18, 11, 38, 5, RED), 24) +
  at(20, 26, path("M-20 -28Q8 -46 36 -26Q44 -4 62 6Q60 28 30 28Q-6 32 -16 6Z", "#c08c5b") + path("M-18 -28C-38 -26 -40 10 -28 14C-14 12 -8 -6 -6 -22Z", "#6b4527") + oval(60, 4, 8, 6.5, INK) + circle(12, -12, 8, WHITE, 'stroke-width="3"') + circle(16, -10, 4, INK, PLAIN) + line("M36 24Q50 26 57 18", INK, 3), 16);
const SAUSAGES = [[0, 0, 24], [31, 11, 30], [64, 20, 8]].map(([x, y, turned]) => at(x, y, box(0, -8, 32, 16, 8, "#c8553d", 'stroke-width="3.5"') + line("M8 -3H20", "#f0a08c", 3), turned)).join("");

const copter = () =>
  line("M-44 4H-112M-112 -16V14", "#7488b3", 9) + swing(line("M-124 -4L-100 -10", GREY, 5), { r: 50, takes: 0.12 }) + line("M-34 36L-38 50M22 36L26 50M-58 50H46", "#7488b3", 5) +
  path("M-50 0Q-50 -36 0 -36Q54 -36 58 6Q58 36 6 36Q-50 36 -50 0Z", "#33508c", `stroke="${EDGE}" stroke-width="5"`) + path("M12 -28Q46 -26 50 6H12Z", "#bfe3ff", `stroke="${EDGE}" stroke-width="4"`) +
  circle(24, -10, 5.5, WHITE, 'stroke-width="2.5"') + circle(38, -10, 5.5, WHITE, 'stroke-width="2.5"') + circle(23, -7, 2.6, INK, PLAIN) + circle(37, -7, 2.6, INK, PLAIN) + star(-22, 0, 14) + line("M4 -36V-50", "#7488b3", 6) + swing(line("M-86 -52H94", "#c6d2ea", 6), { r: 3, takes: 0.1 }) + circle(4, 38, 6, "#fff6c9", PLAIN);

// The poster with the three of them on it.
const poster = (words, note, trio) => {
  const large = Math.min(41, 300 / words.length);
  return layer(
    drawing(
      `<g transform="rotate(-2.5)">${box(-113, -132, 226, 264, 4, "#fdf3d7", 'stroke-width="5"')}${text(words, 0, -92, large.toFixed(1), RED, 'text-anchor="middle"')}${box(-96, -80, 192, 128, 3, "#cfe3ef", 'stroke-width="4"')}${[-60, 0, 60].map((x, index) => at(x, 42, trio[index], [-6, 0, 7][index], 0.98)).join("")}${note.map((one, index) => text(one, 0, 84 + index * 33, Math.min(31, 372 / one.length).toFixed(1), INK, 'text-anchor="middle"')).join("")}</g>` +
        circle(-100, -124, 7, RED, 'stroke-width="3"') + circle(98, -132, 7, RED, 'stroke-width="3"'),
      [-120, -140, 240, 280]
    ),
    { width: 46, height: 53.7 }
  );
};

// The hole in the wall, with a lamp, and what stands in it.
const HOLE = "M-122 90L-132 40L-118 22L-134 -22L-112 -44L-116 -78L-78 -84L-58 -102L-12 -94L22 -106L52 -90L96 -96L106 -58L130 -40L118 0L134 34L120 62L126 92Z";
const cave = (inside) =>
  path(HOLE, "#e9dcc6", 'stroke-width="16" stroke="#d8c7aa"') + path(HOLE, "#4a2f25", 'stroke-width="5"') +
  line(times(5, (row) => `M${-104 + (row % 2) * 8} ${-62 + row * 34}H${104 - (row % 2) * 6}${times(4, (index) => `M${-78 + index * 48 + (row % 2) * 24} ${-62 + row * 34}v34`)}`), "#6d4637", 4) +
  path("M-26 -66L-96 92H96L26 -66Z", "#ffdf8a44", PLAIN) + line("M0 -98V-84", INK, 4) + path("M-24 -64Q-20 -86 0 -86T24 -64Z", GREEN) + circle(0, -62, 7, "#fff3b0", 'stroke-width="3"') + inside + path("M-124 92L-60 84L10 90L70 83L128 94L118 104H-114Z", "#d8c7aa", 'stroke-width="4"');
const card = (x, y, turned, color) => at(x, y, box(-9, -14, 18, 26, 3, WHITE, 'stroke-width="3"') + path("M0 -7L5 -1L0 5L-5 -1Z", color, PLAIN), turned);
const hand = (x, y) => card(x - 7, y, -20, INK) + card(x + 6, y, 16, RED);
const TABLE = box(-36, 46, 72, 42, 3, BROWN) + line("M-36 60H36M-36 74H36", "#6b4126", 3) + card(-12, 42, 80, RED) + card(10, 40, 100, INK);
const CHAIR = path("M-32 88V40Q-34 12 0 12T32 40V88Z", "#8e3b5e") + box(-42, 50, 16, 40, 7, "#a94a72") + box(26, 50, 16, 40, 7, "#a94a72");
const HOME =
  at(-52, -34, box(-22, -18, 44, 36, 2, GOLD) + box(-16, -12, 32, 24, 1, "#dff1fb", 'stroke-width="3"') + circle(0, 0, 9, INK, PLAIN) + circle(0, 0, 5.5, "none", `stroke="${GOLD}" stroke-width="2"`) + circle(0, 0, 2, RED, PLAIN)) + path("M-104 -74Q-84 -20 -108 34L-126 26L-120 -60ZM104 -74Q84 -20 108 34L126 30L118 -56Z", "#d6455d") +
  at(56, -36, box(-20, -14, 40, 28, 3, INK) + box(-15, -9, 30, 18, 2, "#8fd3ff", PLAIN) + line("M-8 -14L-14 -26M4 -14L12 -28", INK, 3));
const PAN = line("M24 -40H44", INK, 5) + oval(56, -40, 14, 5, "#3a4152") + oval(56, -46, 8, 4, WHITE, 'stroke-width="2.5"') + circle(57, -47, 2.6, GOLD, PLAIN);
const CAN = at(38, -40, box(-10, -8, 20, 18, 3, "#4f9be8") + line("M10 0L22 -10", "#4f9be8", 5) + line("M23 -8l3 7M27 -9l4 6", "#9bdcff", 3));
const NEWS = at(0, -24, path("M-26 -14L0 -8L26 -14V12L0 18L-26 12Z", WHITE) + line("M0 -8V18M-20 -6L-6 -3M-20 2L-6 5M20 -6L6 -3M20 2L6 5", INK, 2.5));
const FLOWER = path("M-10 0L-7 16H7L10 0Z", "#d9773f") + line("M0 0V-20", GREEN, 4) + times(5, (index) => circle(Math.sin(index * 1.257) * 7, -24 - Math.cos(index * 1.257) * 7, 5, "#ff8fc0", 'stroke-width="2"')) + circle(0, -24, 4, GOLD, 'stroke-width="2"');

// Where everything is. On a phone the poster hangs above the hole, else beside it.
function groundsOf({ width, height, upright }, round) {
  const ground = height - 3;
  if (round > 2) return { ground, hole: upright ? [width - 30, height * 0.6] : [width - 22, 55], paper: upright ? [27, height * 0.1] : [45, 11], k: 0.16, team: [12, 26, 40], sniffs: upright ? 60 : 67 };
  return { ground, hole: upright ? [width - 33, height * 0.62] : [width - 30, 50], paper: upright ? [27, height * 0.1] : [32, 11], k: 0.2, team: [13], sniffs: 42 };
}

// The light goes from one place to another, and whoever holds it may move as well.
const glides = (from, to, count = 9) =>
  Array.from({ length: count }, (_, index) => {
    const gone = (index + 1) / count;
    const part = gone * gone * (3 - 2 * gone);
    const between = (one, other) => one + (other - one) * part;
    return { ...to, x: between(from.x, to.x), y: between(from.y, to.y), wide: between(from.wide, to.wide), by: [between(from.by[0], to.by[0]), between(from.by[1], to.by[1])] };
  });
// The night with the hole in it, the ray to it, and whoever holds the light: each its own way through the same places.
const NIGHTS = {
  ".night": ({ x, y, wide, dark = 1 }) => ({ x, y, wide: NIGHT * wide, high: NIGHT * wide, clear: dark }),
  ".ray": ({ x, y, wide, on = 1, by: [left, top] }) => ({ x: left, y: top, r: (Math.atan2(y - top, x - left) * 180) / Math.PI, wide: Math.hypot(x - left, y - top) / 100, high: wide, clear: on }),
  ".copter": ({ by: [x, y] }) => ({ x, y }),
};

export const search = {
  name: "search",
  // As its neighbor crack: not for a visit that somebody let pass.
  suits: (fact, { beds }) => beds?.length === 3,
  words: {
    search_missing: ["MISSING", "VERMISST", "SE BUSCAN", "DISPARUES", "VERMIST", "ZAGINIĘCIE"],
    search_poster_1: ["Last seen:|nowhere near.", "Zuletzt gesehen:|daneben.", "Última pista:|fuera.", "Dernière trace :|à côté.", "Laatst gezien:|ernaast.", "Ostatnio|daleko stąd."],
    search_poster_2: ["Still missing.|Reward: 1 cookie", "Immer noch weg.|Finderlohn: Keks", "Aún sin rastro.|Premio: galleta.", "Toujours rien.|Prime : biscuit.", "Nog steeds weg.|Beloning: koekje", "Dalej brak.|Nagroda 1 ciastko"],
    search_poster_3: ["The big search.|Everybody helps.", "Große Suche.|Alle helfen mit.", "Gran búsqueda.|Ayudan todos.", "Grande battue.|Tous ensemble.", "Grote zoekactie.|Iedereen helpt.", "Wielkie szukanie.|Każdy pomaga."],
    search_1: ["Go fish!", "Mau-Mau!", "¡Última carta!", "Bataille !", "Laatste kaart!", "Na ryby!"],
    search_2: ["We live|here now.", "Wir wohnen|jetzt hier.", "Ahora vivimos|aquí.", "On habite ici,|maintenant.", "Wij wonen|nu hier.", "Teraz tu|mieszkamy."],
    search_3: ["Who are we|looking for?", "Wen suchen wir|eigentlich?", "¿Y a quién|buscamos?", "Au fait,|on cherche qui ?", "Wie zoeken we|eigenlijk?", "Kogo my|szukamy?"],
  },
  ms: 6900,
  punch: 4450,
  noises: {
    owl: () => new Sheet(1.2, 151).tone(0, 0.22, 390, 350, 0.5, { fall: 0.4 }).tone(0.36, 0.6, 400, 340, 0.6, { fall: 0.6 }),
    clicks: () => new Sheet(0.12, 157).cracks(0, 0.01, 4, 1).cracks(0.06, 0.01, 3, 0.6),
    sniffs: () => {
      const sheet = new Sheet(1, 163);
      for (const start of [0, 0.13, 0.26, 0.55, 0.68, 0.81]) sheet.hiss(start, 0.09, (gone) => 1300 + 1500 * gone, (gone) => Math.sin(Math.PI * gone), 2);
      return sheet;
    },
    chops: () => {
      const sheet = new Sheet(4, 167);
      for (let start = 0; start < 3.8; start += 0.085) sheet.hiss(start, 0.07, () => 260, dies(Math.min(1, start + 0.2)), 1).tone(start, 0.05, 95, 70, 0.3 * Math.min(1, start + 0.2));
      return sheet;
    },
    // Cards that fly up, and the bubble that opens.
    caught: () => new Sheet(0.5, 173).tone(0, 0.16, 300, 940, 0.7).cracks(0.05, 0.3, 14, 0.5),
    bubble: () => new Sheet(0.2, 179).tone(0, 0.09, 380, 900, 0.8),
    tiptoe: () => new Sheet(0.1, 181).tone(0, 0.06, 190, 120, 0.7),
  },
  css: `
    .search .night { left: calc(var(--u) * -60); top: calc(var(--u) * -60); will-change: transform; background: radial-gradient(circle closest-side, rgba(255,238,170,.16) 6%, rgba(255,238,170,.08) 10.6%, rgba(5,8,22,.95) 12.8%); }
    .search .ray { left: 0; top: calc(var(--u) * ${-LIGHT}); transform-origin: 0 50%; opacity: 0; background: linear-gradient(90deg, rgba(255,240,170,.7), rgba(255,240,170,0)); clip-path: polygon(0 48%, 100% 4%, 100% 96%, 0 52%); }
    .search .wall, .search .says, .search .real, .search .finds { opacity: 0; }
    .search .says { transform-origin: 40% 100%; }
  `,
  play(place, _fact, { t, round }) {
    const { stage, width, upright, u, still, hero, find, later, move, sound } = place;
    const { ground, hole, paper, team, sniffs, k } = groundsOf(place, round);
    const [flies, all] = [round > 1, round > 2];
    const lost = (index, looks) => hero(TEAM[index], looks);
    const trio = [0, 1, 2].map((index) => lost(index, { mouth: ["smile", "grin", "flat"][index] }));
    const words = (key) => t(`scene_search_${key}`).split("|").map(safe);
    // What stands in the hole, by its place there: the hole is drawn 280 wide and 220 high.
    const inside = (what, [x, y, wide, high], name = "") => layer(drawing(what, [0, 0, wide, high].map((one, index) => [x, y, 0, 0][index] + one)), { width: wide * k, height: high * k, name, more: laid(x * k, y * k) });
    const mate = (index, x, what) => inside(at(x, 86, what), [x - 60, -44, 140, 136], "mate");
    const mates = [
      () =>
        mate(1, 0, lost(1, { mouth: "grin", arms: arms([-24, -52], [24, -52]) }) + hand(-26, -62)) + inside(TABLE, [-40, 20, 80, 70]) +
        mate(0, -84, lost(0, { mouth: "flat", look: [1, 0], arms: arms([-22, -22], [28, -44]) }) + hand(28, -54)) + mate(2, 82, lost(2, { mouth: "smile", look: [-1, 0], arms: arms([-28, -44], [22, -22]) }) + hand(-28, -54)),
      () =>
        inside(CHAIR, [-46, 8, 92, 84]) + mate(1, 0, lost(1, { mouth: "smile", arms: arms([-24, -40], [24, -40]) }) + NEWS) + mate(0, -84, lost(0, { mouth: "grin", arms: arms([-22, -22], [24, -40]), hat: HERO_HATS.chef }) + PAN) +
        mate(2, 66, lost(2, { mouth: "smile", look: [1, 1], arms: arms([-22, -22], [28, -40]) }) + CAN) + inside(at(112, 68, FLOWER), [96, 32, 32, 54]),
      () => inside(TABLE, [-40, 20, 80, 70]),
    ][round - 1]();
    const tall = 0.27;
    const stands = (index, name, what) => layer(drawing(what, [-46, -112, 92, 116]), { width: 92 * tall, height: 116 * tall, name: `${name} ${name}${index}`, more: laid(-46 * tall, -112 * tall) });
    const crew = team.map((_, index) => `<div class="part c${index}">${all ? stands(index, "real", lost(index, { hat: HERO_HATS.cap, mouth: "oh", arms: arms([-22, -22], [22, -44]) })) : ""}${stands(index, "shade", shade())}${stands(index, "torch", TORCH)}</div>`).join("");
    const lines = words(round);
    const wide = upright ? 56 : 50;
    const said = all ? [wide / 2 + 2, ground - 34] : [hole[0] + (upright ? -4 : 1), hole[1] - 24];
    stage.innerHTML =
      `<div class="part wall"><div class="part" style="${laid(...paper)}">${poster(words("missing")[0], words(`poster_${round}`), trio)}</div>` +
      `<div class="part" style="${laid(...hole)}">${inside(cave(round === 2 ? HOME : ""), [-140, -110, 280, 220])}${mates}</div></div>` +
      `${layer("", { width: 120, name: "night" })}${layer("", { width: 100, height: LIGHT * 2, name: "ray" })}` +
      (flies ? `<div class="part copter">${layer(drawing(copter(), [-130, -60, 230, 116]), { width: 39, height: 19.7, more: laid(-22, -16.5) })}</div>` : "") +
      `<div class="part dog">${layer(drawing(dog(), [-84, -20, 180, 104]), { width: 32, height: 18.5, more: laid(-15, -17.8) })}${all ? layer(drawing(SAUSAGES, [-6, -12, 104, 52]), { width: 19, height: 9.5, name: "finds", more: laid(8, -10) }) : ""}</div>` + crew +
      `<div class="part" style="${laid(said[0] - wide / 2, said[1] - (wide * 144) / 300)}">${says(lines, wide, all ? 0 : -44)}</div>`;

    // Whoever holds the light: the first one of the crew, or the helicopter.
    const torch = [team[0] + 38 * tall, ground - 53 * tall];
    const above = upright ? [[width + 30, 18], [80, 17], [20, hole[1] - 40]] : [[width + 30, 20], [paper[0] + 67, 18], [60, 19]];
    const [far, near, close] = flies ? above : [torch, torch, torch];
    const spot = (x, y, by, more = {}) => ({ x, y, by, wide: 1, ...more });
    const off = flies ? spot(width + 55, ground + 8, far, { on: 0 }) : spot(-60, ground - 10, torch, { on: 0 });
    const read = spot(paper[0] + 23, paper[1] + 27, near);
    const [before, beyond] = [spot(hole[0] - 34, hole[1] - 38, near), spot(hole[0] + 24, hole[1] + 34, close)];
    const found = spot(...hole, close);
    const wanders = (start, legs) => {
      for (const [css, seen] of Object.entries(NIGHTS)) move(find(css), ...journey(u, seen(start), legs.map(([takes, places]) => [takes, places.map(seen)])));
    };
    // Nobody sees what hangs there before it is dark.
    move(find(".wall"), [{ opacity: 0 }, { opacity: 1 }], { duration: 50, delay: DARK });
    const trembles = (one) => [[0.6, -0.4], [-0.5, 0.5], [0.4, 0.3], [0, 0]].map(([x, y]) => ({ ...one, x: one.x + x, y: one.y + y }));
    // It has gone past it. It stops. It comes back.
    wanders({ ...off, dark: 0 }, [[DARK, [off]], [WALKS, [off]], [330, glides(off, read)], [READS, trembles(read)], [430, glides(read, before)], [440, glides(before, beyond)], [560, [{ ...beyond, x: beyond.x + 0.6 }, beyond]], [200, glides(beyond, found)]]);
    const walks = (css, from, to, steps, high, takes) => {
      const [frames, options] = journey(u, { x: from, y: ground }, [[takes, hops({ x: from, y: ground }, { x: to, y: ground }, steps, high)]]);
      move(find(css), frames, { ...options, delay: 100 });
    };
    team.forEach((x, index) => walks(`.c${index}`, x - 60, x, 5, 3, WALKS + 200 + index * 90));
    walks(".dog", -34, sniffs, 7, 1.4, WALKS + 300);
    if (!still) {
      later(60, () => sound("owl", 0.5));
      for (const step of [0, 1, 2, 3, 4]) later(180 + step * 160, () => sound("tiptoe", 0.5));
      later(DARK + WALKS, () => sound("clicks", 0.9));
      if (flies) later(DARK, () => sound("chops", 0.55));
      for (const after of [1300, 2700]) later(after, () => sound("sniffs", 0.6));
    }
    return () => {
      // Oh. There they are, or not there at all.
      wanders(found, [[all ? 300 : 160, glides(found, all ? spot(upright ? 44 : 46, ground - 22, close, { wide: 1.6 }) : { ...found, wide: 1.42 })]]);
      const opens = 620;
      for (const mateLayer of stage.querySelectorAll(".mate")) move(mateLayer, [{ transform: "none" }, { transform: `translateY(${-5 * u}px) rotate(-7deg)`, offset: 0.35 }, { transform: "none", offset: 0.7 }, { transform: `translateY(${-1.2 * u}px)`, offset: 0.85 }, { transform: "none" }], { duration: 480, delay: 120 });
      if (all) {
        for (const index of [0, 1, 2]) {
          move(find(`.shade${index}`), [{ opacity: 1 }, { opacity: 0 }], { duration: 120, delay: 200 });
          move(find(`.real${index}`), [{ opacity: 0, transform: "none" }, { opacity: 1, transform: `translateY(${-2 * u}px)`, offset: 0.4 }, { opacity: 1, transform: "none" }], { duration: 260, delay: 200 + index * 60 });
        }
        move(find(".finds"), [{ opacity: 0 }, { opacity: 1 }], { duration: 60, delay: 200 });
      }
      move(find(".says"), [{ opacity: 0, transform: "scale(.2)" }, { opacity: 1, transform: "scale(1.12)", offset: 0.6 }, { opacity: 1, transform: "none" }], { duration: 260, delay: opens });
      if (still) return;
      later(120, () => sound("caught", 0.8));
      later(opens, () => sound("bubble"));
      later(opens + 350, () => sound("crowd-laugh.mp3", 0.8));
    };
  },
};
