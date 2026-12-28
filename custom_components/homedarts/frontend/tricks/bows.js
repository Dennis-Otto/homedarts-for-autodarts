/*
 * The bows after a match: the surprises of the evening come back on stage, half of them on each side of the photo or the
 * dart of the winner, and bow twice. Each picture stands still, and what moves is all of it at once, so eight of them cost
 * an old tablet no more than one that plays. show/finale.js says when.
 */

import { CHEERING, INK, star } from "./parts.js";
import { heroOf } from "./hero.js";
import { draw, STICKER_CSS } from "./sticker.js";

// How long all of it takes, in milliseconds: they come, they bow twice, and they are gone.
const TAKES = 6500;
// A sticker is so much wider than high, and so is the golden one with its stars, about.
const SHAPE = 340 / 270;
// The dart of the winner in its picture, and its share of the height: more where the card is wider than high.
const HERO = 120 / 150;
const [TALL, LOW] = [0.27, 0.4];

const BOWS_CSS = `
  .bows { position: absolute; inset: 0; overflow: hidden; font-family: system-ui, "Segoe UI", Roboto, sans-serif; color: #fff; background: radial-gradient(circle at 50% 40%, #2a3350f0, #0a0e18fa 75%); animation: bows-dim .4s ease-out; }
  .bows .light { position: absolute; top: -4%; left: 50%; width: 46%; height: 104%; background: linear-gradient(#ffe27a66, #ffe27a0a 85%); clip-path: polygon(46% 0, 54% 0, 100% 100%, 0 100%); transform-origin: 50% 0; }
  .bows .light.left { transform: translateX(-50%) rotate(24deg); }
  .bows .light.right { transform: translateX(-50%) rotate(-24deg); }
  .bows .title { position: absolute; left: 0; right: 0; top: 0; text-align: center; font-weight: 800; color: #ffd60a; }
  .bows .one { position: absolute; animation: bows-come .55s cubic-bezier(.3,1.5,.6,1) var(--after) both; }
  .bows .one > div { width: 100%; height: 100%; transform-origin: 50% 90%; animation: bows-bow 1.15s ease-in-out 2.1s 2; }
  .bows .hero > div { animation-name: bows-hop; }
  .bows .hero svg { width: 100%; height: 100%; overflow: visible; }
  .bows .hero img { position: absolute; left: -10%; bottom: 0; width: 120%; aspect-ratio: 1; box-sizing: border-box; border: .7vmin solid #ffd60a; border-radius: 50%; object-fit: cover; }
  .bows .who { position: absolute; text-align: center; font-weight: 900; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; animation: bows-dim .4s 1.4s both; }
  .bows .sticker { left: 0; top: 0; }
  @keyframes bows-dim { from { opacity: 0; } }
  @keyframes bows-come { from { opacity: 0; transform: translateY(60%) scale(.4); } }
  @keyframes bows-bow { 0%, 100% { transform: none; } 40%, 65% { transform: perspective(500px) rotateX(-46deg) scale(.97); } }
  @keyframes bows-hop { 0%, 100% { transform: none; } 45% { transform: translateY(-12%); } }
  .bows.still * { animation: none !important; }
  @media (prefers-reduced-motion: reduce) { .bows, .bows * { animation: none !important; } }
`;

