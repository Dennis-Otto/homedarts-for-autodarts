/*
 * The second commentator, on a page of its own of "Sound & show": who answers the host of the chosen voice, see
 * experts.py. What somebody needs to get a voice is that of the caller's own, see voice-picker.js: the engines with their
 * voices, the maker of new ones, the limits, and how far a recording is. Here a voice says the turns of the expert alone,
 * and every price is that of those.
 */

import { callerVoice, playCall, silenceCaller, soundUrl } from "./caller-voice.js";
import { voicePack, voicePackName } from "./caller.js";
import { IDEAS } from "./invent-voice.js";
import { asSaying, sayingSounds } from "./sayings.js";
import { ELEVENLABS } from "./shared-voices.js";
import { sign } from "./signs.js";
import { escapeHtml, language, TEXT } from "./texts.js";
import { sampleContext } from "./voice-picker.js";

export const SECOND_FIELD_ELEMENT = "ha-form-homedarts_second";

// Who may answer, and the idea for a voice that this page is made for.
const ANSWERS = ["voice", "host", "nobody"];
const DRY = "expert";
// What a new voice is called that comes of it, in the language of whoever has made it.
const DRY_ONES = Object.values(TEXT).map((words) => words[`voice_make_idea_${DRY}`]);
const sum = (numbers) => numbers.reduce((all, one) => all + one, 0);

