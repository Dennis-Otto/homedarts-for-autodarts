/*
 * A caller of one's own: the voice pack that a player has chosen for what they throw (own_callers.py). It says the points
 * of each visit, a bust and the player's own game shot, and nothing else: so everybody hears whose turn it was, and what is
 * for all of them stays with one host.
 *
 * Such a call is all in that voice or not at all. Where the voice has no sound for it, where it is no number and the voice
 * speaks another language than the host, or where a sound would come late, the host says all of it, as if nobody had
 * chosen anything. A name that the voice hasn't recorded is left out, as every pack does: the voice says who it is.
 */

import { callerSounds, throwsAhead, voicePack } from "./caller.js";
import { callerAudio, inTime, loadSound, SOUND_PATIENCE, soundUrl } from "./caller-voice.js";

// After how many milliseconds a pack is asked for again that wasn't there.
const ASK_AGAIN = 60_000;
// So long a sound may take that isn't here yet before the host speaks instead, in milliseconds: he has his own delay.
const OWN_SOUND_WAIT = 600;

const isNumber = ({ kind, score }) => kind === "score" && score > 0;
const tongue = (language) => String(language).toLowerCase().split("-")[0];

export class OwnCallers {
  constructor(caller) {
    this.caller = caller;
    // The packs that players of this game have chosen, by their names, each with its `voice`, null while there is none,
    // when it was `asked` for, and whether the answer `comes`.
    this.packs = new Map();
  }

  // Whether somebody at the board is heard in a voice of their own.
  get speak() {
    return [...this.packs.values()].some(({ voice }) => voice);
  }

  // Asks for the packs of whoever plays. The one of the board is there already.
  follow(seats) {
    const { pack: board } = this.caller;
    const chosen = new Set(seats.map(({ own }) => own).filter((pack) => pack && pack !== board));
    for (const pack of this.packs.keys()) if (!chosen.has(pack)) this.packs.delete(pack);
    for (const pack of chosen) {
      const { voice, comes, asked } = this.packs.get(pack) ?? { asked: -Infinity };
      if (!voice && !comes && Date.now() - asked >= ASK_AGAIN) this.load(pack);
    }
  }

  // Home Assistant tells of new sounds in a pack, or that it is gone or back.
  changed(pack) {
    if (this.packs.has(pack)) this.load(pack);
  }

  async load(pack) {
    const { voice = null } = this.packs.get(pack) ?? {};
    const own = { voice, comes: true, asked: Date.now() };
    this.packs.set(pack, own);
    try {
      own.voice = voicePack(await this.caller.card._hass.callWS({ type: "homedarts/voice_pack", pack }));
    } catch (error) {
      // Without an answer, as while the Wi-Fi is away, the sounds from before stay.
      if (error?.code === "not_found") own.voice = null;
    }
    own.comes = false;
    if (own.voice && this.packs.get(pack) === own) this.caller.ahead();
  }

  // The files that these voices may need in this game, a list for each of them.
  ahead(state) {
    return [...this.packs.values()].filter(({ voice }) => voice).map(({ voice }) => throwsAhead(voice, state));
  }

  // A call in the voice of whoever threw what it tells, with its parts; null where the host says it.
  says(call) {
    const voice = this.packs.get(call.own)?.voice;
    if (!voice || !(isNumber(call) || this.understood(voice))) return null;
    const parts = (callerSounds(call, (key) => voice.sounds.has(key), this.caller.t) ?? []).filter(({ sound }) => sound);
    if (!parts.length) return null;
    return { ...call, voice, parts: parts.map((part) => ({ ...part, url: soundUrl(voice.sounds.get(part.sound)) })) };
  }

  // Whether a voice speaks the language of the host, as far as anybody knows.
  understood({ language }) {
    const { voice, lang } = this.caller;
    return !language || tongue(language) === tongue(voice?.language ?? lang);
  }

  // Whether the sounds of such a call are here in a moment, or at all where nobody else can say it.
  comes({ parts }) {
    const sounds = parts.map(({ url }) => loadSound(url, this.caller.fetch, callerAudio.context));
    return inTime(Promise.all(sounds), this.caller.dumb ? SOUND_PATIENCE : OWN_SOUND_WAIT).then(
      () => true,
      () => false
    );
  }
}

// The files of several voices as they are fetched: in turn, so that each has what it needs first.
export const byTurns = (lists) => lists.flatMap((list, own) => list.map((files, place) => ({ files, own, place }))).sort((one, other) => one.place - other.place || one.own - other.own).map(({ files }) => files);
