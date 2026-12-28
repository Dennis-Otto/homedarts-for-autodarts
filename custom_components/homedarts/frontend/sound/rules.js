/*
 * The house rules of a board on the page "Sound & show": those that hold, with a switch each, the
 * ready ones, which one tap takes, and a new one in four taps: "New rule", what happens, what
 * somebody has to do then, and "Holds from now on". Home Assistant keeps them (rule_api.py); a draft is here
 * alone, and what somebody writes is text and nothing else.
 */

const EVENTS = {
  twenty_six: "🥐",
  three_misses: "🧱",
  bust: "💥",
  one_eighty: "🔥",
  leg_won: "🎉",
  leg_lost: "😬",
  match_won: "🏆",
  match_lost: "🥈",
  exactly: "🔢",
  at_least: "📈",
  high_checkout: "🚀",
  double_one: "🧊",
  whitewash: "🧹",
  new_best: "⭐",
  bullseye: "🎯",
};
// So many of them are there at once, and the others come with "More".
const AT_FIRST = 8;
// Those that ask for a number, and the one that they begin with.
const POINTS = { exactly: 57, at_least: 100 };
const HIGHEST = 180;
// Those that need somebody who won against them alone.
const LOST = ["leg_lost", "match_lost", "whitewash"];
// Those that ask for the points of a visit, which only some games count.
const SCORED = ["twenty_six", "one_eighty", "exactly", "at_least"];
// Up to so many letters, the caller says a rule at once.
const QUICK = 60;
// How many names a rule has at most, and for how many letters each counts, as the caller says it as well.
const MOST_NAMES = 2;
const NAME_COUNTS = 10;
// How long the scoreboard shows a rule that somebody tries, in milliseconds.
const SHOWN = 5000;

const NAME = "{name}";
const unique = (list) => [...new Set(list)];
// As Home Assistant counts them, see letters() and are_a_rule() in house_rules.py.
const lengthOf = (text) => [...text.normalize("NFC").replace(/\s+/g, " ").split(NAME).join("x".repeat(NAME_COUNTS)).trim()].length;
const namesIn = (text) => text.split(NAME).length - 1;
const saysSomething = (text) => /[\p{L}\p{N}\p{So}]/u.test(text.split(NAME).join(""));
// What a voice records of a rule: the parts around the name, without the marks before them and the pictures, and with
// one behind each, as Home Assistant has them said, see pieces() in house_rules.py.
const recorded = (words) =>
  words
    .flatMap((text) => text.split(NAME).map((part, index, parts) => [part.replace(/[\p{So}\p{Sk}]/gu, "").replace(/^[\s,.:;!?…]+/, "").trim(), index < parts.length - 1 ? "," : "!"]))
    .filter(([part]) => /[\p{L}\p{N}]/u.test(part))
    .map(([part, mark]) => (/[\p{L}\p{N}]$/u.test(part) ? part + mark : part));

export class RuleBook {
  constructor(sheet) {
    this.sheet = sheet;
    // What Home Assistant has told, and the change of the board that it was asked after.
    this.told = null;
    this.asked = null;
    // The rule that somebody writes, null in the list, and whether all events show.
    this.draft = null;
    this.more = false;
    // The one that was just kept, the one whose removal waits for a second tap, and the one that somebody speaks.
    this.fresh = null;
    this.going = null;
    this.speaking = null;
    // Whether the last one rests as children play along, and whether the voice records all that it lacks.
    this.rests = false;
    this.recording = false;
    this.mic = new sheet.tools.VoiceMic({
      _draw: sheet.draw,
      _keepOwn: async ({ audio }) => (await this.ask("house_rule_sound", { number: this.speaking, audio })) !== null,
    });
  }

  word(key, values = {}) {
    const { card, tools } = this.sheet;
    return tools.fill(tools.translate(card._hass, key), values);
  }

  // How the board stands, for everybody: how many rules hold, and what changes with each change of one.
  get board() {
    return this.sheet.card._state("practice")?.attributes?.house_rules ?? null;
  }

  // The name as somebody reads it in a text, such as {Name}.
  get token() {
    return `{${this.word("rules_name")}}`;
  }

