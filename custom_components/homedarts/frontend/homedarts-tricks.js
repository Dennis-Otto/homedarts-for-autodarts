/*
 * The stickers and the scenes of the tricks, the small surprises that the integration finds in a visit
 * (tricks.py): their pictures, their titles and their tunes. A page loads them only for a
 * scoreboard that wants tricks, see showtime.js. In Home Assistant they are one file as the
 * cards are (card_bundle.py), so this module names every file of tricks/.
 */

import { sticker } from "./tricks/sticker.js";
import { bows } from "./tricks/bows.js";
import { TITLES } from "./tricks/titles.js";
import { dresser } from "./tricks/dresser.js";
import { DART_WORDS } from "./tricks/words.js";
import { scene, sceneOf, SCENE_WORDS, warmScenes } from "./tricks/scene.js";
import "./tricks/hero.js";
import "./tricks/parts.js";
import "./tricks/cheers.js";
import "./tricks/fails.js";
import "./tricks/own.js";
import "./tricks/place.js";
import "./tricks/tune.js";
import "./tricks/scene-parts.js";
import "./tricks/noises.js";
import "./tricks/table.js";
import "./tricks/crack.js";
import "./tricks/tumbleweed.js";
import "./tricks/hundred.js";
import "./tricks/news.js";
import "./tricks/doors.js";
import "./tricks/ambulance.js";
import "./tricks/scene-ways.js";
import "./tricks/scene-words.js";
import "./tricks/search.js";
import "./tricks/breakfast.js";
import "./tricks/overtake.js";
import "./tricks/phoenix.js";
import "./tricks/slide.js";
import "./tricks/tightrope.js";
import "./tricks/flood.js";
import "./tricks/terminal.js";
import "./tricks/var.js";
import "./tricks/deckchair.js";
import "./tricks/notice.js";
import "./tricks/duel.js";
import "./tricks/award.js";
import "./tricks/lift.js";
import "./tricks/shop.js";
import "./tricks/bonus.js";
import "./tricks/snores.js";
import "./tricks/cobwebs.js";

// Every text that a page gets with them, by language.
const texts = Object.fromEntries(Object.entries(TITLES).map(([lang, titles]) => [lang, { ...titles, ...DART_WORDS[lang], ...SCENE_WORDS[lang] }]));
export const tricks = () => ({ sticker, sceneOf, scene, warmScenes, bows, dresser, titles: texts });
