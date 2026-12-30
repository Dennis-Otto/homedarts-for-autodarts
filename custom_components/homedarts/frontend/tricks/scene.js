/*
 * A scene: the surprises that beginners see most take the whole screen, in place of a sticker. Each is one
 * joke with a beginning, a silence and a punchline, and its noises come with the picture. A scene is over with
 * the next dart, a tap, or by itself, as everything on the stage (show/stage.js).
 *
 * What moves is a part of its own, which the graphics card moves: only `transform` and `opacity` change, and
 * nothing is drawn anew while it does. So an old tablet has a few parts to move, and nothing to draw.
 */

import { ambulance } from "./ambulance.js";
import { award } from "./award.js";
import { bonus } from "./bonus.js";
import { breakfast } from "./breakfast.js";
import { cobwebs } from "./cobwebs.js";
import { crack } from "./crack.js";
import { deckchair } from "./deckchair.js";
import { doors } from "./doors.js";
import { duel } from "./duel.js";
import { HERO_CSS, heroOf } from "./hero.js";
import { noise, warm } from "./noises.js";
import { flood } from "./flood.js";
import { hundred } from "./hundred.js";
import { lift } from "./lift.js";
import { news } from "./news.js";
import { notice } from "./notice.js";
import { terminal } from "./terminal.js";
import { tightrope } from "./tightrope.js";
import { MOVES_CSS } from "./parts.js";
import { overtake } from "./overtake.js";
import { phoenix } from "./phoenix.js";
import { search } from "./search.js";
import { shop } from "./shop.js";
import { slide } from "./slide.js";
import { snores } from "./snores.js";
import { tumbleweed } from "./tumbleweed.js";
import { review } from "./var.js";

// How often a scene comes before it begins anew: each time it has grown.
export const ROUNDS = 3;
// The scenes of a surprise, which take turns, and how they are spread over an evening: only every so many times (`every`)
// brings one, and the others the sticker. After the last round come as many without a scene as with one, or `anew` - 1
// times as many, and then they begin anew. So a long evening has scenes to its end, and the same picture comes again only
// after about 40 minutes or more. Measured with evenings of three beginners; what comes all the time waits the longest.
export const SCENES = {
  three_misses: { scenes: [crack, search], every: 4, anew: 1 },
  lonely_one: { scenes: [tumbleweed], every: 3 },
  best_so_far: { scenes: [hundred], every: 2 },
  premiere: { scenes: [news], every: 2 },
  wrong_door: { scenes: [doors], every: 3 },
  cheer_up: { scenes: [ambulance], every: 4, anew: 1 },
  slide: { scenes: [slide], every: 3 },
  nine_lives: { scenes: [tightrope], every: 2, anew: 4 },
  breakfast: { scenes: [breakfast] },
  overtake: { scenes: [overtake] },
  first_dart_bust: { scenes: [terminal] },
  serial_bust: { scenes: [flood], anew: 4 },
  phoenix: { scenes: [phoenix] },
  wire: { scenes: [review] },
  deck_chair: { scenes: [deckchair] },
  fallen_dart: { scenes: [notice] },
  duel: { scenes: [duel] },
  last_place: { scenes: [award] },
  crash: { scenes: [lift] },
  double_trouble: { scenes: [shop] },
  closed_shop: { scenes: [shop] },
  bonus_card: { scenes: [bonus] },
  snoring_board: { scenes: [snores], every: 2 },
  cobwebs: { scenes: [cobwebs] },
};

// The scene for what has just happened, with its round from 1 on, or null. One in gold is rarer than any scene, so it stays
// a sticker with its stars.
export function sceneOf(fact, visit) {
  const { trick, golden, times_all: times = 1 } = fact;
  const { scenes = [], every = 1, anew = 2 } = SCENES[trick] ?? {};
  const all = scenes.length * ROUNDS;
  const place = ((times - 1) / every) % (all * anew);
  if (golden || !Number.isInteger(place) || place >= all) return null;
  const found = scenes[place % scenes.length];
  return found.suits(fact, visit) ? { ...found, round: 1 + Math.floor(place / scenes.length) } : null;
}

const everyScene = Object.values(SCENES).flatMap(({ scenes }) => scenes);
// What stands on the pictures, by language: each scene has its words in English, German, Spanish, French, Dutch and Polish.
export const SCENE_WORDS = Object.fromEntries(
  ["en", "de", "es", "fr", "nl", "pl"].map((lang, index) => [lang, Object.fromEntries(everyScene.flatMap(({ words }) => Object.entries(words).map(([name, all]) => [`scene_${name}`, all[index]])))])
);

