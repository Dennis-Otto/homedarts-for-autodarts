/*
 * The whole sentences with the names of those who play often, which a recorded voice says ahead of
 * time, in the settings of the caller: for whom, how many, and what they cost, see voice_ahead.py.
 * Voice-picker.js shows it below the voice.
 */

import { escapeHtml, language } from "./texts.js";

// How many sentences somebody can have, the least first, which is the first choice, and none.
const AMOUNTS = ["often", "most", "nearly_all"];
const NO_MORE = "none";

export class VoiceSentences {
  // `host` is the element of the settings, which has the words, Home Assistant and the packs.
  constructor(host) {
    this.host = host;
    // The pack that shows them, what Home Assistant offers for it, and what is chosen here.
    this.pack = null;
    this.offer = null;
    this.much = null;
    this.names = new Set();
    // The pack that has just got a yes, and whether its voice is over, and how far the sentences
    // are that come right now.
    this.saved = null;
    this.now = null;
  }

  heard(now) {
    if (!now && !this.now) return;
    const ended = this.now && !now;
    this.now = now;
    if (ended) this.host._loadPacks();
    else this.host._draw();
  }

  async toggle(pack) {
    this.pack = this.pack === pack ? null : pack;
    this.offer = null;
    this.saved = null;
    this.host._error = "";
    this.host._draw();
    if (!this.pack) return;
    const offer = await this._ask(pack);
    // Somebody may have opened another one meanwhile.
    if (this.pack !== pack) return;
    if (!offer) this.pack = null;
    this.offer = offer;
    // Of a voice that is over, all that is there costs nothing.
    this.much = offer?.much ?? (offer?.ended ? AMOUNTS[AMOUNTS.length - 1] : AMOUNTS[0]);
    this.names = new Set(offer?.players.filter(({ chosen }) => chosen).map(({ name }) => name));
    this.host._draw();
  }

  _ask(pack) {
    return this.host._ask({ type: "homedarts/voice_ahead", language: language(this.host._hass), pack }, null);
  }

  choose({ much, player }, checked) {
    if (much) this.much = much;
    else if (checked) this.names.add(player);
    else this.names.delete(player);
  }

  async keep() {
    const { pack } = this;
    const none = this.much === NO_MORE || !this.names.size;
    // With the price that stands here: nobody pays more than that.
    const characters = none ? 0 : this._count(this.much);
    const said = { much: none ? null : this.much, players: none ? [] : [...this.names], characters };
    const message = { type: "homedarts/save_voice_ahead", language: language(this.host._hass), pack, ...said };
    this.host._error = "";
    if ((await this.host._ask(message, "refused")) !== "refused") {
      this.pack = null;
      this.saved = none ? null : { pack, ended: this.offer.ended };
    } else {
      // It may cost more by now. The new price is there at once, and what is chosen stays.
      const offer = await this._ask(pack);
      if (this.pack === pack) this.offer = offer ?? this.offer;
    }
    await this.host._loadPacks();
  }

  // What the chosen players still cost with so many sentences.
  _count(much) {
    const chosen = this.offer.players.filter(({ name }) => this.names.has(name));
    return chosen.reduce((sum, { characters }) => sum + characters[much], 0);
  }

  // How many a pack has, for its row, and why the others wait for another yes.
  words({ pack, ahead }) {
    const { done, total, dearer, failed } = this.now?.pack === pack ? this.now : (ahead ?? {});
    const words = total ? [this.host._t("voice_sentences_there", { done, total })] : [];
    if (dearer) words.push(this.host._t("voice_sentences_dearer"));
    else if (failed) words.push(this.host._t("voice_sentences_failed", { count: failed }));
    return words;
  }

  button({ pack }) {
    const { host } = this;
    const own = escapeHtml(pack);
    return `<button type="button" data-do="_sentences" data-act="toggle" data-pack="${own}" data-focus="sentences of ${own}" aria-expanded="${this.pack === pack}"
      aria-label="${escapeHtml(host._t("voice_sentences_of", { name: pack }))}">${escapeHtml(host._t("voice_sentences"))}</button>`;
  }

