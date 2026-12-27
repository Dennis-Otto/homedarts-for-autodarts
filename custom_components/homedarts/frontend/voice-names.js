/*
 * The names that the recorded voices know ahead of time, and how they say a name, in the
 * settings of the caller: people who will come sooner or later, nicknames, and a spelling for
 * whoever a voice calls by the wrong name. Below them stand the players and the room of the board,
 * whose names come by themselves, each with the way to get rid of it. Voice-picker.js shows it
 * below the voices.
 */

import { LOBBY_LIMITS } from "./entities.js";
import { profileNames } from "./players.js";
import { sign } from "./signs.js";
import { escapeHtml, refusalWords } from "./texts.js";

const keyOf = (name) => name.trim().toLowerCase();
// What the question about a player is kept by: no pack has a slash in its name.
const playerKey = (name) => `player/${name}`;
// Names as somebody types them: one per line, or with commas in between, each once.
function typed(text) {
  const names = text.split(/[\n,;]+/).map((name) => name.trim().slice(0, LOBBY_LIMITS.name).trim());
  return [...new Map(names.filter(Boolean).map((name) => [keyOf(name), name])).values()];
}

export class VoiceNames {
  // `host` is the element of the settings, which has the words, Home Assistant and the samples.
  constructor(host) {
    this.host = host;
    this.opened = false;
    // The list once Home Assistant told it, who plays and is known anyway, with the boards that
    // can delete them, the boards that can't, as they aren't loaded, and the rooms, with
    // whether the caller greets them.
    this.names = null;
    this.players = [];
    this.deletes = {};
    this.away = [];
    this.rooms = [];
    // What is told of the last change, and what of it went wrong.
    this.saved = "";
    this.failed = "";
    // Why the player of the open question can't go, and whether one is just being deleted.
    this.refused = "";
    this.deleting = false;
  }

  async toggle() {
    this.opened = !this.opened;
    this._tell();
    this.host._asks = null;
    this.host._draw();
    if (this.opened) await this._read();
  }

  _tell(saved = "", failed = "") {
    Object.assign(this, { saved, failed });
  }

  // Without an answer, the list stays as it was.
  async _read() {
    const { players, deletes, away, rooms } = this;
    this._take(await this.host._ask({ type: "homedarts/voice_names" }, { names: this.names ?? [], players, deletes, away, rooms }));
  }

  // After an update, the page may be newer than Home Assistant until that has started anew.
  _take({ names, players, deletes = {}, away = [], rooms = [] }) {
    Object.assign(this, { names, players, deletes, away, rooms });
    this.host._draw();
  }

  async _change(message) {
    const { host } = this;
    host._error = "";
    const answer = await host._ask(message, null);
    this._tell(answer ? host._t(answer.learns ? "voice_names_saved" : "voice_names_kept") : "");
    this._take(answer ?? this);
  }

  _save(names) {
    const kept = names.map(({ name, spoken, ahead }) => ({ name, spoken, ahead }));
    return this._change({ type: "homedarts/save_voice_names", names: kept });
  }

  // The room of a board, which the caller greets or leaves out.
  greet(room, greeted) {
    return this._change({ type: "homedarts/greet_room", room, greeted });
  }

  // Deleting a player takes much more along than a name, so it asks first, below the name.
  ask(name) {
    const { host } = this;
    if (host._asks === playerKey(name)) {
      host._keep({ back: `drop ${name}` });
      return;
    }
    host._error = "";
    this._tell();
    this.refused = "";
    host._askAbout(playerKey(name));
    host._focusOn("no");
  }

  // On every board that has the player. One that refuses, as during a tournament, says why in the
  // question, which stays open then, and the others go on. Somebody may close the question before
  // the boards have answered, and ask about another player: that question is none of theirs.
  async remove(name) {
    const { host } = this;
    const at = this._deletable().indexOf(name);
    this.refused = "";
    this.deleting = true;
    host._draw();
    const done = [];
    const refused = [];
    for (const { config_entry_id, board } of this.deletes[name]) {
      const action = { domain: "homedarts", service: "delete_player", service_data: { name, config_entry_id } };
      try {
        await host._hass.callWS({ type: "call_service", ...action });
        done.push(board);
      } catch (failure) {
        const words = (await refusalWords(host._hass, failure)) || host._t("manage_failed");
        refused.push([board, words].filter(Boolean).join(": "));
      }
    }
    // Where the focus is once somebody has closed the question.
    const beside = host.shadowRoot.activeElement?.dataset.focus === `drop ${name}`;
    await this._read();
    this.deleting = false;
    const left = this._deletable();
    const own = host._asks === playerKey(name);
    if (refused.length && left.includes(name)) {
      const why = refused.join(" ");
      if (own) this.refused = why;
      else this._tell("", `${host._t("delete_title", { name })} ${why}`);
      host._draw();
      if (own) host._focusOn("no");
      return;
    }
    this._tell(this._gone(name, done.filter(Boolean).join(", ")));
    if (own) host._askAbout(null);
    else host._draw();
    // Whoever deletes several goes on with the next one.
    const next = left[Math.min(at, left.length - 1)];
    if (own || (beside && !host.shadowRoot.activeElement)) host._focusOn(next ? `drop ${next}` : "names");
  }

