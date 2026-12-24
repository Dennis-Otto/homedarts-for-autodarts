/*
 * The darts of the players (darts.py) as far as every page has them: which one a name has, the
 * small one beside a name, and the way to the editor, which comes with the pictures of the tricks.
 */

import { nameKey } from "./entities.js";
import { escapeHtml, fill, translate } from "./texts.js";
import { styles } from "./older-browsers.js";
import { loadTricks } from "./showtime.js";

// What there is to wear, in the order of darts.py: tests/fixtures/darts.json holds both together.
export const TO_WEAR = {
  color: ["#e5383b", "#ff8a3d", "#ffc21a", "#2a9d5b", "#12a5a5", "#3a86ff", "#8b5cf6", "#ff6fae"],
  face: ["happy", "cool", "cheeky", "starry", "grumpy", "moustache", "amazed", "cyclops"],
  hat: ["none", "cap", "wool", "crown", "cowboy", "propeller", "chef", "viking"],
};

// The dart of somebody who never dressed one: a guest goes by the seat, from 1.
export function dartByName(name, seat) {
  let total = 7;
  for (const letter of name === null ? `#${seat}` : nameKey(name)) total = (total * 31 + letter.codePointAt(0)) % 65521;
  const { color, face, hat } = TO_WEAR;
  return { color: color[total % 8], face: face[Math.floor(total / 8) % 8], hat: hat[1 + (Math.floor(total / 64) % 7)], earned: [] };
}

const knownDart = (dart) => (dart && /^#[0-9a-f]{6}$/i.test(dart.color) ? dart : null);
// The dart of a player as the profiles have it, or as it will be.
export const dartOf = (profiles, name) => {
  const players = profiles?.attributes?.players;
  const profile = (Array.isArray(players) ? players : []).find((player) => player && nameKey(String(player.name)) === nameKey(name));
  return knownDart(profile?.dart) ?? dartByName(name);
};
// That of a guest without a name: the one in this seat of the evening, or the first one.
export const dartOfGuest = (practice, seat) => {
  const players = practice?.attributes?.evening?.players;
  const guest = (Array.isArray(players) ? players : []).find((player) => player?.guest && player.player === seat);
  return knownDart(guest?.dart) ?? dartByName(null, seat);
};

// The darts of those who will play together, as the game has them (darts.py, apart): whoever chose a color
// keeps it, and of the others no two have the same. `players` are the names, or null for a guest, with their darts.
export function apart(players) {
  const seen = players.map(({ name, dart }, index) => {
    const first = dartByName(name, index + 1);
    const chosen = ["color", "face", "hat"].some((part) => dart[part] !== first[part]);
    return { key: name === null ? `#${index + 1}` : nameKey(name), dart, chosen };
  });
  const taken = new Set(seen.filter(({ chosen }) => chosen).map(({ dart }) => dart.color));
  for (const one of seen.filter(({ chosen }) => !chosen).sort((a, b) => (a.key < b.key ? -1 : 1))) {
    const { color: colors } = TO_WEAR;
    const first = colors.indexOf(one.dart.color);
    const color = colors.map((_, step) => colors[(first + step) % 8]).find((free) => !taken.has(free)) ?? one.dart.color;
    taken.add(color);
    one.dart = { ...one.dart, color };
  }
  return seen.map(({ dart }) => dart);
}

export const DART_CSS = `
  .dress {
    flex: 0 0 auto; display: inline-grid; place-items: center; width: 44px; min-width: 44px; min-height: 44px; padding: 0;
    border: 0; border-radius: 12px; background: none; cursor: pointer;
  }
  .dress svg { width: 30px; height: 40px; }
`;
export const dressButton = (dart, words, more) =>
  `<button type="button" class="dress" aria-label="${escapeHtml(words)}" title="${escapeHtml(words)}" ${more}>` +
  `<svg viewBox="-32 -112 64 116" fill="none" stroke="#1d2433" stroke-width="6" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true">` +
  `<path d="M0 0V-22" stroke="#7f8b9b"/><path d="M0 -68C-32 -76 -28 -104 -20 -108Q-8 -104 0 -92Q8 -104 20 -108C28 -104 32 -76 0 -68Z" fill="${dart.color}"/>` +
  `<path d="M-7 -18Q-15 -26 -15 -42T-7 -66H7Q15 -54 15 -42T7 -18Z" fill="#fff4dc"/><path d="M-5 -46V-44M5 -46V-44M-4 -34Q0 -30 4 -34"/></svg></button>`;

// Opens the editor in a card for a player, or for the guest in a seat; `told` hears of the new dart.
export async function openDresser(card, { name = null, seat = 1, shown, dart }, told = () => {}) {
  if (card.preview) return null;
  const tricks = await loadTricks();
  if (!tricks || !card.isConnected || card.shadowRoot.querySelector(".dresser")) return null;
  return tricks.dresser(card.shadowRoot, {
    name: shown,
    dart,
    first: dartByName(name, seat),
    all: TO_WEAR,
    t: (key) => translate(card._hass, key),
    escapeHtml,
    fill,
    styles,
    save: async (worn) => {
      const who = name === null ? { seat } : { name };
      const answer = await card._hass.callWS({ type: "homedarts/dress_dart", device_id: card._deviceId, ...who, dart: worn });
      told(answer.dart);
    },
  });
}
