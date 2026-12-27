// What a browser has for the show of the scoreboard and happy-dom lacks: films that play when
// a test says so, the audio of the page and the top layer.
import { window } from "./dom.mjs";

const { HTMLElement, HTMLImageElement, HTMLVideoElement } = window;

// Every film and picture that was asked for, the last one last.
export const asked = [];
// An error is what the browser can't read, unless its `code` says that it didn't get it.
export function say(element, event, code = 4) {
  if (event === "error") Object.defineProperty(element, "error", { configurable: true, value: { code } });
  element.dispatchEvent(new window.Event(event));
}

// `plays(video)` is what play() of a film says: nothing for a film that plays, or its fault.
export function browser(t, { plays = () => {}, popover = true } = {}) {
  asked.length = 0;
  const restore = [];
  const put = (target, name, descriptor) => {
    const before = Object.getOwnPropertyDescriptor(target, name);
    Object.defineProperty(target, name, { configurable: true, ...descriptor });
    restore.push(() => (before ? Object.defineProperty(target, name, before) : delete target[name]));
  };
  put(HTMLVideoElement.prototype, "play", {
    value() {
      const fault = plays(this);
      return fault ? Promise.reject(fault) : Promise.resolve();
    },
  });
  put(HTMLVideoElement.prototype, "load", {
    value() {
      this.loaded = (this.loaded ?? 0) + 1;
    },
  });
  // Neither loads anything by itself.
  for (const { prototype } of [HTMLVideoElement, HTMLImageElement]) {
    put(prototype, "src", {
      get() {
        return this.getAttribute("src") ?? "";
      },
      set(value) {
        this.setAttribute("src", value);
        asked.push(this);
      },
    });
  }
  if (popover) {
    put(HTMLElement.prototype, "showPopover", {
      value() {
        this.top = true;
      },
    });
    put(HTMLElement.prototype, "hidePopover", {
      value() {
        this.top = false;
      },
    });
  }
  t.after(() => restore.reverse().forEach((back) => back()));
}

// The audio of a page: what plays, with where it began and how loud it is.
export class Audio {
  constructor() {
    this.state = "running";
    this.currentTime = 10;
    this.destination = {};
    this.played = [];
    // How long the sounds are, or a fault.
    this.long = 5;
  }

  async decodeAudioData(data) {
    if (this.long instanceof Error) throw this.long;
    return { duration: this.long, length: this.long * 48000, numberOfChannels: 2, data };
  }

  createBuffer(channels, length, rate) {
    const data = new Float32Array(length);
    return { duration: length / rate, getChannelData: () => data };
  }

  createGain() {
    const made = {
      gain: {
        value: 1,
        setTargetAtTime(value) {
          this.value = value;
        },
      },
      connect: (to) => to,
      disconnect() {},
    };
    this.bus ??= made;
    return made;
  }

  createBufferSource() {
    const source = {
      connect: (to) => to,
      start: (when, from) => this.played.push({ source, when, from, loop: source.loop, data: source.buffer.data }),
      stop: () => (source.stopped = true),
    };
    return source;
  }

  resume() {}
}

export function visible(t, state) {
  Object.defineProperty(window.document, "visibilityState", { configurable: true, value: state });
  t.after(() => delete window.document.visibilityState);
}

// Lets the promises settle that wait for one another.
export async function settled(rounds = 6) {
  for (let round = 0; round < rounds; round += 1) await new Promise((resolve) => setImmediate(resolve));
}