  // A board that isn't loaded can't delete anybody, and brings its players back with it.
  _gone(name, boards) {
    const { host } = this;
    const stays = this._stays(name);
    if (!stays) return host._t("voice_names_deleted", { name });
    return [boards && host._t("voice_names_deleted_on", { name, boards }), stays].filter(Boolean).join(" ");
  }

  _stays(name) {
    return this.away.length ? this.host._t("voice_names_away", { name, boards: this.away.join(", ") }) : "";
  }

  _deletable() {
    return this.players.filter((name) => this.deletes[name]?.length);
  }

  // Each name once, however it is written.
  add(text) {
    const known = new Set(this.names.filter(({ ahead }) => ahead).map(({ name }) => keyOf(name)));
    const others = this.names.filter(({ name, ahead }) => ahead || !typed(text).some((one) => keyOf(one) === keyOf(name)));
    const spoken = (name) => this.names.find((one) => keyOf(one.name) === keyOf(name))?.spoken ?? null;
    const news = typed(text).filter((name) => !known.has(keyOf(name)));
    return this._save([...others, ...news.map((name) => ({ name, spoken: spoken(name), ahead: true }))]);
  }

  drop(name) {
    return this._save(this.names.filter((one) => one.name !== name));
  }

  // How the voices say a name; a player who comes with a game is only in the list for that.
  spell(name, spoken) {
    const known = this.names.find((one) => one.name === name);
    const ahead = known?.ahead ?? false;
    return this._save([...this.names.filter((one) => one !== known), { name, spoken: spoken.trim() || null, ahead }]);
  }

  _typed() {
    return this.names.filter(({ ahead }) => ahead).map(({ name }) => name);
  }

  // Whoever the voices know, for a name that somebody wants to say themselves.
  everybody() {
    const names = [...(this.names ?? []).filter(({ ahead }) => ahead).map(({ name }) => name), ...profileNames(this.host._hass)];
    return [...new Map(names.map((name) => [keyOf(name), name])).values()];
  }

  // Persons of Home Assistant and players without a finished leg, to add with a tap.
  _chips() {
    const { _hass: hass } = this.host;
    const persons = Object.entries(hass.states)
      .filter(([id]) => id.startsWith("person."))
      .map(([, { attributes }]) => attributes?.friendly_name)
      .filter(Boolean);
    const known = new Set([...this._typed(), ...this.players].map(keyOf));
    const names = new Map([...persons, ...profileNames(hass)].map((name) => [keyOf(name), typed(name)[0]]));
    return [...names].filter(([key, name]) => name && !known.has(key)).map(([, name]) => name);
  }

  html() {
    const { host } = this;
    const t = (key, values) => escapeHtml(host._t(key, values));
    const count = this.names ? this._typed().length : 0;
    const button =
      `<button type="button" class="names" data-do="_names" data-act="toggle" data-focus="names" aria-expanded="${this.opened}">` +
      `${t("voice_names")}${count ? ` (${count})` : ""}</button>`;
    if (!this.opened || !this.names) return button;
    const chips = this._chips().map(
      (name) => `<button type="button" data-do="_names" data-act="add" data-name="${escapeHtml(name)}" data-focus="add ${escapeHtml(name)}">+ ${escapeHtml(name)}</button>`,
    );
    const groups = this._groups(t);
    const costs = host._packs?.some(({ budget }) => budget);
    return `${button}<div class="box"><p>${t("voice_names_hint")}</p>${costs ? `<p>${t("voice_names_cost")}</p>` : ""}
      <div class="add"><textarea rows="2" data-names data-focus="typed" aria-label="${t("voice_names_field")}" placeholder="${t("voice_names_example")}"></textarea>
        <button type="button" class="main" data-do="_names" data-act="typed" data-focus="keep">${t("voice_names_add")}</button></div>
      ${chips.length ? `<div class="chips">${chips.join("")}</div>` : ""}
      ${host._speaking === "names" ? `<p role="status">${t("voice_speaking")}</p>` : ""}
      ${this.saved ? `<p role="status">${escapeHtml(this.saved)}</p>` : ""}
      ${this.failed ? `<p class="error" role="alert">${escapeHtml(this.failed)}</p>` : ""}
      ${groups ? `<p>${t("voice_names_spoken_hint")}</p>${groups}` : ""}</div>`;
  }

