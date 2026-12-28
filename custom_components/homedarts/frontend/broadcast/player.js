/*
 * What there is to hear of a report (broadcast_sound.py): on the speakers of the board where the caller speaks there,
 * else on this device, as one file with the band and the crowd. The first one who listens has it made, and the button
 * says what that costs. Where no voice can read a report, that of the device does.
 */

// The device has a drum roll while Home Assistant makes the report. Its player began in the tap, so that a phone
// lets it play on.
const ROLL = "desk-roll.mp3";
// What keeps the voice of the caller from reading one that nobody has heard yet, as Home Assistant names it.
const REASONS = ["month", "no_limit", "not_yours", "refused"];
// What keeps the speakers of the board from playing it, as Home Assistant names it: another board has them, they are away,
// or the file is.
const SILENT = { busy: "broadcast_busy", off: "broadcast_off", gone: "broadcast_gone" };

export class ReportPlayer {
  // `now` is what this page plays or waits for, and `note` what went wrong last.
  constructor(sheet) {
    Object.assign(this, { sheet, now: null, note: null });
  }

  get caller() {
    return this.sheet.card._caller;
  }

  // The voice of the caller of this card; without one, Home Assistant takes that of the board.
  get pack() {
    const pack = this.caller?.pack;
    return pack ? { pack } : {};
  }

  // What the button for a report says and does, and the line below it. Only the newest one says more than what is wrong.
  view({ id, sound }, first) {
    const t = (key, values) => this.sheet.words(key, values);
    if (this.now?.id === id) return this.now.waits ? { note: t("broadcast_cutting") } : { does: "stop", says: t("broadcast_stop") };
    const wrong = this.note?.id === id && this.note.says;
    if (sound.state !== "read" && !sound.why) {
      const listen = t("broadcast_listen");
      const { characters } = sound;
      if (!characters) return { does: "listen", says: listen, note: wrong };
      return { does: "listen", says: t("broadcast_price", { listen, count: characters }), note: wrong || t("broadcast_once") };
    }
    const why = REASONS.includes(sound.why) ? t(`broadcast_why_${sound.why}`) : "";
    const { callerAudio } = this.sheet.tools;
    if (!window.speechSynthesis || callerAudio.voice === false) return { note: wrong || (first && why) };
    return { does: "read", says: t("broadcast_read"), note: wrong || (first && (why || t("broadcast_device"))) };
  }

  html({ id }) {
    const button = (part, does = "", more = "") => `<button type="button" data-part="${part}" data-id="${this.sheet.tools.escapeHtml(id)}" data-do="${does}"${more}></button>`;
    return (
      `<div class="player" data-player="${this.sheet.tools.escapeHtml(id)}"><div class="buttons">${button("listen", "", ' class="pill"')}${button("share", "ask", ' class="pill plain"')}</div>` +
      `<p class="words" data-part="note" role="status"></p><div class="ask" data-part="ask" role="status"><p data-part="question"></p><p class="words" data-part="rights"></p>` +
      `<div class="buttons">${button("yes", "send", ' class="pill plain"')}${button("no", "leave", ' class="pill plain"')}</div></div></div>`
    );
  }

  // The buttons stay the same ones, so that the keyboard stays on them.
  draw() {
    this.sheet.host.shadowRoot.querySelectorAll("[data-player]").forEach((place, index) => {
      const report = this.sheet.report(place.dataset.player);
      const { does, says, note } = this.view(report, index === 0);
      const { says: share, question, rights, yes, no } = this.sheet.share.view(report);
      // The question has the four behind it in it.
      for (const [name, text] of Object.entries({ listen: says, share, note, ask: question, question, rights, yes, no })) {
        const part = place.querySelector(`[data-part="${name}"]`);
        part.hidden = !text;
        if (name !== "ask") part.textContent = text || "";
      }
      place.querySelector("[data-part=listen]").dataset.do = does ?? "";
    });
  }