export const secondVoiceElement = (VoicePicker) =>
  class SecondVoice extends VoicePicker {
    constructor() {
      super();
      this._meanwhile = "second_recording";
      this._newFor = "second_new";
      this._ideasHere = [DRY, ...IDEAS.filter((idea) => idea !== DRY)];
      // The dialogues that somebody may hear, and the one that stands on the page.
      this._talks = [];
      this._shown = null;
      // Whether somebody looks for another voice, and what Home Assistant is just being told.
      this._looks = false;
      this._telling = null;
    }

    // The board whose sayings these are.
    set context({ device }) {
      this._device = device;
    }

    get data() {
      return super.data;
    }

    set data(value) {
      const other = value !== this._data;
      super.data = value;
      if (other) this._prepare();
    }

    // The pack of the host, once Home Assistant has told of it.
    get _host() {
      return this._packs?.find(({ pack }) => pack === voicePackName(this._data));
    }

    async _loadPacks() {
      await super._loadPacks();
      await this._prepare();
    }

    // What comes by itself while nobody plays counts on the page as well.
    _follow() {
      const before = this._following;
      super._follow();
      if (this._following === before) return;
      const told = ({ pack }) => pack === this._host?.pack && this._loadPacks();
      const news = this._hass.connection.subscribeMessage(told, { type: "homedarts/voice_pack_changes" }).catch(() => () => {});
      this._following = Promise.all([this._following, news]).then((stops) => () => stops.forEach((stop) => stop()));
    }

    // How the recording of another voice went stands on the page of the voices.
    _heard(recording) {
      const over = recording && recording.state !== "recording";
      super._heard(over && recording.pack !== voicePackName(this._data) ? null : recording);
    }

    // The voices and the dialogues are in the language of the host.
    async _prepare() {
      const spoken = this._host?.expert?.language;
      if (!spoken || spoken === this._language) return;
      this._language = spoken;
      await Promise.all([this._loadEngines(), this._loadTalks(spoken)]);
      this._list();
    }

    async _loadTalks(spoken) {
      const asked = { type: "homedarts/sayings", device_id: this._device, language: spoken };
      const { dialogues, settings } = await this._ask(asked, { dialogues: [] });
      this._talks = dialogues.filter(({ id }) => !settings.banned.includes(id)).map(asSaying);
      this._shown = this._talks.find(({ moment }) => moment === "host_between") ?? this._talks[0] ?? null;
    }

    // The voices to choose from, where somebody looks for one: first the one that answers already, then the dry expert of
    // this home, and then any that isn't the host's.
    _list() {
      this._draw();
      if (!this._engines) return;
      const { host, voice } = this._host.expert;
      const ways = [(one) => this._isVoice(one, voice), ({ name }) => DRY_ONES.includes(name), (one) => !this._isVoice(one, host)];
      const places = this._engines.map(({ engine, voices }) => ways.map((way) => voices.findIndex((one) => way({ engine, ...one }))));
      places.forEach((found, index) => this._pick("index", index, found.find((number) => number >= 0) ?? 0));
      const best = [0, 1].map((way) => places.findIndex((found) => found[way] >= 0)).find((index) => index >= 0);
      this._engineInView = (this._engines[best] ?? this._engines.find(({ makes }) => makes))?.engine;
      this._draw();
    }

    _isVoice({ engine, voice }, other) {
      return other?.engine === engine && other.voice === voice;
    }

    // -- what somebody taps ------------------------------------------------------

    async _answer(says) {
      this._looks = says === "voice" && !this._host.expert.voice;
      if (this._looks) this._list();
      else await this._tell({ says });
    }

    _look() {
      this._looks = !this._looks;
      this._list();
    }

    // Nothing is said and nothing is paid with it. The page shows it at once: where a voice records by itself just now,
    // Home Assistant answers only after its sentence.
    async _tell(what) {
      this._error = "";
      this._telling = what;
      const { pack } = this._host;
      this._draw();
      await this._ask({ type: "homedarts/second_voice", language: language(this._hass), pack, ...what }, null);
      this._telling = null;
      await this._loadPacks();
    }

    async _take({ index }) {
      const name = this._voiceOf(index).name ?? this._engines[index].name;
      this._looks = false;
      await this._tell({ says: "voice", voice: { ...this._voiceAsked(index), name } });
      this._focusOn("answer voice");
    }

    // Whoever gets a new voice here wants it for this.
    async _movesIn(engine, voice, name) {
      await super._movesIn(engine, voice, name);
      const index = this._engines.findIndex((one) => one.engine === engine);
      if (this._engines[index] && this._voiceOf(index)?.voice === voice) await this._take({ index });
    }

    // The description of the idea stands there, unless somebody has written another one.
    async _inventExpert({ index }) {
      await this._inventOne({ index });
      if (!this._filled.words) this._idea({ idea: DRY });
      this._focusOn("words");
    }

    // A voice that answers says what the expert does on this page.
    async _engine({ index }) {
      const turns = this._shown?.turns.filter(({ who }) => who === DRY);
      if (!turns) await super._engine({ index });
      else await this._sample(index, { say: turns.map(({ say, mood }) => ({ text: say, mood })), feeling: this._feeling });
    }

    // Another dialogue of those that this voice can play with each tap, with its words on the page.
    async _talk() {
      const context = sampleContext();
      this._error = "";
      const voice = voicePack(await this._ask({ type: "homedarts/voice_pack", pack: this._host.pack }, null));
      const has = (key) => voice.sounds.has(key);
      const soundsOf = (talk) => sayingSounds(talk, {}, has);
      const whole = voice && context ? this._talks.filter((talk) => soundsOf(talk).every(({ sound }) => has(sound))) : [];
      const others = whole.filter((talk) => talk !== this._shown || talk !== this._heardTalk);
      const next = others.includes(this._shown) ? this._shown : (others[Math.floor(Math.random() * others.length)] ?? whole[0]);
      if (next) this._shown = this._heardTalk = next;
      this._draw();
      if (!next) return;
      silenceCaller();
      const plan = soundsOf(next).map(({ sound, ...rest }) => ({ url: soundUrl(voice.sounds.get(sound)), ...rest }));
      await playCall(plan, "", { round: callerVoice.round, context, fetch: (url) => this._hass.fetchWithAuth(url), even: voice.recorded });
    }

    // -- recording ---------------------------------------------------------------

    // The engine that has no limit yet for what is missing, first that of the host; null where nobody has to say more.
    _lacksLimit({ second, budget, expert }) {
      if (second?.characters && budget.limit === null) return { budget };
      return expert.missing?.characters && expert.budget.limit === null ? { budget: expert.budget, expert: true } : null;
    }

    // Whose limit somebody can change here: that of the second voice, as that of the host has a place of its own.
    _limits(one) {
      const { budget, expert } = one;
      return this._lacksLimit(one) ?? (expert.budget ? { budget: expert.budget, expert: true } : budget && { budget });
    }

    // Nobody pays more than what the button has said.
    async _recordTalks() {
      const one = this._host;
      const [ours, theirs] = [one.second, one.expert.missing].map((half) => half?.characters ?? 0);
      if (!this._lacksLimit(one)) {
        await this._start({ pack: one.pack, second: ours, expert: theirs });
        return;
      }
      this._limitOf = one.pack;
      this._recordsThen = true;
      this._draw();
      this.shadowRoot.querySelector(".limit input").focus();
    }

    async _keepLimit({ pack }) {
      const { budget: asked, expert } = this._limits(this._host);
      const budget = this._allowance(asked, this._allows(asked, this._enoughFor(this._host)));
      if (!budget) return;
      const message = { type: "homedarts/voice_budget", language: language(this._hass), pack, budget, ...(expert && { expert }) };
      const kept = (await this._ask(message, "refused")) !== "refused";
      const records = kept && this._recordsThen;
      if (kept) {
        this._limitOf = null;
        this._recordsThen = null;
        this._allowed.clear();
      }
      const wrong = this._error;
      await Promise.all([this._loadEngines(), this._loadPacks()]);
      this._error ||= wrong;
      // The other of two engines may want one as well.
      if (records) await this._recordTalks();
      else this._draw();
    }

    // The limit to begin with: both halves of the dialogues besides what has counted already, rounded up.
    _enoughFor({ second, expert, budget }) {
      const bill = this._limits({ second, expert, budget }).budget;
      const more = sum(this._bills({ second, expert, budget }).filter((one) => one.bill.engine === bill.engine).map(({ count }) => count));
      return Math.max(1, Math.ceil((bill.spent + more) / 1000)) * 1000;
    }

    // What is missing by the engine that somebody pays for it.
    _bills({ second, expert, budget }) {
      const bills = new Map();
      for (const [half, bill] of [[second, budget], [expert.missing, expert.budget]]) {
        if (half?.characters) bills.set(bill.engine, { bill, count: (bills.get(bill.engine)?.count ?? 0) + half.characters });
      }
      return [...bills.values()];
    }

    // -- the picture -------------------------------------------------------------

    _html() {
      if (!this._packs) return "";
      const told = this._host;
      const why = this._alone(told);
      if (why) return `<p>${escapeHtml(this._t(why))}</p>`;
      const one = { ...told, expert: { ...told.expert, ...this._telling } };
      const recording = this._records();
      const { says, voice } = one.expert;
      const looks = this._looks || (says === null && !recording);
      const other = voice || says !== null ? this._button("_look", "second_other", "other", {}, `aria-expanded="${looks}"`) : "";
      const search = this._engines && looks ? `<div class="box">${this._best()}${this._engines.map((engine, index) => this._engineRow(engine, index)).join("")}${this._morePlaces()}</div>` : "";
      return `${this._example(one)}${this._whoAnswers(one)}${recording ? this._progress(recording) : this._state(one)}${this._wentWrong()}
        ${other && `<div class="chips">${other}</div>`}${search}`;
    }

    // Why nobody can answer this host. Until Home Assistant restarts after an update, the integration before it tells
    // nothing of an expert.
    _alone(one) {
      if (!one) return "second_browser";
      if (!one.recorded) return "second_copied";
      return one.expert === undefined ? "second_before" : one.expert === null && "second_sober";
    }

    // What it is about, in the words of one of them.
    _example({ expert: { talks } }) {
      if (!this._shown) return "";
      const lines = this._shown.turns.map(({ who, say }) => `<p><strong>${escapeHtml(this._t(`second_${who}`))}</strong> ${escapeHtml(say)}</p>`);
      const listen = talks ? `<div class="chips">${this._button("_talk", "second_listen", "talk", {}, "", {}, `${sign("play")} `)}</div>` : "";
      return `<div class="box">${lines.join("")}${listen}</div>`;
    }

    _whoAnswers({ expert: { says, voice, talks } }) {
      // Until somebody chooses, the host does, once he has said it.
      const now = this._looks && !voice ? "voice" : (says ?? (talks ? "host" : null));
      const options = ANSWERS.map((one) => {
        const hint = one === "voice" && voice ? voice.name : this._t(`second_says_${one}_hint`);
        return `<label><input type="radio" name="answer" value="${one}" data-picks="_answer" data-focus="answer ${one}"${one === now ? " checked" : ""}>
          <span>${escapeHtml(this._t(`second_says_${one}`))}<small>${escapeHtml(hint)}</small></span></label>`;
      });
      return `<fieldset class="much"><legend>${escapeHtml(this._t("second_who"))}</legend>${options.join("")}<p>${escapeHtml(this._t("second_choosing"))}</p></fieldset>`;
    }

    // How many of the dialogues somebody hears, what the rest costs, and the button for it.
    _state(one) {
      if (this._telling) return `<p role="status">${escapeHtml(this._t("second_moment"))}</p>`;
      const { pack, second, budget, expert } = one;
      const { says, talks, all, missing, refused, sure } = expert;
      // While the sayings are off, there are none, and the page says so at its top.
      if (!all) return "";
      const halves = [second, missing].filter(Boolean);
      const characters = sum(halves.map((half) => half.characters ?? 0));
      if (says === "nobody" || (says === null && characters)) return "";
      const count = sum(halves.map(({ sounds }) => sounds));
      const words = [this._t("second_talks", this._numbers({ talks, all }))];
      if (count) words.push(this._t(characters ? "second_costs" : "second_comes", this._numbers({ count, characters })));
      if (second?.characters && missing?.characters) words.push(this._t("second_halves", this._numbers({ host: second.characters, expert: missing.characters })));
      if ((second && budget?.sure === false) || (missing && sure === false)) words.push(`${this._t("voice_lacks_unsure")}.`);
      words.push(...this._later(one));
      if (refused) words.push(this._t("second_refused"));
      const record = count
        ? this._button("_recordTalks", characters ? "second_record" : "second_record_free", "record talks", {}, 'class="main"', this._numbers({ characters }))
        : "";
      const limits = this._limits(one);
      const limit = limits ? this._button("_limit", "voice_budget", `limit of ${pack}`, { pack }, `aria-expanded="${this._limitOf === pack}"`) : "";
      const box = limits && this._limitOf === pack ? this._limitBox(pack, limits.budget, this._enoughFor(one)) : "";
      return `<div class="box"><p role="status">${escapeHtml(words.join(" "))}</p><div class="chips">${record}${limit}</div>${box}</div>`;
    }

    // What doesn't fit into this month, and the last day on which one of the two voices records anything.
    _later({ second, expert, budget, until }) {
      const bills = this._bills({ second, expert, budget }).filter(({ bill }) => bill.limit !== null);
      const fits = bills.map(({ bill, count }) => this._fits(count, bill, this._accountOf(bill))).filter((some) => some !== null);
      const [last] = [second && until, expert.missing && expert.until].filter(Boolean).sort();
      return [...fits.map((some) => this._t("second_fits", this._numbers({ count: some }))), last && this._t("second_until", { date: this._day(last) })].filter(Boolean);
    }

    // The dry expert first, whom somebody invents with a tap; one that is there already is chosen in its list.
    _best() {
      const index = this._engines.findIndex(({ makes }) => makes);
      if (index < 0 || this._engines[index].voices.some(({ name }) => DRY_ONES.includes(name))) return "";
      const { engine, makes } = this._engines[index];
      const more = `class="main"${this._isAdding(engine, "make") ? " disabled" : ""}`;
      return `<div class="proposal"><div><strong>${escapeHtml(this._t(`voice_make_idea_${DRY}`))}</strong>
        <p>${escapeHtml(this._t("second_best", this._numbers({ count: makes.ideas?.[DRY] ?? makes.characters })))}</p></div>
        <div class="does">${this._button("_inventExpert", "second_best_open", "best", { index }, more)}</div></div>`;
    }

    // Where another voice comes from, where the ones of this home are none to choose from.
    _morePlaces() {
      const connected = this._engines.some(({ platform }) => platform === ELEVENLABS);
      return `${this._engines.length ? "" : this._ways("voice_none", false)}${connected ? "" : this._connect(false)}`;
    }

    // What the turns of the expert count in the voice of a row, before somebody chooses it.
    _recordPart({ engine, expert }, index) {
      const { says, voice, host } = this._host.expert;
      const asked = { engine, voice: this._voiceOf(index).voice };
      if (says === "voice" && this._isVoice(asked, voice)) return `<p>${escapeHtml(this._t("second_is"))}</p>`;
      const own = this._isVoice(asked, host);
      const words = own ? [this._t("second_same")] : [];
      if (!own && expert === null) words.push(this._t("second_free"));
      // While the sayings are off, nothing is there to be paid.
      else if (!own && Object.keys(expert).length) words.push(this._t("second_price", this._numbers({ count: this._paid(expert, index) })));
      if (!own && this._voiceOf(index).sure === false) words.push(`${this._t("voice_lacks_unsure")}.`);
      return `<p>${escapeHtml(words.join(" "))}</p>
        <button type="button" class="main" data-do="_take" data-index="${index}" data-focus="take ${index}">${escapeHtml(this._t("second_take"))}</button>`;
    }
  };