  shown(text) {
    return text.split(NAME).join(this.token);
  }

  read(text) {
    return text.split(this.token).join(NAME);
  }

  // Asking ------------------------------------------------------------------------------------

  // Sends something about the rules, and shows what the board says then: null where it didn't take it. The button of
  // the `anchor` stays where the finger is.
  async ask(what, data = {}, anchor = null) {
    const { sheet } = this;
    const { _config: config, _deviceId: device_id, _hass: hass } = sheet.card;
    // The voice of the caller says what somebody writes, also where this page is silent.
    const name = sheet.tools.voicePackName(config.caller_voice);
    const pack = name ? { pack: name } : {};
    const asked = (this.asked = this.board?.changes ?? 0);
    let error = "";
    let told = null;
    try {
      told = await hass.callWS({ type: `homedarts/${what}`, device_id, language: sheet.tools.language(hass), ...pack, ...data });
      // A later answer knows more.
      if (this.asked === asked || !this.told) this.told = told;
    } catch (failed) {
      if (what === "house_rule_sound" && failed?.message) error = failed.message;
      else error = this.word({ too_many_rules: "rules_full", dearer: "rules_dearer" }[failed?.code] ?? "sound_failed", { most: this.told?.most });
    }
    sheet.error = error;
    if (!sheet.host.isConnected) return told;
    const place = () => (anchor && sheet.host.shadowRoot.querySelector(`[data-key="${anchor}"]`)?.getBoundingClientRect().top) || 0;
    const before = place();
    sheet.draw();
    sheet.dialog.scrollTop += place() - before;
    return told;
  }

  // The page opens, or somebody has changed a rule on another one.
  follow() {
    const { changes } = this.board ?? {};
    if (changes !== undefined && changes !== this.asked) this.ask("house_rules");
  }

  opens() {
    this.asked = this.fresh = this.draft = null;
    this.follow();
  }

  // Another page, or none: no microphone stays open.
  leaves() {
    this.mic.leave();
    this.speaking = this.going = null;
    this.rests = false;
  }

  // Taps --------------------------------------------------------------------------------------

  // One step back within the page, as far as there is one.
  back() {
    const { draft } = this;
    if (!draft) return false;
    // Whoever changes a rule began with its words.
    if (draft.number || !draft.event) this.draft = null;
    else draft.event = null;
    this.turn();
    return true;
  }

  // Another view of the page begins at its top.
  turn(focused = "back") {
    this.sheet.focused = focused;
    this.sheet.draw();
    this.sheet.dialog.scrollTop = 0;
  }

  begin() {
    this.leaves();
    this.more = false;
    this.draft = { number: null, event: null, points: null, text: "", ready: null, children: false };
    this.turn();
  }

  all() {
    this.more = true;
    this.sheet.focused = `rule event ${Object.keys(EVENTS)[AT_FIRST]}`;
    this.sheet.draw();
  }

  event(event) {
    const { draft } = this;
    // The words of a ready rule are about something else.
    if (draft.ready) Object.assign(draft, { ready: null, text: "" });
    Object.assign(draft, { event, points: POINTS[event] ?? null });
    this.turn();
  }

  other() {
    this.more ||= Object.keys(EVENTS).indexOf(this.draft.event) >= AT_FIRST;
    this.draft.event = null;
    this.turn();
  }

  words(id) {
    const { say } = this.told.ready.find((one) => one.id === id);
    Object.assign(this.draft, { ready: id, text: say });
    this.sheet.draw();
  }

  // The name goes where somebody writes, or to the end.
  name() {
    const field = this.sheet.host.shadowRoot.querySelector("textarea");
    const { selectionStart: from, selectionEnd: to, value } = field;
    const [before, after] = [value.slice(0, from), value.slice(to)];
    const text = `${before}${/\S$/.test(before) ? " " : ""}${this.token}`;
    field.value = text + after;
    field.focus();
    field.setSelectionRange(text.length, text.length);
    this.typed(field);
  }

  // A rule with its ready words, or with those of somebody here.
  message({ number, event, points, text, ready, children }) {
    const about = { ...(number && { number }), ...(points !== null && { points }) };
    return ready ? { ...about, ready } : { ...about, event, text, children };
  }

