/*
 * The sounds of the big moments: through the one audio context of the page, which the tap on
 * the caller's button unlocks, so nothing sounds before it and nothing after the next tap on
 * it. While the caller speaks, they get quiet. Two scoreboards of a board play each once.
 */

// How loud they are below the caller's voice.
const QUIET = 0.2;
// How often a playing sound looks whether the caller speaks, in milliseconds.
const LISTEN = 120;
const FADE_OUT = 0.3;
// The sounds that a page remembers to have played.
const KEPT_PLAYED = 50;

export class Sounds {
  // `card` is what the cards have of the caller: callerAudio and callerVoice.
  constructor(card) {
    this.card = card;
    this.bus = null;
    this.playing = new Set();
    // Which card played a sound of a moment first: the others stay silent.
    this.played = new Map();
    // What is decoded already, by the function that brings it: a hit has to come with its picture.
    this.decoded = new WeakMap();
    this.listening = null;
  }

  // Whether something can sound now.
  get ready() {
    const { unlocked, context } = this.card.callerAudio;
    return unlocked && context?.state === "running";
  }

  // Plays a sound: a function that brings its data, as the browser stores it, which is asked once,
  // or a buffer that is made already. `from()` is where to begin once it is there, so that the sound of a film
  // keeps up with its picture. `heard` tells whether it plays: false where the browser can't
  // read it, null where nobody wants it.
  play(sound, { board, key, owner, loop = false, volume = 1, from = () => 0 }) {
    const played = { ended: false, source: null };
    played.stop = () => this.stop(played);
    played.heard = this.begin(sound, played, { once: `${board} ${key}`, owner, loop, volume, from }).catch(() => false);
    return played;
  }

  async begin(sound, played, { once, owner, loop, volume, from }) {
    if (!this.ready) return null;
    if ((this.played.get(once) ?? owner) !== owner) return null;
    this.played.set(once, owner);
    if (this.played.size > KEPT_PLAYED) this.played.delete([...this.played.keys()][0]);
    const { context } = this.card.callerAudio;
    const buffer = typeof sound === "function" ? await this.decode(sound, context) : sound;
    if (played.ended || !this.ready) return null;
    const at = from();
    if (at >= buffer.duration) return null;
    if (!this.bus) {
      this.bus = context.createGain();
      this.bus.connect(context.destination);
    }
    const [source, gain] = [context.createBufferSource(), context.createGain()];
    Object.assign(source, { buffer, loop });
    gain.gain.value = volume;
    source.connect(gain).connect(this.bus);
    Object.assign(played, { source, gain, once });
    source.onended = () => {
      played.ended = true;
      gain.disconnect();
      this.forget(played);
    };
    this.playing.add(played);
    this.listen();
    source.start(0, at);
    return true;
  }

  // Decodes a sound before anybody needs it, also before the tap that unlocks the audio of the page:
  // the hit of a dart that is decoded only when it sounds comes late.
  ahead(sound) {
    const context = this.card.callerAudio.context ?? (window.OfflineAudioContext && new window.OfflineAudioContext(1, 1, 48000));
    if (context) this.decode(sound, context).catch(() => {});
  }

  decode(sound, context) {
    if (!this.decoded.has(sound)) {
      const coming = (async () => context.decodeAudioData(await sound()))();
      this.decoded.set(sound, coming);
      // One that didn't come is asked for again.
      coming.catch(() => this.decoded.delete(sound));
    }
    return this.decoded.get(sound);
  }

  stop(played) {
    if (played.ended) return;
    played.ended = true;
    if (!played.source) return;
    // Another moment may play the same sound again, as a heart beats before every match dart.
    this.played.delete(played.once);
    const now = this.card.callerAudio.context.currentTime;
    played.gain.gain.setTargetAtTime(0, now, FADE_OUT / 3);
    played.source.stop(now + FADE_OUT);
    this.forget(played);
  }

  // The last sound takes the ear for the caller with it.
  forget(played) {
    this.playing.delete(played);
    if (this.playing.size) return;
    clearInterval(this.listening);
    this.listening = null;
  }

  // Follows the caller only while something plays.
  listen() {
    if (this.listening !== null) return;
    let speaks = null;
    const look = () => {
      const { callerAudio, callerVoice } = this.card;
      if (!callerAudio.unlocked) {
        for (const played of [...this.playing]) this.stop(played);
        return;
      }
      const now = Boolean(callerVoice.playing) || window.speechSynthesis?.speaking === true;
      if (now === speaks) return;
      speaks = now;
      this.bus.gain.setTargetAtTime(now ? QUIET : 1, callerAudio.context.currentTime, now ? 0.06 : 0.25);
    };
    this.listening = setInterval(look, LISTEN);
    look();
  }
}
