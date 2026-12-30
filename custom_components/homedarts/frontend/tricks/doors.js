/*
 * The darts were thrown at one number, and two of them went to its neighbours. So a dart stands in a hallway and opens
 * the wrong door, where the neighbour sits in the bathtub. The number that it was looking for has waited next door all
 * the time. The second time it wakes the other neighbour as well, and the third time the number has moved.
 */

import { dies, Sheet } from "./noises.js";
import { box, circle, GOLD, INK, label, line, oval, path, PINK, PLAIN, times, WHITE } from "./parts.js";
import { drawing, layer, laid } from "./scene-parts.js";

// The numbers around the board.
const AROUND = [20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5];
const besideThe = (number) => [-1, 1].map((step) => AROUND[(AROUND.indexOf(number) + step + 20) % 20]);
// The room behind a door, 100 wide and 170 high.
const ROOM = [0, 0, 100, 170];
const looksOut = (number, y, size, eyes) =>
  label(number, 53, y, size, GOLD).replace("<text ", '<text style="stroke:#1d2433;stroke-width:7px;paint-order:stroke" ') +
  [-1, 1].map((side) => (eyes ? circle(53 + side * 11, y - size * 0.98, 9, WHITE, 'stroke-width="3"') + circle(53 + side * 9, y - size * 0.96, 3.6, INK, PLAIN) : line(`M${46 + side * 11} ${y - size * 0.98}q7 6 14 0`, INK, 4))).join("");
const bath =
  `<rect width="100" height="170" fill="#bfe9f5" stroke="none"/>${times(5, (index) => line(`M0 ${20 + index * 24}H100`, "#9fd6e6", 2))}${times(3, (index) => line(`M${25 + index * 25} 0V120`, "#9fd6e6", 2))}`;
const tub = path("M4 112H96L88 158Q50 168 12 158Z", WHITE) + times(6, (index) => circle(12 + index * 15, 112 - (index % 2) * 5, 9, "#eefaff", 'stroke-width="2.5"'));
const showerCap = path("M24 52Q26 24 50 24T76 52Q50 42 24 52Z", PINK) + circle(40, 38, 3, WHITE, PLAIN) + circle(58, 34, 3, WHITE, PLAIN);
const night = `<rect width="100" height="170" fill="#27305c" stroke="none"/>` + circle(80, 26, 10, "#ffe9a8", PLAIN) + circle(84, 23, 9, "#27305c", PLAIN);
const bed = path("M0 118Q50 96 100 118V170H0Z", "#5b7bd5") + line("M0 134Q50 112 100 134", "#8fa8ea", 5);
const nightcap = path("M27 56Q30 22 58 20Q82 22 90 46Q72 36 73 56Z", "#e5383b") + circle(90, 48, 6.5, WHITE, 'stroke-width="3"') + line("M26 57H75", WHITE, 7);
const lit = `<rect width="100" height="170" fill="#ffd98a" stroke="none"/>` + oval(50, 172, 60, 26, "#ffefc2", PLAIN);
const wall = `<rect width="100" height="170" fill="#6d3327" stroke="none"/>` + times(12, (row) => times(4, (column) => box(column * 32 - (row % 2) * 16, row * 14 + 1, 30, 12, 1, ["#9c4a36", "#a9533d", "#8f4331"][(row + column) % 3], PLAIN)));
const handle = circle(86, 92, 5, GOLD, 'stroke-width="3"');
const nameplate = (number) => box(28, 18, 44, 32, 5, "#f4e7c8", 'stroke-width="3"') + label(number, 50, 43, 27, INK);
const leaf = (number, color) => box(1, 1, 98, 168, 3, color) + box(14, 62, 72, 42, 3, "none", 'stroke-width="3" opacity=".4"') + box(14, 114, 72, 42, 3, "none", 'stroke-width="3" opacity=".4"') + handle + nameplate(number);

// What somebody says, with a tip below that points to who says it, or a note without one.
const tells = (words, name, more, tip = true) => {
  const lines = words.split("|");
  const wide = Math.max(...lines.map((one) => one.length)) * 16 + 44;
  const high = lines.length * 34 + 22;
  return layer(drawing(path(`M10 0H${wide - 10}Q${wide} 0 ${wide} 10V${high - 10}Q${wide} ${high} ${wide - 10} ${high}${tip ? `H${wide / 2 + 14}L${wide / 2} ${high + 18}L${wide / 2 - 12} ${high}` : ""}H10Q0 ${high} 0 ${high - 10}V10Q0 0 10 0Z`, WHITE) + lines.map((one, index) => label(one, wide / 2, 36 + index * 34, 28, INK)).join(""), [-4, -4, wide + 8, high + 24]), {
    ...{ width: wide * 0.2, height: (high + 24) * 0.2 * (wide / (wide + 8)), name: `says ${name}`, more: `${more(wide * 0.2)}` },
  });
};