  html({ pack, budget, ahead }) {
    const t = (key, values) => escapeHtml(this.host._t(key, values));
    if (this.saved?.pack === pack) return `<p role="status">${t(this.saved.ended ? "voice_sentences_used" : "voice_sentences_saved")}</p>`;
    if (this.pack !== pack || !this.offer) return "";
    const { players, own: spoken, ended } = this.offer;
    const mine = spoken.length ? `<p>${t("voice_sentences_own", { names: spoken.join(", ") })}</p>` : "";
    const hint = `<p>${t("voice_sentences_hint")}</p>`;
    if (!players.length && mine) return `<div class="box">${hint}${mine}</div>`;
    if (!players.length) return `<div class="box">${hint}<p>${t("voice_sentences_nobody")}</p></div>`;
    if (!ended && budget?.limit === null) return `<div class="box">${hint}<p role="status">${t("voice_sentences_limit")}</p></div>`;
    const people = players.map(({ name }) => {
      const own = escapeHtml(name);
      return `<label><input type="checkbox" data-player="${own}" data-focus="sentences for ${own}"${this.names.has(name) ? " checked" : ""}>${own}</label>`;
    });
    const who = `<fieldset class="feeling"><legend>${t("voice_sentences_who")}</legend><div class="chips answers">${people.join("")}</div></fieldset>${mine}`;
    const button = (words) => `<button type="button" class="main" data-do="_sentences" data-act="keep" data-focus="keep sentences"${this._empty() ? " disabled" : ""}>${t(words)}</button>`;
    // Nothing more comes, and whoever has said no to them by mistake has them back.
    if (ended) return `<div class="box"><p>${t("voice_sentences_ended")}</p>${who}${button("voice_sentences_use")}</div>`;
    // Whoever has none needs no way to have none.
    const choices = [...AMOUNTS, ...(this.offer.much ? [NO_MORE] : [])].map((much) => this._choice(much, budget, t));
    const again = t("voice_sentences_again", { button: this.host._t("voice_sentences_keep") });
    const failed = ahead?.failed ? `${t("voice_sentences_failed", { count: ahead.failed })}. ${again}` : "";
    const waits = this.offer.dearer ? `${t("voice_sentences_dearer")}.` : failed;
    return `<div class="box">${hint}${waits && `<p role="status">${waits}</p>`}
      ${who}
      <fieldset class="much"><legend>${t("voice_sentences_much")}</legend>${choices.join("")}</fieldset>
      ${budget ? this._costs(budget, t) : ""}
      ${button(this.much === NO_MORE ? "voice_sentences_stop" : "voice_sentences_keep")}</div>`;
  }

  // Without anybody there is nothing to say yes to, unless somebody had.
  _empty() {
    return !this.names.size && !this.offer.much;
  }

  _choice(much, budget, t) {
    const words = [t(`voice_sentences_${much}_hint`, { count: this.offer.sentences[much] })];
    if (much !== NO_MORE && this.names.size) {
      const count = this._count(much);
      if (!count) words.push(t("voice_sentences_ready"));
      else if (budget) words.push(`<b>${t(this.offer.costs.sure ? "voice_sentences_count" : "voice_sentences_count_least", this.host._numbers({ count }))}</b>`);
    }
    return `<label><input type="radio" name="much" data-much="${much}" data-focus="sentences ${much}"${this.much === much ? " checked" : ""}>
      <span>${t(`voice_sentences_${much}`)}<small>${words.join(" ")}</small></span></label>`;
  }

  // What of them comes when, what goes before them in the limit, and that each is paid once.
  _costs(budget, t) {
    const { missing, characters, guests, sure, until } = this.offer.costs;
    const count = this.much === NO_MORE ? 0 : this._count(this.much);
    const room = count ? this._room(count, budget) : null;
    const ends = until ? t("voice_sentences_until", { date: this.host._day(until) }) : null;
    const button = this.host._t("voice_complete", { count: missing });
    const words = [
      count && [ends, room].filter(Boolean).join(" "),
      count && !sure && t("voice_sentences_unsure"),
      count && missing && t("voice_sentences_first", { ...this.host._numbers({ count: missing, characters }), button }),
      room && t("voice_sentences_guests", this.host._numbers({ count: guests })),
      t("voice_sentences_once"),
    ];
    return words
      .filter(Boolean)
      .map((one) => `<p>${one}</p>`)
      .join("");
  }

  // Where not all of it fits into this month: how much does, and what becomes of the rest.
  _room(count, budget) {
    const { missing, characters, guests, until, months, left, monthly: gets } = this.offer.costs;
    const say = (key, fits = 0) => escapeHtml(this.host._t(key, this.host._numbers({ count: fits })));
    const keeps = characters + guests;
    const now = this.host._fits(count, budget, { left }, keeps);
    if (now === null) return null;
    // So much more fits into every month that begins before the voice ends. A higher limit helps
    // only where the credits have room for more.
    const month = (most) => Math.max(0, most - keeps);
    const monthly = month(Math.min(budget.limit, gets ?? Infinity));
    const all = now + months * monthly;
    if (until && all < count) {
      if (gets !== null && month(left) + months * month(gets) <= all) return say("voice_sentences_ends_credits", all);
      return all ? say("voice_sentences_ends", all) : say("voice_sentences_ends_none");
    }
    if (monthly) return say("voice_sentences_later", now);
    if (gets !== null && !month(gets)) return say("voice_sentences_never_credits");
    return missing && budget.limit > guests ? say("voice_sentences_never") : say("voice_sentences_small");
  }
}