  async keep() {
    const kept = await this.keeps(this.message(this.draft));
    if (kept) {
      const mine = kept.rules.find(({ number }) => number === kept.number);
      Object.assign(this, { draft: null, fresh: kept.number, rests: kept.nice && (mine?.kids ?? null) === null });
      this.turn(mine ? `rule try ${kept.number}` : "back");
    } else this.sheet.dialog.scrollTop = 0;
  }

  // One tap takes a ready one, and one more gives it back.
  take(id) {
    const mine = this.taken(id);
    const anchor = `rule take ${id}`;
    if (mine?.on) this.ask("remove_house_rule", { number: mine.number }, anchor);
    else this.keeps({ ready: id }, anchor);
  }

  // Keeps a rule. The voice says it for the price that is on the page, and for no more.
  keeps(rule, anchor) {
    const price = this.told.voice?.each;
    return this.ask("keep_house_rule", { ...rule, ...(price && { price }) }, anchor);
  }

  taken(id) {
    return this.told.rules.find(({ ready }) => ready === id);
  }

  change(number) {
    this.leaves();
    const { event, points, text, ready: id, kids } = this.find(number);
    // One that somebody took in another language keeps its words.
    const ready = this.told.ready.some((one) => one.id === id && one.say === text) ? id : null;
    this.draft = { number: Number(number), event, points, text, ready, children: kids !== null };
    this.turn();
  }

  remove(number) {
    if (this.going === number) {
      this.leaves();
      this.ask("remove_house_rule", { number: Number(number) });
    } else {
      this.leaves();
      this.going = number;
      this.sheet.draw();
    }
  }

  // What the voice hasn't said yet of the rules that hold, as after a change of the voice: for the number on the button.
  async voice() {
    const { sheet, told: { fits } } = this;
    this.leaves();
    this.recording = true;
    sheet.draw();
    const told = await this.ask("record_house_rules", { characters: this.told.lacks });
    this.recording = false;
    const failed = told?.rules.some(({ number, lacks }) => fits.includes(number) && lacks > 0);
    const error = sheet.error || (failed ? this.word("sound_failed") : "");
    // The button gets the number of now.
    if (!told) await this.ask("house_rules");
    sheet.error = error;
    if (sheet.host.isConnected) sheet.draw();
  }

  find(number) {
    return this.told.rules.find((rule) => rule.number === Number(number));
  }

  // Everybody sees it on the scoreboard, and hears it here.
  async try(which) {
    const { card, tools } = this.sheet;
    const { draft, told } = this;
    const ready = told.ready.find(({ id }) => id === which);
    const rule = ready ? { text: ready.say } : which ? this.find(which) : { text: draft.text };
    const { rules } = card._caller;
    rules.sample({ language: told.language, ...rule });
    card._houseRules.show([{ text: rule.text, name: rules.example.called }]);
    await this.sheet.leave(SHOWN, () => `✕ ${tools.translate(card._hass, "sound_back")}`);
    if (this.sheet.host.isConnected) this.sheet.stand();
    card._houseRules.hide();
  }

  // Somebody's own voice, see voice-mic.js.
  speak(number) {
    const same = this.speaking === Number(number);
    this.leaves();
    Object.assign(this.mic, { take: null, said: null });
    this.speaking = same ? null : Number(number);
    this.sheet.draw();
  }

  record(act) {
    if (act === "hear") this.mic.hear(this.sheet.tools.sampleContext());
    else this.mic.act(act);
  }

  // Fields ------------------------------------------------------------------------------------

  changed({ name, checked }) {
    const [, what, number] = name.split(" ");
    if (what === "on") this.keeps({ number: Number(number), on: checked });
    if (what === "children") this.draft.children = checked;
  }