export const doors = {
  name: "doors",
  suits: ({ value }, { beds }) => Boolean(beds) && AROUND.includes(value),
  words: {
    doors_busy: ["Occupied!", "Besetzt!", "¡Ocupado!", "Occupé !", "Bezet!", "Zajęte!"],
    doors_sleeps: ["Shhh!", "Pssst!", "¡Chsss!", "Chuuut !", "Ssst!", "Ciii!"],
    doors_here: ["Over here!", "Hier drüben!", "¡Aquí, aquí!", "Par ici !", "Hierzo!", "Tutaj!"],
    doors_gone: ["Moved.|Too quiet here.", "Umgezogen.|Kam nie wer.", "Me mudé.|Nadie venía.", "Déménagé.|Trop calme.", "Verhuisd.|Kwam nooit wie.", "Przeprowadzka.|Za cicho tu."],
  },
  ms: 6400,
  punch: 4250,
  noises: {
    steps: () => new Sheet(0.5, 81).tone(0, 0.06, 190, 120, 0.7).hiss(0, 0.03, () => 900, dies(0.6)).tone(0.26, 0.06, 170, 110, 0.7).hiss(0.26, 0.03, () => 800, dies(0.6)),
    knock: () => new Sheet(0.5, 83).tone(0, 0.07, 240, 170, 0.9).hiss(0, 0.02, () => 1500, dies(0.8)).tone(0.17, 0.07, 240, 170, 1).hiss(0.17, 0.02, () => 1500, dies(0.8)),
    hinge: () => {
      const sheet = new Sheet(0.6, 85);
      for (let start = 0; start < 0.5; start += sheet.chance(0.012, 0.03)) sheet.hiss(start, 0.02, () => 500 + 900 * start, dies(1 - start), 9);
      return sheet;
    },
    slam: () => new Sheet(0.6, 87).tone(0, 0.3, 110, 45, 1).hiss(0, 0.08, () => 700, dies(1.6)).cracks(0, 0.05, 6, 0.7),
    yelp: () => new Sheet(0.3, 89).tone(0, 0.26, 620, 940, 0.5, { fall: 1 }).tone(0, 0.26, 1240, 1880, 0.15, { fall: 1 }),
  },
  css: `
    .doors .hall { background: linear-gradient(#e8d2a6 0, #dfc391 100%); }
    .doors .floor { left: 0; right: 0; bottom: 0; background: linear-gradient(#8a5a3c, #6b4229); border-top: calc(var(--u) * 1.4) solid #5b3a26; }
    .doors .door { overflow: hidden; background: #1d2433; }
    .doors .room, .doors .leaf { position: absolute; left: 0; top: 0; width: 100%; height: 100%; }
    .doors .leaf { transform-origin: 0 50%; }
    .doors .leaf > svg, .doors .room > svg { display: block; width: 100%; height: 100%; }
    .doors .who { position: absolute; left: 0; top: 0; width: 100%; height: 100%; }
    .doors .says { opacity: 0; transform-origin: 50% 100%; }
  `,
  play({ stage, width, height, upright, u, still, hero, find, later, move, sound }, { value }, { beds, t, round }) {
    const [left, right] = besideThe(value);
    const first = beds.some((bed) => bed.replace(/\D/g, "") === String(left)) ? 0 : 2;
    const wide = upright ? 28 : 31;
    const high = wide * 1.7;
    const gap = upright ? 32.5 : 39;
    const floor = upright ? height * 0.62 : height * 0.86;
    const middle = width / 2;
    const at = (index) => middle + (index - 1) * gap;
    const colors = ["#3f7f8f", "#b5483c", "#4d7a4f"];
    const gone = round > 2;
    // In the bathtub is whoever gets the visit first, and the other neighbour sleeps.
    const rooms = [left, value, right].map((number, index) => {
      if (index === 1) return gone ? wall : lit + `<g class="who">${looksOut(number, 146, 56, true)}</g>`;
      return index === first ? bath + looksOut(number, 118, 58, true) + showerCap + tub : night + looksOut(number, 124, 58, false) + nightcap + bed;
    });
    const door = (index) =>
      `<div class="part door d${index}" style="${laid(at(index) - wide / 2, floor - high)}width:calc(var(--u) * ${wide});height:calc(var(--u) * ${high.toFixed(1)});box-shadow:0 0 0 calc(var(--u) * 1.2) #6b4229;"><div class="room">${drawing(rooms[index], ROOM)}</div><div class="leaf">${drawing(leaf([left, value, right][index], colors[index]), ROOM)}</div></div>`;
    const above = (index) => (size) => laid(Math.max(2, Math.min(width - size - 2, at(index) - size / 2)), floor - high - 14);
    const size = upright ? 27 : 29;
    stage.innerHTML =
      `<div class="full hall fades"></div><div class="part floor fades" style="height:calc(var(--u) * ${(height - floor).toFixed(1)})"></div>` +
      `<div class="full fades">${[0, 1, 2].map(door).join("")}</div>` +
      tells(t("scene_doors_busy"), "busy", above(first)) + (round > 1 ? tells(t("scene_doors_sleeps"), "sleeps", above(2 - first)) : "") +
      tells(t(gone ? "scene_doors_gone" : "scene_doors_here"), "here", gone ? (long) => laid(middle - long / 2, floor - high * 0.7) : above(1), !gone) +
      `<div class="part walks" style="${laid(middle - size / 2, floor + 7 - size * 1.32)}"><div class="part hops">${layer(drawing(hero("#3a86ff", { mouth: "oh" }), [-50, -128, 100, 132]), { width: size, height: size * 1.32 })}</div></div>`;
    const to = (index) => ({ transform: `translateX(${(at(index) - middle + (index === 1 ? 0 : (1 - index) * wide * 0.72)) * u}px)` });
    const before = (index) => ({ transform: `translateX(${(index - 1) * gap * u}px)` });
    const outside = { transform: `translateX(${-(middle + size) * u}px)` };
    const [opens, shut] = [-82, 0].map((turned) => ({ transform: `perspective(${(150 * u).toFixed(0)}px) rotateY(${turned}deg)` }));
    const hops = (delay, count) => {
      const steps = Array.from({ length: count * 2 + 1 }, (_, index) => ({ transform: index % 2 ? `translateY(${-size * 0.16 * u}px) rotate(${index % 4 === 1 ? 5 : -5}deg)` : "none" }));
      later(delay, () => move(find(".hops"), steps, { duration: count * 170 }));
      for (let step = 0; step < count; step += 2) later(delay + step * 170, () => sound("steps", 0.6));
    };
    const pops = (part, delay, duration = 240) => move(find(part), [{ opacity: 0, transform: "scale(.3)" }, { opacity: 1, transform: "scale(1.12)", offset: 0.6 }, { opacity: 1, transform: "none" }], { duration, delay });
    // Knocks, opens the door, and flies back once it slams.
    const visits = (index, begins, ends, bubble) => {
      const leaves = find(`.d${index} .leaf`);
      later(begins, () => sound("knock", 0.9));
      later(begins + 420, () => sound("hinge", 0.7));
      move(leaves, [shut, opens], { duration: 260, delay: begins + 440, easing: "ease-out" });
      later(begins + 700, () => sound("yelp", 0.5));
      pops(bubble, begins + 700);
      later(ends, () => sound("slam", 1));
      later(ends, () => {
        move(leaves, [opens, shut], { duration: 110, easing: "ease-in" });
        move(find(bubble), [{ opacity: 1 }, { opacity: 0 }], { duration: 120 });
        if (!still) move(find(".hall"), [{ transform: "none" }, { transform: "scale(1.02)" }, { transform: "none" }], { duration: 160 });
      });
    };
    const other = 2 - first;
    // What it does with its feet: in, to the first door, back from it, and to the other one.
    const goes = [[outside, to(1), 250, 850, 5], [to(1), to(first), 1250, 340, 2]];
    if (round > 1) {
      visits(first, 1600, 2560, ".busy");
      goes.push([to(first), to(other), 2640, 420, 3], [to(other), before(other), 4000, 220, 1]);
      visits(other, 3060, 3960, ".sleeps");
    } else {
      visits(first, 1650, 3350, ".busy");
      // Past the right one, on to the next wrong one.
      goes.push([to(first), before(other), 3420, 700, 4]);
    }
    if (still) {
      move(find(`.d${first} .leaf`), [shut, opens], {});
      pops(".busy", 0);
      move(find(".walks"), [to(first), before(other)], {});
    } else
      goes.forEach(([from, where, delay, duration, count], index) => {
        const walk = () => move(find(".walks"), [from, where], { duration, easing: "ease-in-out" });
        if (index) later(delay, walk);
        else move(find(".walks"), [from, where], { duration, delay, easing: "ease-in-out" });
        hops(delay, count);
      });
    return () => {
      sound("hinge", 0.8);
      move(find(".d1 .leaf"), [shut, opens], { duration: 320, delay: 60, easing: "ease-out" });
      pops(".here", 420, 300);
      if (!gone) later(420, () => sound("yelp", 0.6));
      later(900, () => sound("crowd-laugh.mp3", 0.7));
    };
  },
};
