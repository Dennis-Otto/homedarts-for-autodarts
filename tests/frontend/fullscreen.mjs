// Stand-ins for what a browser offers around full screen, for the tests of the scoreboard there.
import assert from "node:assert/strict";

import { settle, window } from "./dom.mjs";

const { document } = window;

// A browser with popovers but without full screen, as an iPad that opens the page from its
// home screen: a popover lies above everything else on the page.
export function popovers(t) {
  const shown = new Set();
  const { prototype } = window.HTMLElement;
  prototype.showPopover = function showPopover() {
    shown.add(this);
  };
  prototype.hidePopover = function hidePopover() {
    assert.ok(this.isConnected, "a browser throws for a card that left the page");
    shown.delete(this);
  };
  t.after(() => {
    delete prototype.showPopover;
    delete prototype.hidePopover;
  });
  return shown;
}

// The screen wake lock of a browser in a secure context. Each request waits for an
// answer: grant() gives the lock, refuse() says no, as with the battery saver on.
export function wakeLock(t) {
  const asked = [];
  const locks = [];
  Object.defineProperty(window.navigator, "wakeLock", {
    configurable: true,
    value: {
      request(type) {
        return new Promise((resolve, reject) => asked.push({ type, resolve, reject }));
      },
    },
  });
  t.after(() => delete window.navigator.wakeLock);
  // Only a request without an answer gets one, as in a browser.
  const waiting = () => {
    const ask = asked.at(-1);
    assert.equal(ask.answered, undefined, "the card asked for a lock");
    ask.answered = true;
    return ask;
  };
  const lock = () => {
    const sentinel = {
      type: "screen",
      released: false,
      release() {
        sentinel.released = true;
        return Promise.resolve();
      },
    };
    locks.push(sentinel);
    return sentinel;
  };
  return {
    asked,
    locks,
    held: () => locks.filter((sentinel) => !sentinel.released).length,
    grant: async () => {
      waiting().resolve(lock());
      await settle();
    },
    refuse: async () => {
      waiting().reject(new window.DOMException("Battery saver", "NotAllowedError"));
      await settle();
    },
  };
}

// The page goes to the background and comes back, as when the tablet switches apps.
export function visibility(t) {
  let state = "visible";
  Object.defineProperty(document, "visibilityState", { configurable: true, get: () => state });
  t.after(() => delete document.visibilityState);
  return (next) => {
    state = next;
    document.dispatchEvent(new window.Event("visibilitychange"));
  };
}
