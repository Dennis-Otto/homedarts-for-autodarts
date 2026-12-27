/*
 * The sounds of the music, decoded, as many as fit: a part of eight bars takes twenty times the room of
 * its file, and an old tablet has none to spare. What nobody has asked for lately makes room for the others.
 */

// So many bytes of decoded music stay at once, on a device with enough memory and on any other.
const ROOMY = 64_000_000;
const NARROW = 16_000_000;
// There, music has one channel and this rate, a quarter of what it would take: from a small loudspeaker, nobody
// hears a difference.
const READ_RATE = 24_000;
// A browser that says nothing of its memory may have little of it.
const ENOUGH = 8;
// One that didn't come is asked for again after so long, in milliseconds.
const AGAIN = 60_000;

const sizeOf = ({ length = 0, numberOfChannels = 1 }) => length * numberOfChannels * 4;

// Both channels in one.
function together(buffer, context) {
  if (buffer.numberOfChannels !== 2) return buffer;
  const [left, right] = [buffer.getChannelData(0), buffer.getChannelData(1)];
  const one = context.createBuffer(1, buffer.length, buffer.sampleRate);
  const data = one.getChannelData(0);
  for (let place = 0; place < data.length; place += 1) data[place] = (left[place] + right[place]) / 2;
  return one;
}

export class Shelf {
  // `context()` is the audio of the page, and `failed(sound, error)` hears of a sound that can't be played.
  constructor({ context, failed, memory = window.navigator.deviceMemory }) {
    Object.assign(this, { context, failed, narrow: !(memory >= ENOUGH) });
    // What is decoded, the most recent last, what is on its way, and when to ask again for what didn't come.
    this.kept = new Map();
    this.coming = new Map();
    this.lacks = new Map();
  }

  // Whether nothing speaks against a sound.
  usable = (sound) => !(this.lacks.get(sound) > Date.now());

  // Whether it didn't come when it was asked for last.
  lacking(sound) {
    return this.lacks.has(sound);
  }

  // A sound that is here, or undefined: then it comes.
  get(sound) {
    const buffer = this.kept.get(sound);
    if (buffer) {
      this.kept.delete(sound);
      this.kept.set(sound, buffer);
    } else if (this.usable(sound)) this.bring(sound);
    return buffer;
  }

  // Returns the promise of its end, whatever comes of it. What comes after a clear() is for nobody.
  bring(sound) {
    const { coming } = this;
    if (!coming.has(sound)) {
      const brought = this.decode(sound)
        .then((buffer) => {
          this.lacks.delete(sound);
          if (this.coming !== coming) return;
          this.kept.set(sound, buffer);
          this.sweep();
        })
        .catch((error) => {
          this.lacks.set(sound, Date.now() + AGAIN);
          this.failed(sound, error);
        })
        .finally(() => coming.delete(sound));
      coming.set(sound, brought);
    }
    return coming.get(sound);
  }

  async decode(sound) {
    const context = this.context();
    const data = await sound();
    const Offline = window.OfflineAudioContext ?? window.webkitOfflineAudioContext;
    if (!this.narrow || !Offline) return context.decodeAudioData(data);
    return together(await new Offline(1, 1, READ_RATE).decodeAudioData(data), context);
  }

  // One after the other, so that whatever is needed at once waits for one of them at most.
  async ahead(sounds) {
    const mine = (this.wanted = sounds);
    for (const sound of sounds) {
      if (this.wanted !== mine) return;
      if (!this.kept.has(sound) && this.usable(sound)) await this.bring(sound);
    }
  }

  sweep() {
    let full = [...this.kept.values()].reduce((sum, buffer) => sum + sizeOf(buffer), 0) - (this.narrow ? NARROW : ROOMY);
    for (const [sound, buffer] of this.kept) {
      // The one that has just come stays in any case.
      if (full > 0 && this.kept.size > 1) {
        this.kept.delete(sound);
        full -= sizeOf(buffer);
      }
    }
  }

  clear() {
    this.wanted = null;
    this.coming = new Map();
    this.kept.clear();
  }
}
