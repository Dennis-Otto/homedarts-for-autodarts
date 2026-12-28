/*
 * The part of the voice of the caller in which somebody invents one, see voice-picker.js: they
 * describe it or tap an idea, ElevenLabs makes three proposals, and one of them stays, see
 * elevenlabs_make.py.
 */

import { escapeHtml } from "./texts.js";

// For whoever has no idea yet. Each has a description, in the language of the caller.
export const IDEAS = ["host", "expert", "stadium", "referee", "landlord", "tales", "robot"];
// How many letters a description has at ElevenLabs, where nobody has asked it yet.
const MOST_WORDS = 1000;
// Something that ElevenLabs can read: a sign that nobody sees would cost as much as a voice.
const READABLE = /[\p{L}\p{N}]/u;

export const inventVoice = (Base) =>
  class extends Base {
    // How the voice should be, and what it will be called.
    _filled = { ...this._filled, words: "", called: "" };
    // The ideas, the best one for what the voice is to say first.
    _ideasHere = IDEAS;
    // The three proposals of an engine.
    _three = null;
    // The engine whose price stands on the button, and that price.
    _onButton = null;

    async _openMake({ engine, makes }) {
      // What is on its way comes here by itself.
      if (makes.there && !this._isBusy("make")) await this._lastThree(engine);
    }

    // Whoever has closed the page before they were there finds them again: they are paid for.
    async _lastThree(engine) {
      this._takeOver(engine, await this._waits("voice_make_waits", { type: "homedarts/invented_voices", engine }, "make", false));
      this._draw();
    }

    _takeOver(engine, answer) {
      if (!answer) return;
      this._three = { engine, sounds: answer.sounds };
      this._describe(this._filled.words || answer.words);
      this._filled.called ||= this._t("voice_make_mine");
    }

    // A field on the page keeps what is in it, so the words go there as well, unless somebody has
    // closed the box meanwhile.
    _describe(words) {
      this._filled.words = words;
      const field = this._field("words");
      if (field) field.value = words;
      this._typed("words");
    }

    // The price on the button is that of the words above it, also while somebody writes them.
    _typed(field) {
      if (field !== "words" || !this._onButton) return;
      const { makes, count } = this._onButton;
      if (this._countOf(makes) !== count) this._draw();
    }

    // An idea may have lines of its own for the proposals to say, see elevenlabs_make.py. Whoever
    // changes its description keeps them while one of its sentences is left.
    _ideaIn({ ideas = {} }) {
      const words = this._filled.words.replace(/\s+/g, " ");
      const sentences = (idea) => this._said(`voice_make_words_${idea}`).split(". ");
      return IDEAS.find((idea) => idea in ideas && sentences(idea).some((sentence) => words.includes(sentence)));
    }

    // The idea whose description nobody has changed, if any.
    _untouched() {
      return IDEAS.find((idea) => this._said(`voice_make_words_${idea}`) === this._filled.words);
    }

    // How many characters the three proposals for the words in the field count together.
    _countOf(makes) {
      return makes.ideas?.[this._ideaIn(makes)] ?? makes.characters;
    }

    // Fills in a description, which one can go on writing.
    _idea({ idea }) {
      this._describe(this._said(`voice_make_words_${idea}`));
      this._filled.called = this._t(`voice_make_idea_${idea}`);
      this._forget("make");
      this._draw();
    }

    // Three proposals need a limit, as a recording does. Whoever has one with too little left can
    // change it here.
    _asksLimit({ budget, makes }) {
      return budget.limit === null || budget.limit - budget.spent < this._countOf(makes);
    }

    // What stands in the way of three proposals, with the field that mends it.
    _lacksFor(index) {
      const engine = this._engines[index];
      const { budget, makes } = engine;
      if (!READABLE.test(this._filled.words)) return ["words", this._t("voice_make_empty")];
      if (!this._asksLimit(engine)) return null;
      const field = this._fieldOf("limit", budget.engine);
      const { limit, valid } = this._allows(budget, this._enough(index));
      if (!valid) return [field, this._t("voice_limit_number")];
      const left = Number(limit) - budget.spent;
      const count = this._countOf(makes);
      return left < count ? [field, this._t("voice_make_room", this._numbers({ left: Math.max(0, left), count }))] : null;
    }

    async _askThree({ index }) {
      const one = this._engines[index];
      const { engine, budget, makes } = one;
      const lacks = this._lacksFor(index);
      if (lacks) {
        const [field, words] = lacks;
        this._forget("make");
        this._failed.set("make", { words });
        this._draw();
        this._focusOn(field);
        return;
      }
      const limit = this._asksLimit(one) ? { limit: Number(this._allows(budget, this._enough(index)).limit) } : {};
      const idea = this._ideaIn(makes);
      const words = this._filled.words.trim();
      const asked = { type: "homedarts/invent_voice", engine, spoken: this._asksFor(), words, ...(idea ? { idea } : {}), ...limit };
      const three = await this._waits("voice_make_waits", asked, "make");
      this._takeOver(engine, three);
      // The limit, what is counted and what the account has left are others now.
      await this._loadEngines();
      // Three that are paid for never come unseen, whatever somebody looks at meanwhile.
      if (three) {
        this._opened = true;
        this._adds = { engine, way: "make" };
      }
      if (!this._isAdding(engine, "make")) return;
      const now = this._engines.findIndex((other) => other.engine === engine);
      this._goTo(now, three ? "proposal 0" : "three");
    }

    async _hearProposal({ number }) {
      const sound = this._three.sounds[number];
      await this._hears(`proposal ${sound.id}`, async () => ({ sounds: [sound] }), `make ${number}`);
    }

    async _takeProposal({ index, number }) {
      const { engine } = this._engines[index];
      const name = this._filled.called.trim() || this._t("voice_make_mine");
      const proposal = this._three.sounds[number].id;
      const where = `make ${number}`;
      const kept = await this._waits("voice_new_keeping", { type: "homedarts/keep_voice", engine, proposal, name }, where);
      const failed = this._failed.get(where);
      this._failed.delete(where);
      this._three = null;
      if (kept) {
        await this._movesIn(engine, kept.voice, name);
        return;
      }
      await this._loadEngines();
      if (this._engines.find((one) => one.engine === engine)?.makes?.there) await this._lastThree(engine);
      // They may be others by now, which somebody has asked for on another page. What went wrong
      // stands at the one that they have tapped, or else where they ask for others.
      const at = this._three?.sounds.findIndex(({ id }) => id === proposal) ?? -1;
      this._failed.set(at < 0 ? "make" : `make ${at}`, failed);
      this._draw();
      this._focusOn(at < 0 ? "three" : `take ${at}`);
      this._showWrong();
    }

    // -- the picture -------------------------------------------------------------

    _ideas() {
      const ideas = this._ideasHere.map((idea) => this._button("_idea", `voice_make_idea_${idea}`, `idea ${idea}`, { idea }));
      return `<fieldset class="feeling"><legend>${escapeHtml(this._t("voice_make_ideas"))}</legend><div class="chips">${ideas.join("")}</div></fieldset>`;
    }

    _wordsField(longest = MOST_WORDS) {
      return `<label class="text"><span>${escapeHtml(this._t("voice_make_describe"))}</span>
        <textarea rows="5" maxlength="${longest}" data-fills="words" data-focus="words">${escapeHtml(this._filled.words)}</textarea></label>`;
    }

    // On a phone, a description needs more lines than the field has: it grows, so that nobody
    // copies or pays for words that they don't see.
    _showWhole(field) {
      if (!field) return;
      field.style.height = "";
      const { scrollHeight, clientHeight, offsetHeight } = field;
      if (scrollHeight > clientHeight) field.style.height = `${scrollHeight + offsetHeight - clientHeight}px`;
    }

    _makeBox(engine, index) {
      const { account, budget, makes } = engine;
      const three = this._three?.engine === engine.engine ? this._three : null;
      const price = this._countOf(makes);
      this._onButton = { makes, count: price };
      const cant = this._cantAsk(account, price);
      const count = this._numbers({ count: price });
      const more = `${three ? "" : 'class="main"'}${cant || this._isBusy("make") ? " disabled" : ""}`;
      const ask = this._button("_askThree", three ? "voice_make_again" : "voice_make_three", "three", { index }, more, count);
      // Whoever pays now may not always do so.
      const later = account.paid === false ? "" : `<p>${escapeHtml(this._t("voice_make_later"))}</p>`;
      return `<div class="box"><p>${escapeHtml(this._t("voice_make_hint"))}</p>${later}
        ${this._ideas()}${this._wordsField(makes.longest)}
        <p>${escapeHtml(this._t("voice_make_people"))}</p>
        ${this._asksLimit(engine) ? this._inventLimit(budget, index) : ""}
        <p>${escapeHtml(cant || this._mayAsk(account))}</p>
        ${three ? this._proposals(three, index) : ""}${this._newState("make")}<div class="chips">${ask}</div></div>`;
    }

    // Why nobody can ask for three right now, whatever they tap.
    _cantAsk({ voices: used, places, left, resets }, count) {
      if (places !== null && used !== null && used >= places) return this._t("voice_make_full", this._numbers({ used, places }));
      if (left === null || left >= count) return "";
      return [this._t("voice_make_credits", this._numbers({ count })), this._turns(resets)].filter(Boolean).join(" ");
    }

    _mayAsk(account) {
      const { voices: used, places } = account;
      const words = this._leftIn(account);
      if (places !== null && used !== null) words.push(this._t("voice_make_places", this._numbers({ used, places })));
      return words.join(" ");
    }

    _inventLimit(budget, index) {
      const { limit } = this._allows(budget, this._enough(index));
      return `${this._numberField("limit", budget.engine, "voice_limit", limit)}<p>${escapeHtml(this._t("voice_limit_hint"))}</p>`;
    }

    // Three voices to compare, and what the one that stays is called.
    _proposals({ sounds }, index) {
      const rows = sounds.map((_, number) => {
        const which = { number: number + 1 };
        const more = `class="main" ${this._isBusy("make") ? "disabled" : ""} aria-label="${escapeHtml(this._t("voice_make_keep_this", which))}"`;
        const take = this._button("_takeProposal", "voice_new_keep", `take ${number}`, { index, number }, more);
        const listen = { action: "_hearProposal", focus: `proposal ${number}`, data: { number } };
        return this._candidate({ name: this._t("voice_make_voice", which), lines: [], listen, take }) + this._newState(`make ${number}`);
      });
      return `${this._textField("called", "voice_make_name")}${rows.join("")}<p>${escapeHtml(this._t("voice_make_keeps"))}</p>`;
    }
  };