  // Everybody whose name the voices say, by where it comes from: whoever wonders why a name is
  // there reads it, and what its button takes away.
  _groups(t) {
    const typedIn = this._typed();
    const group = (heading, hint, rows) => (rows.length ? `<h4>${heading}</h4>${hint && `<p>${hint}</p>`}${rows.join("")}` : "");
    return (
      group(t("voice_names_typed"), "", typedIn.map((name) => this._row(name, t, this._cross("drop", name, "voice_names_remove", t)))) +
      group(t("voice_names_plays"), t("voice_names_plays_hint"), this.players.map((name) => this._player(name, t))) +
      group(t("voice_names_room"), t("voice_names_room_hint"), this.rooms.map((room) => this._room(room, [...typedIn, ...this.players], t)))
    );
  }

  // Somebody who only plays along right now has nothing to delete.
  _player(name, t) {
    const boards = this.deletes[name] ?? [];
    if (!boards.length) return this._row(name, t);
    const { host } = this;
    const asks = host._asks === playerKey(name);
    const cross = this._cross("ask", name, "voice_names_delete", t, `aria-expanded="${asks}"`);
    if (!asks) return this._row(name, t, cross);
    const on = boards.map(({ board }) => board).filter(Boolean).join(", ");
    // What somebody has said into the microphone isn't lost with the player.
    const voices = (host._packs ?? []).filter(({ people = [] }) => people.includes(keyOf(name))).map(({ pack }) => pack).join(", ");
    const words = [
      host._t("delete_hint", { name }),
      voices && host._t("own_name_stays", { name, voices }),
      on && host._t("voice_names_delete_on", { boards: on }),
      this._stays(name),
    ];
    const yes = host._button("_names", "manage_delete", "delete now", { act: "delete", name }, `class="danger"${this.deleting ? " disabled" : ""}`);
    const question = host._sure(host._t("delete_title", { name }), words.filter(Boolean), yes, `drop ${name}`, "manage_cancel", this.refused);
    return this._row(name, t, cross) + question;
  }

  // A room whose name stands above already, as somebody has typed it in, is spelled and heard there.
  _room({ name, greeted }, above, t) {
    if (greeted) {
      const cross = this._cross("leave", name, "voice_names_leave_out", t, 'class="last"', "room");
      return above.some((one) => keyOf(one) === keyOf(name)) ? `<div class="name"><span>${escapeHtml(name)}</span>${cross}</div>` : this._row(name, t, cross);
    }
    const label = `class="again" aria-label="${t("voice_names_greet_of", { name })}"`;
    const again = this.host._button("_names", "voice_names_greet", `room ${name}`, { act: "greet", name }, label);
    return `<div class="name"><span>${escapeHtml(name)}<small>${t("voice_names_room_out")}</small></span>${again}</div>`;
  }

  _cross(act, name, label, t, more = "", focus = "drop") {
    const own = escapeHtml(name);
    return `<button type="button" data-do="_names" data-act="${act}" data-name="${own}" data-focus="${focus} ${own}" aria-label="${t(label, { name })}" ${more}>✕</button>`;
  }

  _row(name, t, cross = "") {
    const own = escapeHtml(name);
    const spoken = this.names.find((one) => keyOf(one.name) === keyOf(name))?.spoken ?? "";
    return `<div class="name"><span>${own}</span>
      <input type="text" name="spoken" data-name="${own}" data-focus="spoken ${own}" value="${escapeHtml(spoken)}"
        placeholder="${own}" maxlength="${2 * LOBBY_LIMITS.name}" aria-label="${t("voice_names_spoken", { name })}">
      <button type="button" data-do="_names" data-act="listen" data-name="${own}" data-focus="hear ${own}" aria-label="${t("voice_listen_to", { name })}">${sign("play")}</button>${cross}</div>`;
  }
}
