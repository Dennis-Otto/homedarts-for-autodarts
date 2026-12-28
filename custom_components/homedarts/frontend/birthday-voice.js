/*
 * A birthday, as the caller has it before a match (birthdays.py): what the host says to whoever celebrates, and then the
 * song of the band, once for all of them. It comes after the welcome and before anybody walks on, and goes with the first
 * throw, like all that opens a match.
 *
 * The music of a skin has its rest meanwhile, as during a film (show/conductor.js). Under any other music there is no
 * song, as two bands at once are nothing but noise, and none either without the show, with "moments: off" or while
 * another board of a tournament has the band: then there are only the words. A voice that lacks the words, as a pack
 * from before the birthdays does, leaves it to the band.
 */

import { callerAudio, callerVoice, desk, inTime, showSound } from "./caller-voice.js";
import { birthdaySheet, SONG } from "./direction.js";
import { momentsOf } from "./showtime.js";

// How long the band waits for its sounds from the first word on, and a speaker for the words, in milliseconds.
const SONG_WAIT = 2000;
const WISH_AFAR = 2200;
// How often to look whether somebody throws while the band plays, in milliseconds.
const BAND_LOOKS = 100;

const pause = (time) => new Promise((done) => setTimeout(done, Math.max(0, time)));

export class BirthdayVoice {
  constructor(caller) {
    this.caller = caller;
  }

  // Whom the host congratulates with what the board has `told`, and with which words; whoever has gone home since is
  // not among them. The last one has the `song`.
  of({ wishes = [] }, seats) {
    const { config, shows } = this.caller;
    const plays = shows && momentsOf(config) !== "off" && !wishes.some(({ brief }) => brief);
    return wishes
      .map(({ seat, say, teases }, index) => {
        const { player, name } = seats.find((one) => one.player === seat) ?? {};
        return { player, index, who: { name: name ?? "" }, say: teases && config.teasing === false ? {} : say, whole: true };
      })
      .filter(({ player }) => player)
      .map((wish, index, all) => ({ ...wish, song: plays && index === all.length - 1 }));
  }

  // Their sentences in one go are on their way while he still says what comes `before` them, one after the other.
  order(wishes, { fact, place, before }) {
    let last = before;
    return wishes.map((wish) => {
      const take = last.then(() => this.caller.take({ ...wish, fact }, place, { wish: wish.index }));
      last = take;
      return { ...wish, take };
    });
  }

  // Says all of it on this page, unless it is `over` by then.
  async say(wishes, over) {
    const { caller } = this;
    const { round } = callerVoice;
    const here = () => !over() && caller.walking === round;
    const song = wishes.some((wish) => wish.song);
    const asked = Date.now();
    const sounds = song && Promise.allSettled(birthdaySheet(0, true).map(({ file }) => showSound(file)));
    // Whoever throws from now on sends the band home.
    caller.walking = round;
    for (const wish of wishes) {
      const told = await caller.wordsOf({ ...wish, told: Date.now() }, Boolean(callerAudio.context));
      if (told && here()) await caller.remark(wish.song ? alone(told) : told, over);
    }
    if (song && here()) {
      await inTime(sounds, Math.max(0, asked + SONG_WAIT - Date.now())).catch(() => null);
      await this.play(here);
    }
    if (here()) caller.walked();
    // A film came in between, or somebody switched the caller off.
    else if (caller.walking === round) caller.breakWalkOn();
  }

  // The band plays here, for as long as somebody `counts` on it.
  async play(counts) {
    const { config, volume } = this.caller;
    if (!counts() || desk.busy(desk.conductor)) return;
    desk.back(0);
    desk.play({ voice: [], sounds: birthdaySheet(0, config.call_sounds) }, null, volume);
    await this.rest(() => counts() && !desk.busy(desk.conductor));
    // Another card of the page has begun its music in the middle of it.
    if (counts() && desk.busy(desk.conductor)) desk.clear(1);
  }

  // The music of a skin is silent while the band plays, here or on a speaker.
  async rest(goesOn) {
    const song = { ended: false };
    desk.conductor?.hush(song);
    const until = Date.now() + SONG.lasts;
    while (goesOn() && Date.now() < until) await pause(BAND_LOOKS);
    song.ended = true;
  }

  // The same for a speaker, where each of them is a play of its own, see speaker.js. One that plays everything to its
  // end would let whoever throws wait for the band, so it gets only the words.
  async cue({ wish, song }) {
    const { caller } = this;
    const take = await inTime(wish.take, WISH_AFAR).catch(() => null);
    const told = await caller.wordsOf({ ...wish, take, told: Date.now() }, true).catch(() => null);
    if (callerVoice.sounded >= caller.landed) return {};
    const said = told ? caller.voiced(told) : { voice: [] };
    const { everything, stops, yields } = caller.told;
    const band = song && (!everything || stops || yields);
    const sounds = band && everything ? birthdaySheet(said.voice.length, caller.config.call_sounds) : [];
    const beside = (...when) => this.beside({ song: band, saying: told?.spoken && told.saying }, ...when);
    return { ...said, sounds, beside };
  }

  // The thumb for what the speaker says comes here, and the band as well where the speaker only calls.
  async beside({ song, saying }, delay, begins, said, counts) {
    const { caller } = this;
    await pause(delay + begins);
    if (saying && counts()) caller.offer({ ...saying, afar: true });
    await pause(Math.max(begins, ...said) - begins);
    if (!song || !counts()) return;
    if (caller.told.everything) await this.rest(counts);
    else if (caller.plays) {
      await this.play(counts);
      if (!counts()) desk.clear();
      callerVoice.show.clear();
    }
  }
}

// The words before the song, without the crowd, as it is the turn of the band.
const alone = (told) => ({ ...told, saying: { ...told.saying, crowd: null } });
