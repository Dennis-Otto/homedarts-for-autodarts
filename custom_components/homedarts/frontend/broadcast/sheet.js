/*
 * The report of the evening to read and to hear (broadcast.py): a dialog of its own shadow root over the card.
 */

import { PAPER_CSS } from "./css.js";
import { ReportPlayer } from "./player.js";
import { ReportShare } from "./share.js";

// How a part of the report (SECTIONS of sports.py) stands on the page: the first and the last one greet, and the expert is quoted.
const PLAIN = ["p", ""];
const PARTS = { open: ["p", ' class="aside"'], head: ["h3", ""], expert: ["blockquote", ""], close: ["p", ' class="aside"'] };

export class BroadcastSheet {
  constructor(card, tools) {
    Object.assign(this, { card, tools, told: null, error: false });
    this.player = new ReportPlayer(this);
    this.share = new ReportShare(this);
    this.host = document.createElement("div");
    this.host.className = "broadcast-host";
    const root = this.host.attachShadow({ mode: "open" });
    root.innerHTML = `<style>${tools.styles(tools.pageColours + PAPER_CSS)}</style><dialog aria-labelledby="broadcast-title"><div class="bar"></div><div class="page"></div></dialog>`;
    this.dialog = root.querySelector("dialog");
    root.addEventListener("click", (event) => this.tapped(event));
    this.dialog.addEventListener("close", () => this.end());
    this.stand();
    this.load();
  }

  words(key, values = {}) {
    return this.tools.fill(this.tools.translate(this.card._hass, key), values);
  }

  t(key) {
    return this.tools.escapeHtml(this.words(key));
  }

  // On the card, which has been built or was built anew.
  stand() {
    // A dialog that left the page is no longer modal, and still says that it is open.
    this.dialog.removeAttribute("open");
    this.card.shadowRoot.append(this.host);
    this.dialog.showModal();
    this.draw();
  }

  // The card has news. Building it anew takes the page away, unless the card has left it itself. With the next dart,
  // there is no report for now: it is the turn of the game.
  follow() {
    if (!this.tools.offers(this.card)) {
      this.player.stop(false);
      this.end();
    } else if (!this.host.isConnected) this.stand();
  }

  ask() {
    const { _hass: hass, _deviceId: device_id } = this.card;
    return hass.callWS({ type: "homedarts/broadcast", device_id, language: this.tools.language(hass), ...this.player.pack });
  }

  async load() {
    Object.assign(this, { told: null, error: false });
    this.draw();
    try {
      this.told = await this.ask();
    } catch {
      this.error = true;
    }
    this.draw();
  }

  // What there is to hear, without a change on the page where that is all that has changed.
  async refresh() {
    const told = await this.ask().catch(() => null);
    const ids = (all) => all && [all.report, ...all.earlier].map((one) => one?.id).join();
    const same = ids(told) === ids(this.told);
    if (told) this.told = told;
    if (same || !told) this.player.draw();
    else this.draw();
  }

  // The report of this name.
  report(id) {
    return [this.told.report, ...this.told.earlier].find((one) => one?.id === id);
  }

  day({ began }) {
    return this.tools.escapeHtml(this.tools.formatClock(this.card._hass, new Date(began)).day);
  }

  paper(report) {
    const { sections, language } = report;
    const parts = sections.map(({ part, text }) => {
      const [tag, more] = PARTS[part] ?? PLAIN;
      return `<${tag}${more}>${this.tools.escapeHtml(text)}</${tag}>`;
    });
    return `${this.player.html(report)}<article class="paper" lang="${language}">${parts.join("")}</article>`;
  }

  body() {
    if (this.error) return `<p class="error" role="alert">${this.t("broadcast_failed")}</p><button type="button" class="pill" data-do="load">${this.t("broadcast_again")}</button>`;
    if (!this.told) return `<p role="status">${this.t("broadcast_waits")}</p>`;
    const { report, earlier } = this.told;
    const before = earlier.map((one) => `<details><summary>${this.day(one)}</summary>${this.paper(one)}</details>`).join("");
    return (
      (report ? this.paper(report) : `<p>${this.t("broadcast_none")}</p>`) +
      (before && `<section class="earlier"><h3>${this.t("broadcast_earlier")}</h3>${before}</section>`) +
      `<p class="words">${this.t("broadcast_keeps")}</p>`
    );
  }

  draw() {
    const root = this.host.shadowRoot;
    const { report } = this.told ?? {};
    root.querySelector(".bar").innerHTML =
      `<h2 id="broadcast-title">${this.t("broadcast_title")}${report ? `<small>${this.day(report)}</small>` : ""}</h2>` +
      `<button type="button" class="round" data-do="close" aria-label="${this.t("broadcast_close")}">✕</button>`;
    root.querySelector(".page").innerHTML = this.body();
    if (this.told) this.player.draw();
  }

  tapped({ target }) {
    // A tap beside the page closes it.
    const { do: what, id } = target === this.dialog ? { do: "close" } : (target.closest("[data-do]")?.dataset ?? {});
    if (what === "close") this.dialog.close();
    if (what === "load") this.load();
    if (id) this.does(what, this.report(id));
  }

  // A tap on one of the buttons of a report.
  does(what, report) {
    const { player, share } = this;
    if (["listen", "read", "stop"].includes(what)) player.tapped(what, report);
    if (what === "ask") share.ask(report);
    if (what === "send") share.send(report);
    if (what === "leave") share.leave();
    player.draw();
    const root = this.host.shadowRoot;
    const at = { ask: "yes", send: "share", leave: "share" }[what];
    if (at) [...root.querySelectorAll(`[data-part="${at}"]`)].find((one) => one.dataset.id === report.id).focus();
  }

  end() {
    this.player.stop();
    this.host.remove();
    this.card._broadcast = null;
    this.card.shadowRoot.querySelector("[data-broadcast]")?.focus();
  }
}
