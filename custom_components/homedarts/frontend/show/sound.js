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
// The same where nobody hears it any more, as it would only be over once somebody does again.
const BREAKS = 0.05;
// How often a sound that waits looks whether something can sound now, in milliseconds.
const HOLD = 400;
// So far ahead a loop is started, in seconds, as only then the browser keeps to the time exactly.
const LEAD = 0.02;
// The sounds that a page remembers to have played.
const KEPT_PLAYED = 50;
// How many bytes stay decoded of the sounds that nobody decoded ahead, such as the fanfare of a won match. A
// minute of sound takes 23 megabytes.
const KEPT_BYTES = 8_000_000;
// A film that is gone takes its sound with it, in every browser that can say so.
const weakly = (one) => (globalThis.WeakRef ? new globalThis.WeakRef(one) : { deref: () => one });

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
    // Those that were decoded ahead, and of the others what is still there, the one that sounded last at the end.
    this.hits = new WeakSet();
    this.others = [];
    // What is to be decoded once somebody wants to hear something.
    this.wanted = new Set();
    this.listening = null;
    this.look = () => {};
    // What goes round and round and can't sound yet, such as before the first tap.
    this.held = new Set();
    this.holding = null;
  }

  // Whether something can sound now.
  get ready() {
    const { unlocked, context } = this.card.callerAudio;
    return unlocked && context?.state === "running";
  }

  // Plays a sound: a function that brings its data, as the browser stores it, which is asked once,
  // or a buffer that is made already. `from()` is where to begin once it is there, so that the
  // sound of a film keeps up with its picture. `heard` tells whether it plays: false where the
  // browser can't read it, null where nobody wants it now. One with `loop` goes on until stop(): it
  // begins once something can sound, and again after somebody switched the sound off and on.
  // Of its volume, a `share` is heard.
  // Where nobody sees the page, or `lost()` says that Home Assistant is out of reach, it rests too.
  play(sound, { board, key, owner, loop = false, volume = 1, share = 1, from = () => 0, lost = () => false }) {
    const rests = () => loop && (document.visibilityState === "hidden" || lost());
    const played = { ended: false, source: null, gain: null, loop, loud: volume * share, rests };
    played.begin = async () => {
      const heard = await this.begin(sound, played, { once: `${board} ${key}`, owner, from }).catch(() => false);
      if (!heard && !this.held.has(played)) played.ended = true;
      return heard;
    };
    played.stop = () => this.stop(played);
    played.volume = (value, seconds = FADE_OUT) => this.fade(played, value * share, seconds);
    played.heard = played.begin();
    return played;
  }

  async begin(sound, played, { once, owner, from }) {
    if (!this.ready || played.rests()) return this.hold(played);
    if ((this.played.get(once) ?? owner) !== owner) return null;
    this.played.set(once, owner);
    if (this.played.size > KEPT_PLAYED) this.played.delete([...this.played.keys()][0]);
    const { context } = this.card.callerAudio;
    const buffer = typeof sound === "function" ? await this.decode(sound, context) : sound;
    if (typeof sound === "function" && !this.hits.has(sound)) this.spare(sound, buffer, played.loop);
    if (played.ended) return null;
    if (!this.ready) return this.hold(played);
    let at = from();
    if (at >= buffer.duration) return null;
    let when = 0;
    if (played.loop) {
      when = context.currentTime + LEAD;
      // Loops of the same length run in step, as the layers of a piece of music: a later one comes
      // in where the first one is by then. That one begins at its beginning, as a heart has to beat
      // with the picture.
      const first = [...this.playing].find((one) => one.loop && Math.abs(one.long - buffer.duration) < 0.001);
      if (first) at = (when - first.began) % buffer.duration;
      Object.assign(played, { long: buffer.duration, began: when - at });
    }
    if (!this.bus) {
      this.bus = context.createGain();
      this.bus.connect(context.destination);
    }
    const [source, gain] = [context.createBufferSource(), context.createGain()];
    Object.assign(source, { buffer, loop: played.loop });
    gain.gain.value = played.loud;
    source.connect(gain).connect(this.bus);
    Object.assign(played, { source, gain, once });
    source.onended = () => {
      gain.disconnect();
      // A sound that was silenced may play once more by now.
      if (played.source !== source) return;
      played.ended = true;
      this.forget(played);
    };
    this.playing.add(played);
    this.listen();
    source.start(when, at);
    this.awake();
    return true;
  }

  // Decodes a sound before anybody needs it: the hit of a dart that is decoded only when it sounds
  // comes late. Decoded, the sounds of a skin take twenty times the room of their files, so where the
  // sound is off, they wait until it is on.
  ahead(sound) {
    this.hits.add(sound);
    this.wanted.add(sound);
    this.awake();
  }

  // One after the other, so that a sound that is needed at once waits for one of them at most.
  async awake() {
    const { unlocked, context } = this.card.callerAudio;
    if (!unlocked || !context || this.waking) return;
    this.waking = true;
    for (const sound of this.wanted) {
      this.wanted.delete(sound);
      await this.decode(sound, context).catch(() => {});
    }
    this.waking = false;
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

  // Lets those go that are too much, the one that sounded last stays the longest. What plays has its sound anyway, so
  // a loop goes at once: the next leg decodes it again.
  spare(sound, { length, numberOfChannels }, loop) {
    const others = this.others.filter(({ one }) => ![sound, undefined].includes(one.deref()));
    others.push({ one: weakly(sound), bytes: loop ? Infinity : length * numberOfChannels * 4 });
    let room = KEPT_BYTES;
    this.others = others.reduceRight((stay, other) => {
      if (other.bytes <= room) {
        room -= other.bytes;
        return [other, ...stay];
      }
      this.decoded.delete(other.one.deref());
      return stay;
    }, []);
  }

  // Keeps what goes round and round for later; anything else has missed its moment.
  hold(played) {
    if (!played.loop) return null;
    this.held.add(played);
    this.holding ??= setInterval(() => {
      const held = this.ready ? [...this.held].filter((one) => !one.rests()) : [];
      for (const one of held) this.held.delete(one);
      if (!this.held.size) {
        clearInterval(this.holding);
        this.holding = null;
      }
      for (const one of held) one.begin();
    }, HOLD);
    return null;
  }

  // How loud a sound is from now on, within so many seconds; also before it begins.
  fade(played, value, seconds) {
    played.loud = Math.max(0, value);
    if (played.source) played.gain.gain.setTargetAtTime(played.loud, this.card.callerAudio.context.currentTime, seconds / 3);
  }

  // A card that is gone, or built anew, has no sound any more that others would have to leave to it.
  release(owner) {
    for (const [once, who] of this.played) if (who === owner) this.played.delete(once);
  }

  stop(played) {
    if (played.ended) return;
    played.ended = true;
    this.held.delete(played);
    this.silence(played);
  }

  silence(played, seconds = FADE_OUT) {
    const { source, gain, once } = played;
    if (!source) return;
    played.source = null;
    // Another moment may play the same sound again, as a heart beats before every match dart.
    this.played.delete(once);
    const now = this.card.callerAudio.context.currentTime;
    gain.gain.setTargetAtTime(0, now, seconds / 3);
    source.stop(now + seconds);
    this.forget(played);
  }

  // The last sound takes the ear for the caller with it.
  forget(played) {
    this.playing.delete(played);
    if (this.playing.size) return;
    clearInterval(this.listening);
    this.listening = null;
    this.look = () => {};
  }

  // Somebody sees the page again, or nobody any more: a tablet that is locked may stop it before the next look, and what
  // goes round would do so for good.
  seen() {
    this.look();
  }

  // Follows the caller only while something plays. The system can stop the audio as well, such as for a call: what
  // goes round begins anew after that.
  listen() {
    if (this.listening !== null) return;
    let speaks = null;
    const look = () => {
      const { callerAudio, callerVoice } = this.card;
      const { unlocked } = callerAudio;
      for (const played of [...this.playing]) {
        const { loop } = played;
        if (loop ? this.ready && !played.rests() : unlocked) continue;
        if (!loop) this.stop(played);
        else {
          this.silence(played, this.ready && document.visibilityState !== "hidden" ? FADE_OUT : BREAKS);
          this.hold(played);
        }
      }
      if (!unlocked) return;
      const now = Boolean(callerVoice.playing) || window.speechSynthesis?.speaking === true;
      if (now === speaks) return;
      speaks = now;
      this.bus.gain.setTargetAtTime(now ? QUIET : 1, callerAudio.context.currentTime, now ? 0.06 : 0.25);
    };
    this.look = look;
    this.listening = setInterval(look, LISTEN);
    look();
  }
}
