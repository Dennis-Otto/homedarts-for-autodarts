// The microphone of a browser, for the tests of what somebody speaks themselves.
import assert from "node:assert/strict";

import { window } from "./dom.mjs";

const { document } = window;

// A microphone that hears what a test says: a tone between two silences, or between the `hiss` of a room,
// in the left ear alone. One `fails` where the browser can't record, as it is made or as it starts.
export function microphone({ loud = 0.5, hiss = 0, refuse = false, fails = null } = {}) {
  const mic = { stopped: 0, recorder: null };
  const stream = { getTracks: () => [{ stop: () => (mic.stopped += 1) }] };
  Object.defineProperty(navigator, "mediaDevices", {
    configurable: true,
    value: {
      getUserMedia: async () => {
        await mic.asks;
        if (refuse) throw new Error("NotAllowedError");
        return stream;
      },
    },
  });
  window.isSecureContext = true;
  window.MediaRecorder = class {
    state = "inactive";
    constructor() {
      if (fails === "made") throw new Error("NotSupportedError");
      mic.recorder = this;
    }
    start() {
      if (fails === "started") throw new Error("NotSupportedError");
      this.state = "recording";
    }
    stop() {
      assert.equal(this.state, "recording");
      this.state = "inactive";
      this.ondataavailable({ data: new Blob(["webm"]) });
      this.onstop();
    }
  };
  const says = (index) => (index > 7200 && index < 19200 ? loud * Math.sin(index / 8) : 0);
  const samples = Float32Array.from({ length: 28800 }, (_, index) => says(index) + hiss * Math.sin(index * index));
  window.OfflineAudioContext = class {
    constructor(channels, length, rate) {
      this.sampleRate = rate;
    }
    // A browser makes the rate of the context of whatever it reads.
    async decodeAudioData() {
      const { sampleRate } = this;
      const { length } = samples;
      return { sampleRate, length, numberOfChannels: 2, getChannelData: (ear) => (ear ? new Float32Array(length) : samples) };
    }
  };
  return mic;
}

// Whether somebody looks at the page, or at another one.
export function look(state) {
  Object.defineProperty(document, "visibilityState", { configurable: true, value: state });
  document.dispatchEvent(new window.Event("visibilitychange"));
}

export function noMicrophone() {
  look("visible");
  delete navigator.mediaDevices;
  for (const name of ["MediaRecorder", "OfflineAudioContext", "isSecureContext"]) delete window[name];
}