  // Each letter counts at once, without a new page under the hands of whoever writes.
  typed({ name, value }) {
    const { draft, sheet } = this;
    if (name === "rule points") draft.points = value === "" ? null : Number(value);
    else {
      const text = this.read(value);
      if (text !== draft.text) Object.assign(draft, { text, ready: null });
    }
    const root = sheet.host.shadowRoot;
    root.querySelector(".chosen b").innerHTML = this.label(draft);
    root.querySelector(".tally").innerHTML = this.tally();
    for (const button of root.querySelectorAll(".sentence")) button.setAttribute("aria-pressed", String(button.dataset.value === `words ${draft.ready}`));
    for (const button of root.querySelectorAll(".done button")) button.disabled = !this.whole;
    root.querySelector('[data-key="rule name"]').disabled = namesIn(draft.text) >= MOST_NAMES;
    root.querySelector(".kids").hidden = draft.ready !== null;
  }

  // Whether the draft is a rule.
  get whole() {
    const { event, points, text } = this.draft;
    const counts = !(event in POINTS) || (Number.isInteger(points) && points >= 0 && points <= HIGHEST);
    return counts && saysSomething(text) && lengthOf(text) <= this.told.longest && namesIn(text) <= MOST_NAMES;
  }

  // What it looks like ------------------------------------------------------------------------

  // How the list of all pages calls them.
  summary() {
    const { hold } = this.board;
    return this.sheet.t(hold ? "rules_hold" : "rules_none", { count: hold });
  }

  label({ event, points }) {
    return this.sheet.t(`rule_${event}`, { points: points ?? "…" });
  }

  icon({ event }) {
    return `<span class="icon" aria-hidden="true">${EVENTS[event]}</span>`;
  }

  sentence(text) {
    const { sheet } = this;
    return text.split(NAME).map((part) => sheet.html(part)).join(`<bdi>${sheet.t("rules_name")}</bdi>`);
  }

  button(what, words, { key = what, style = "pill", more = "" } = {}) {
    return `<button type="button" class="${style}" data-do="rule" data-value="${what}" data-key="rule ${key}"${more}>${words}</button>`;
  }

  html() {
    const { sheet, told, draft } = this;
    if (!told) return `<p class="words" role="status">…</p>`;
    if (!draft) return this.list();
    return draft.event ? this.writing() : `<section><h3>${sheet.t("rules_what")}</h3><div class="events">${this.events()}</div></section>`;
  }

  events() {
    const names = Object.keys(EVENTS);
    const tile = (event) => this.button(`event ${event}`, `${this.icon({ event })}<b>${this.label({ event })}</b>`, { style: "big event" });
    const more = this.more ? "" : this.button("all", `<b>${this.sheet.t("rules_more")}</b>`, { style: "big event" });
    return names.slice(0, this.more ? names.length : AT_FIRST).map(tile).join("") + more;
  }

  // Why a rule may rest tonight.
  notes() {
    const { sheet, told } = this;
    const calm = sheet.household.mood === "calm" ? "rules_calm" : null;
    const words = [this.rests && "rules_rest", calm, told.nice && !calm && "rules_nice"].filter(Boolean).map((key) => sheet.t(key));
    if (told.more) words.push(sheet.t("rules_hidden", { count: told.more }));
    return words.map((one) => `<p class="note">${one}</p>`).join("");
  }

  list() {
    const { sheet, told } = this;
    const { rules, ready, first, most } = told;
    const full = rules.length + told.more >= most;
    const offers = first.map((id) => ready.find((one) => one.id === id)).filter(({ id }) => !full || this.taken(id));
    const mine = [...rules].reverse().map((rule) => this.rule(rule)).join("");
    return (
      `${this.notes()}${this.missing()}<section><p class="words">${sheet.t("rules_hint")}</p>` +
      `${this.button("begin", `＋ ${sheet.t("rules_new")}`, { style: "big", more: full ? " disabled" : "" })}` +
      `${full ? `<p class="words">${sheet.t("rules_full", { most })}</p>` : ""}</section>` +
      (mine && `<section><h3>${sheet.t("rules_here")}</h3>${mine}</section>`) +
      (offers.length ? `<section><h3>${sheet.t("rules_ready")} <small>${sheet.t("rules_one_tap")}</small></h3>${offers.map((one) => this.offer(one)).join("")}</section>` : "")
    );
  }

