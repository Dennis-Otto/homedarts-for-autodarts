/*
 * A screen of the playground: a frame of the size of a TV, a tablet or a phone, in which the
 * stage runs (stage.html), and the line to it. The frame shares nothing with the page, so a
 * skin can neither read what is on it nor take it along when it hangs.
 */

import { SIZES } from "./check.js";
import { line } from "./wire.js";

// A stage that says nothing for so long doesn't come back by itself.
const SILENT = 4000;

export class Screen {
  // `opened` hears that the stage is there, `hear` what it says, and `hung` that it stands still.
  constructor(window, { opened, hear, hung }) {
    const { document } = window;
    Object.assign(this, { window, opened, hear, hung });
    this.frame = document.createElement("iframe");
    // The full-screen button of the card shows the skin on the whole screen.
    this.frame.allow = "fullscreen";
    this.box = document.createElement("div");
    this.box.className = "screen";
    this.box.append(this.frame);
    this.wire = null;
    this.asked = null;
    this.greet = ({ source, data }) => {
      if (source !== this.frame.contentWindow || data !== "ready") return;
      const { port1, port2 } = new window.MessageChannel();
      source.postMessage("port", "*", [port2]);
      this.wire = line(port1, {}, (_, message) => this.hear(message));
      this.opened(this);
    };
    window.addEventListener("message", this.greet);
  }

  // Loads the stage, or loads it anew. A server that lets no other origin load its files, such
  // as the one of mkdocs serve, gets a stage that belongs to the page.
  load(apart) {
    this.wire = this.asked = null;
    this.frame.setAttribute("sandbox", apart ? "allow-scripts" : "allow-scripts allow-same-origin");
    this.frame.src = "stage.html";
  }

  // Nothing while the stage is still loading: it gets everything once it is there.
  async ask(name, value) {
    return this.wire?.ask(name, value);
  }

  show(view) {
    return this.ask("show", { ...view, full: SIZES[this.size].full });
  }

  // The frame has the size of the screen, and the page shows it as large as there is room.
  resize(size, width, height) {
    const real = SIZES[size];
    const scale = Math.min(1, width / real.width, height / real.height);
    this.size = this.box.dataset.size = size;
    Object.assign(this.frame.style, { width: `${real.width}px`, height: `${real.height}px`, transform: `scale(${scale})` });
    Object.assign(this.box.style, { width: `${real.width * scale}px`, height: `${real.height * scale}px` });
  }

  // Asks whether the stage is alive: one that doesn't answer hangs in the code of the skin.
  async watch() {
    if (!this.wire || this.window.document.hidden) this.asked = null;
    else if (this.asked === null) {
      const { wire } = this;
      this.asked = Date.now();
      await wire.ask("alive");
      if (this.wire === wire) this.asked = null;
    } else if (Date.now() - this.asked >= SILENT) this.hung(this);
  }

  close() {
    this.window.removeEventListener("message", this.greet);
    this.box.remove();
  }
}
