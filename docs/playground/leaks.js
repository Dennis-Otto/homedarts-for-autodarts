/*
 * What a skin leaves behind on a page once its scoreboard is gone: timers, listeners and
 * animations of its own that go on. The scene has gone then, so nobody sees them; a tablet on
 * the wall gets slower from day to day.
 */

// Watches a window for what the files at these addresses start and don't end.
export class Leaks {
  constructor(window, isMine) {
    this.isMine = isMine;
    this.timers = new Map();
    this.listeners = [];
    this.frames = new Set();
    const { setInterval, clearInterval, requestAnimationFrame, cancelAnimationFrame } = window;
    window.setInterval = (...asked) => {
      const id = setInterval.apply(window, asked);
      if (this.mine()) this.timers.set(id, true);
      return id;
    };
    window.clearInterval = (id) => {
      this.timers.delete(id);
      clearInterval.call(window, id);
    };
    window.requestAnimationFrame = (draw) => {
      const mine = this.mine();
      const id = requestAnimationFrame.call(window, (time) => {
        this.frames.delete(id);
        draw(time);
      });
      if (mine) this.frames.add(id);
      return id;
    };
    window.cancelAnimationFrame = (id) => {
      this.frames.delete(id);
      cancelAnimationFrame.call(window, id);
    };
    for (const target of [window, window.document]) this.watch(target);
  }

  watch(target) {
    const { addEventListener, removeEventListener } = target;
    const same = (type, listener) => (one) => one.target === target && one.type === type && one.listener === listener;
    target.addEventListener = (type, listener, options) => {
      if (this.mine()) this.listeners.push({ target, type, listener, signal: options?.signal, once: options?.once });
      addEventListener.call(target, type, listener, options);
    };
    target.removeEventListener = (type, listener, options) => {
      const at = this.listeners.findIndex(same(type, listener));
      if (at !== -1) this.listeners.splice(at, 1);
      removeEventListener.call(target, type, listener, options);
    };
  }

  // Whether a file of the skin asks: its address is in the stack.
  mine() {
    return this.isMine(new Error().stack);
  }

  // What is still there.
  left() {
    const listeners = this.listeners.filter(({ signal, once }) => !signal?.aborted && !once);
    return [
      ...(this.timers.size ? ["setInterval"] : []),
      ...(this.frames.size ? ["requestAnimationFrame"] : []),
      ...new Set(listeners.map(({ type }) => `addEventListener("${type}")`)),
    ];
  }

  forget() {
    this.timers.clear();
    this.frames.clear();
    this.listeners = [];
  }
}