  // One tap for all that the voice hasn't said yet and has room for, or why it says no more.
  missing() {
    const { sheet, told, recording } = this;
    const { room = null, why, fits = [] } = told;
    const count = fits.length;
    const waits = !count && told.rules.some(({ on, lacks }) => on && lacks > 0);
    if (room !== null && (room < 1 || waits)) return `<p class="note">${sheet.t(`rules_why_${why}`)}</p>`;
    if (!count) return "";
    const cost = room === null ? sheet.t("rules_free") : sheet.t("rules_characters", { count: told.lacks });
    const what = `${count === 1 ? sheet.t("rules_single") : sheet.t("rules_many", { count })}, ${cost}`;
    return `<section>${this.button("voice", sheet.t(recording ? "rules_recording" : "rules_record", { what }), { style: "big", more: recording ? " disabled" : "" })}</section>`;
  }

  rule(rule) {
    const { sheet, told, going, speaking, fresh } = this;
    const { number, text, on, kids, own, lacks } = rule;
    const label = this.label(rule);
    const sure = going === String(number);
    const facts = [own && "rules_own_voice", kids !== null && "rules_with_children", lengthOf(text) > QUICK && "rules_after"].filter(Boolean).map((key) => sheet.t(key));
    // A voice that costs something says it with the tap.
    if (lacks > 0 && lacks <= (told.room ?? 0)) facts.push(sheet.t("rules_try_costs", { count: lacks }));
    const tool = (what, words, icon) => this.button(`${what} ${number}`, icon, { style: "tool", more: ` aria-label="${words}: ${label}" title="${words}"` });
    return (
      `<article class="rule${on ? "" : " off"}${number === fresh ? " fresh" : ""}">` +
      `<label class="choice switch">${this.icon(rule)}<span><b>${label}</b></span><input type="checkbox" role="switch" name="rule on ${number}" data-key="rule on ${number}"${on ? " checked" : ""}></label>` +
      `<p dir="auto">${this.sentence(text)}</p>${facts.length ? `<small>${facts.join(" · ")}</small>` : ""}` +
      `<div class="tools">${this.button(`try ${number}`, `${sheet.tools.sign("play")} ${sheet.t("rules_try")}`)}` +
      `${tool("speak", sheet.t("rules_speak"), `<span aria-hidden="true">🎙️</span>`)}${tool("change", sheet.t("rules_change"), `<span aria-hidden="true">✏️</span>`)}` +
      `${sure ? this.button(`remove ${number}`, sheet.t("rules_sure"), { style: "pill sure" }) : tool("remove", sheet.t("rules_remove"), sheet.tools.sign("bin"))}</div>` +
      `${speaking === number ? this.microphone(rule) : ""}</article>`
    );
  }

  offer({ id, event, say, kids }) {
    const { sheet } = this;
    const rule = { event };
    const holds = this.taken(id)?.on === true;
    const { count, fits } = this.bill([say, kids ?? ""]);
    const cost = !holds && count !== null && fits ? `<small>${sheet.t("rules_costs", { count })}</small>` : "";
    return (
      `<article class="rule offer">${this.button(`take ${id}`, `${this.icon(rule)}<span><b>${this.label(rule)}</b><small dir="auto">${this.sentence(say)}</small>${cost}</span><span class="plus" aria-hidden="true">${holds ? "✓" : "＋"}</span>`, { style: "row", more: ` aria-pressed="${holds}"` })}` +
      `${this.button(`try ${id}`, sheet.tools.sign("play"), { style: "tool", more: ` aria-label="${sheet.t("rules_try")}: ${this.label(rule)}"` })}</article>`
    );
  }

