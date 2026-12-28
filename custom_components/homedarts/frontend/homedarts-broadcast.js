/*
 * The page with the report of the evening, which a page loads with the first tap on its button, see
 * broadcast-button.js. In Home Assistant it is one file as the cards are (card_bundle.py), so this
 * module names every file of broadcast/. It gets what it needs of the cards as an argument: an import
 * would bring a second copy of them.
 */

import "./broadcast/css.js";
import "./broadcast/player.js";
import "./broadcast/share.js";
import { BroadcastSheet } from "./broadcast/sheet.js";
import { BROADCAST_WORDS } from "./broadcast/words.js";

export const broadcasts = (tools) => ({ words: BROADCAST_WORDS, open: (card) => new BroadcastSheet(card, tools) });