// A scene is drawn for a screen of a hundred units, whatever its shape: an upright phone is narrow, so there it
// takes the whole width.
const WIDER = 1.2;
const unitOf = ({ width, height }) => Math.min(width, height * WIDER) / 100;
// How loud the noises are below the caller.
const LOUD = 0.8;

const SCENE_CSS = `
  ${MOVES_CSS}${HERO_CSS}
  .scene { position: absolute; top: 0; right: 0; bottom: 0; left: 0; overflow: hidden; color: #fff; font-family: system-ui, "Segoe UI", Roboto, sans-serif; font-weight: 900; }
  .scene * { box-sizing: border-box; }
  .scene .part { position: absolute; }
  .scene .part > svg, .scene .full > svg { display: block; width: 100%; height: 100%; overflow: visible; }
  .scene .full { position: absolute; top: 0; right: 0; bottom: 0; left: 0; }
  .scene .fades { animation: scene-in .35s ease-out both; }
  @keyframes scene-in { from { opacity: 0; } }
  .scene.still * { animation: none !important; }
`;

// What the stage plays for it. `about` is what the show knows: `styles` for older browsers, `context()` of the
// audio of the page, `file(name)`, a sound that ships with the cards, `t`, whether the picture stands `still`,
// `wears`, the dart of the player, `main`, the part of the scoreboard with the scores, `table()`, what stands in
// it, `points` of the visit and its `beds`, `name` of the player, `seen(parts)`, where parts of the scoreboard are,
// `rest()`, where a skin has room, and `stays()`, whether the scene may go on.
export function scene(found, fact, about) {
  return {
    // One that comes to the table of a match leaves the buttons free: a tap on them does what it is meant for.
    ...(found.part ? { over: "scene", part: found.part, through: true } : { over: "screen" }),
    ms: found.ms,
    beside: true,
    // One that keeps to the edges leaves the scoreboard as it is: taps and keys go to what lies below.
    ...(found.edges ? { through: true } : { keys: true }),
    mount({ root, room, play, pace }) {
      const { still, wears, styles, context, file, stays } = about;
      const sheet = document.createElement("style");
      sheet.textContent = styles(SCENE_CSS + found.css);
      const stage = document.createElement("div");
      stage.className = `scene ${found.name}${still ? " still" : ""}`;
      const { width, height } = room.getBoundingClientRect();
      const u = unitOf({ width, height }) || 1;
      stage.style.setProperty("--u", `${u.toFixed(3)}px`);
      root.prepend(sheet);
      room.append(stage);
      const timers = new Set();
      const moves = new Set();
      const later = (ms, does) => timers.add(setTimeout(does, ms));
      const punch = found.play(
        {
          ...{ stage, u, still, later, width: width / u, height: height / u, upright: height > width, hero: heroOf(wears) },
          // What changes the picture without a move: at once for whoever wants less motion.
          soon: (ms, does) => (still ? does() : later(ms, does)),
          find: (part) => stage.querySelector(part),
          // Moves a part, or one of the scoreboard, until the scene is over. Whoever wants less motion sees where it ends.
          move: (part, frames, options) => {
            const moved = part?.animate?.(frames, { fill: "both", ...options, ...(still ? { duration: 1, delay: 0 } : {}) });
            if (moved) moves.add(moved);
          },
          // Returns what plays, once it does: a file has to be there first.
          sound: async (name, volume = 1) => {
            const audio = context();
            if (!audio) return null;
            const sound = name.endsWith(".mp3") ? await file(name).catch(() => null) : noise(audio, name, found.noises[name]);
            return sound && play(sound, { volume: volume * LOUD });
          },
        },
        fact,
        { ...about, round: found.round }
      );
      if (still) punch();
      else later(found.punch, punch);
      // A device that can't keep up has the sticker from now on, see Stage.pace.
      let last = null;
      let frame = window.requestAnimationFrame(function next(now) {
        if (last !== null) pace(now - last);
        last = now;
        frame = window.requestAnimationFrame(next);
      });
      let over;
      const done = new Promise((end) => (over = end));
      return {
        done,
        update: () => stays() || over(),
        destroy() {
          window.cancelAnimationFrame(frame);
          for (const timer of timers) clearTimeout(timer);
          for (const moved of moves) moved.cancel();
        },
      };
    },
  };
}

// The noises are made before anybody needs them, once somebody has seen a surprise.
export const warmScenes = (context) => warm(context, everyScene.flatMap(({ noises }) => Object.entries(noises)));