  microphone({ text, own }) {
    const { sheet, mic } = this;
    const t = (key) => sheet.t(key);
    if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) return `<p class="note">${t("voice_mic_https")}</p>`;
    const button = (act, words) => this.button(`record ${act}`, words);
    const buttons = mic.recorder
      ? button("stop", `■ ${t("voice_mic_stop")}`)
      : button("start", `● ${t("voice_mic_start")}`) +
        (mic.take ? button("hear", `${sheet.tools.sign("play")} ${t("voice_listen")}`) + button("keep", t("voice_mic_keep")) : own ? button("drop", t("voice_mic_remove")) : "");
    const say = mic.recorder ? "voice_mic_running" : (mic.said ?? "voice_mic_quiet");
    const name = text.includes(NAME) ? `<p>${t("rules_speak_name")}</p>` : "";
    return `<div class="note">${name}<p role="status">${t(say)}</p><div class="tools">${buttons}</div></div>`;
  }

  writing() {
    const { sheet, told, draft } = this;
    const { event, points, text, ready, children } = draft;
    const locked = told.nice && !sheet.admin;
    const own = (one) => `<button type="button" class="sentence" data-do="rule" data-value="words ${one.id}" data-key="rule words ${one.id}" aria-pressed="${one.id === ready}" dir="auto">${this.sentence(one.say)}</button>`;
    const number = event in POINTS
      ? `<label class="setting"><span>${sheet.t("rules_points")}</span><input type="number" inputmode="numeric" min="0" max="${HIGHEST}" value="${points ?? ""}" name="rule points" data-key="rule points"></label>`
      : "";
    const off = this.whole ? "" : " disabled";
    return (
      `<section>${this.button("other", `${this.icon(draft)}<span><b>${this.label(draft)}</b><small>${sheet.t("rules_other")}</small></span><span aria-hidden="true">›</span>`, { style: "row chosen" })}` +
      `${number}${LOST.includes(event) ? `<p class="words">${sheet.t("rules_two")}</p>` : ""}${SCORED.includes(event) ? `<p class="words">${sheet.t("rules_scored")}</p>` : ""}</section>` +
      `<section><h3>${sheet.t("rules_then")}</h3>${told.ready.filter((one) => one.event === event).map(own).join("")}</section>` +
      `<section><h3 id="own-words">${sheet.t("rules_own")}</h3>` +
      `<textarea rows="3" dir="auto" name="rule text" data-key="rule text" aria-labelledby="own-words" placeholder="${sheet.t("rules_example", { name: this.token })}">${sheet.html(this.shown(text))}</textarea>` +
      `<div class="tools">${this.button("name", `＋ ${sheet.t("rules_name")}`, { more: namesIn(text) < MOST_NAMES ? "" : " disabled" })}<div class="tally words">${this.tally()}</div></div>` +
      `<label class="choice switch kids"${ready === null ? "" : " hidden"}><span>${sheet.t("rules_children")}${locked ? `<small>${sheet.t("rules_children_locked")}</small>` : ""}</span>` +
      `<input type="checkbox" role="switch" name="rule children" data-key="rule children"${children && !locked ? " checked" : ""}${locked ? " disabled" : ""}></label></section>` +
      `<div class="done">${this.button("try", `${sheet.tools.sign("play")} ${sheet.t("rules_try")}`, { style: "big", more: off })}` +
      `${this.button("keep", sheet.t("rules_keep"), { style: "big main", more: off })}</div>`
    );
  }

  // How long the words are, when the caller says them, and what that costs.
  tally() {
    const { sheet, told, draft } = this;
    const count = lengthOf(draft.text);
    const ready = told.ready.find((one) => one.id === draft.ready);
    const bill = this.bill([draft.text, ready?.kids ?? ""]);
    const cost = bill.count === null ? sheet.t("rules_free") : sheet.t("rules_costs", { count: bill.count });
    const lines = [sheet.t("rules_count", { count, most: told.longest }) + (bill.fits ? ` · ${cost}` : "")];
    if (!bill.fits) lines.push(sheet.t(`rules_why_${told.voice.why}`));
    if (namesIn(draft.text) > MOST_NAMES) lines.push(sheet.t("rules_two_names"));
    if (count > QUICK && count <= told.longest) lines.push(sheet.t("rules_long"));
    return lines.map((one) => `<div>${one}</div>`).join("");
  }

  // How many characters some words cost, null in a voice that costs nothing, and whether it has room for them. It says
  // each part of a rule once, for all names and evenings.
  bill(texts) {
    const { worth } = this.sheet.tools;
    const { room = null, more = 0, each } = this.told.voice ?? {};
    if (room === null) return { count: null, fits: true };
    const count = unique(recorded(texts)).reduce((sum, part) => sum + worth([...part].length + more, each), 0);
    return { count, fits: count <= room };
  }
}