  tapped(what, report) {
    this.stop();
    this.note = null;
    if (what === "read") this.read(report);
    if (what === "listen") this.listen(report);
    this.draw();
  }

  // What goes wrong stands below the button, and the prices are asked for again: what the voice has said by then stays.
  async failed(now, says) {
    if (this.now !== now) return;
    this.stop(false);
    this.note = { id: now.id, says };
    await this.sheet.refresh();
  }

  async listen(report) {
    const { sheet, caller } = this;
    const { card, tools } = sheet;
    const { _hass: hass, _deviceId: device_id } = card;
    const there = report.sound.state === "there";
    const speaker = Boolean(caller?.told.on);
    const now = (this.now = { id: report.id, waits: !there, speaker, audio: null });
    if (!speaker) {
      tools.silenceCaller();
      now.audio = new window.Audio(there ? report.sound.url : tools.shippedUrl(ROLL));
      now.audio.volume = caller?.volume ?? 1;
      now.audio.onended = () => now.waits || this.ends(now);
      now.audio.onerror = () => now.waits || this.failed(now, sheet.words("broadcast_mute"));
      this.starts(now);
    }
    try {
      if (!there) {
        const { characters } = report.sound;
        const price = characters === null || characters === undefined ? {} : { characters };
        report.sound = await hass.callWS({ type: "homedarts/record_broadcast", device_id, language: tools.language(hass), report: report.id, ...this.pack, ...price });
        if (this.now !== now) return this.draw();
        now.waits = false;
      }
      if (speaker) await this.speaks(now);
      else if (!there) {
        now.audio.src = report.sound.url;
        this.starts(now);
      }
    } catch (error) {
      const dearer = error?.code === "dearer";
      const why = error?.code === "home_assistant_error" ? error.message : "";
      await this.failed(now, dearer ? sheet.words("broadcast_dearer") : why ? sheet.words("broadcast_broke", { why }) : sheet.words("broadcast_mute"));
    }
    this.draw();
  }

  // A browser may refuse to play, as one without a tap, which leaves the button as it was.
  starts(now) {
    now.audio.play().catch(() => now.waits || this.failed(now, this.sheet.words("broadcast_mute")));
  }

  async speaks(now) {
    const { _hass: hass, _deviceId: device_id } = this.sheet.card;
    const { played, why, delay, length } = await hass.callWS({ type: "homedarts/play_broadcast", device_id, report: now.id });
    // Somebody has thrown or taken it back meanwhile, and wants to hear nothing of it.
    if (why === "late") return this.ends(now);
    if (!played) return this.failed(now, this.sheet.words(SILENT[why] ?? "broadcast_mute"));
    // Somebody has closed the page meanwhile.
    if (this.now !== now) return this.hush();
    now.timer = setTimeout(() => this.ends(now), delay + length);
  }

  hush() {
    const { _hass: hass, _deviceId: device_id } = this.sheet.card;
    hass.callWS({ type: "homedarts/speaker_hush", device_id }).catch(() => {});
  }

  // Each section after the other, in the voice of the device.
  async read({ id, sections, language }) {
    const { silenceCaller, sayWords, callerVoice } = this.sheet.tools;
    silenceCaller();
    const now = (this.now = { id, round: callerVoice.round });
    for (const { text } of sections) {
      if (this.now === now) await sayWords(text, language, this.caller?.volume ?? 1);
    }
    this.ends(now);
  }

  ends(now) {
    if (this.now !== now) return;
    this.stop(false);
    this.draw();
  }

  // Nobody wants to hear it any more. Once somebody throws, the speakers of the board belong to the game (`hush`).
  stop(hush = true) {
    const { now } = this;
    this.now = null;
    if (!now) return;
    clearTimeout(now.timer);
    now.audio?.pause();
    if (hush && now.speaker && !now.waits) this.hush();
    // Unless the caller says something else by now.
    if (now.round !== undefined && now.round === this.sheet.tools.callerVoice.round) this.sheet.tools.silenceCaller();
  }
}