// Where everybody stands in a room of this size: the title, the winner with the name below, and `count` pictures, the
// first ones on the left or, where the room is higher than wide, above.
export function placesOf({ width, height }, count) {
  const wide = width > height;
  const line = Math.min(height * 0.09, width * 0.075);
  const free = height - line * 1.3;
  const top = line * 1.3;
  const hero = Math.min(free * (wide ? LOW : TALL), width * 0.3);
  const name = line * 1.1;
  const middle = { width: hero * HERO, height: hero, x: (width - hero * HERO) / 2, y: top + (free - hero - name) / 2 };
  const [first, second] = [Math.ceil(count / 2), Math.floor(count / 2)];
  const wing = wide ? { width: (width - Math.max(middle.width * 1.2, width * 0.16)) / 2, height: free } : { width, height: (free - hero - name * 1.2) / 2 };
  // All of them are as large as those of the fuller side can be.
  const rows = [1, 2, 3, 4].map((lines) => ({ lines, across: Math.ceil(first / lines) }));
  const sizeOf = ({ lines, across }) => Math.min(wing.width / across, (wing.height / lines) * SHAPE) * 0.96;
  const best = rows.reduce((one, other) => (sizeOf(other) > sizeOf(one) ? other : one));
  const size = { width: sizeOf(best), height: sizeOf(best) / SHAPE };
  const stands = (many, left, above) =>
    Array.from({ length: many }, (_, index) => {
      const row = Math.floor(index / best.across);
      const [lines, across] = [Math.ceil(many / best.across), Math.min(best.across, many - row * best.across)];
      const [cell, high] = [wing.width / across, wing.height / lines];
      return { ...size, x: left + cell * ((index % best.across) + 0.5) - size.width / 2, y: above + high * (row + 0.5) - size.height / 2 };
    });
  return {
    title: line,
    hero: middle,
    name: { x: 0, y: middle.y + hero, width, height: name },
    all: [...stands(first, 0, top), ...stands(second, wide ? width - wing.width : 0, wide ? top : height - wing.height)],
  };
}

const lies = ({ x, y, width, height }) => `left:${x.toFixed(1)}px;top:${y.toFixed(1)}px;width:${width.toFixed(1)}px;height:${height.toFixed(1)}px`;

// The picture. `figures` are the surprises, each as a fact with its `title` and the dart that its player `wears`; `winner`
// has a `name`, already safe for markup, and wears one as well. Who has a photo, its address in `face`, stands there with it.
export function drawBows(room, { figures, winner, title, still }) {
  const places = placesOf(room, figures.length);
  const one = ({ fact, title: words, wears }, index) => {
    const place = places.all[index];
    const picture = draw(fact, words, { still: true, wears, place: { x: 0, y: 0, width: place.width, height: place.height } });
    return `<div class="one" style="${lies(place)};--after:${(0.15 + index * 0.1).toFixed(2)}s"><div>${picture}</div></div>`;
  };
  const photo = winner.face && `<img src="${winner.face}" alt="">`;
  const dart = heroOf(winner.wears)(undefined, { arms: CHEERING, eyes: "happy", mouth: "grin" });
  const hero =
    `<svg viewBox="-60 -124 120 150" stroke="${INK}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round">` +
    `<ellipse cx="0" cy="12" rx="46" ry="10" fill="#ffc21a"/>${dart}${star(-46, -88, 9)}${star(46, -88, 9)}</svg>`;
  return (
    `<div class="bows${still ? " still" : ""}"><div class="light left"></div><div class="light right"></div>` +
    `<div class="title" style="font-size:${(places.title * 0.62).toFixed(1)}px;line-height:${(places.title * 1.3).toFixed(1)}px">${title}</div>` +
    figures.map(one).join("") +
    `<div class="one hero" style="${lies(places.hero)};--after:1.1s"><div>${photo || hero}</div></div>` +
    `<div class="who" style="${lies(places.name)};font-size:${(places.name.height * 0.8).toFixed(1)}px">${winner.name}</div></div>`
  );
}

// What the stage plays, see show/stage.js. Whoever goes on taps through it.
export function bows(cast, { styles, still }) {
  return {
    over: "card",
    ms: TAKES,
    through: true,
    mount({ root, room }) {
      const sheet = document.createElement("style");
      sheet.textContent = styles(`${STICKER_CSS}${BOWS_CSS}`);
      root.append(sheet);
      room.innerHTML = drawBows(room.getBoundingClientRect(), { ...cast, still });
      return {};
    },
  };
}
