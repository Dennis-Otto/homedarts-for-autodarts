/*
 * The names that a chosen voice lacks on the speakers. A finished voice, or a pack of somebody else, mostly
 * says none, and a speaker has no browser that helps out. Where an engine of Home Assistant could say them
 * and nobody has chosen it, the settings of the voice say so right below it, with the tap that chooses it: the
 * same choice as "Voice for what the recorded one lacks" on the page of the speakers.
 */

import { homedartsDevices } from "./entities.js";
import { escapeHtml, formatNumber, voiceLanguage } from "./texts.js";

export class VoiceHelper {
  // `host` is the element of the settings, which has the words, Home Assistant and the packs.
  constructor(host) {
    this.host = host;
    // What Home Assistant told of the speakers for this voice, and for what it was asked.
    this.told = null;
    this.asked = [];
    // The engine that somebody has chosen here.
    this.chosen = null;
  }

  // Asks how the names are with a voice, once for each list of the voices. Without a player, a home has no speaker.
  follow(pack) {
    const { context, _hass: hass, _packs: packs, _admin: admin } = this.host;
    const device = context?.device || homedartsDevices(hass)[0];
    const asked = [pack, device, packs];
    if (asked.every((one, index) => one === this.asked[index])) return;
    if (pack !== this.asked[0]) Object.assign(this, { told: null, chosen: null });
    this.asked = asked;
    const known = packs?.some((one) => one.pack === pack);
    if (!known || !admin || !device || !Object.keys(hass.states).some((id) => id.startsWith("media_player."))) return;
    this.ask({ type: "homedarts/speaker_settings" });
  }

  // Nobody needs an error for a hint that doesn't come.
  async ask(message) {
    const { asked, host } = this;
    const [pack, device] = asked;
    const told = await host._hass.callWS({ ...message, device_id: device, language: voiceLanguage(host._hass), pack }).catch(() => null);
    if (asked !== this.asked) return null;
    this.told = told ?? this.told;
    host._draw();
    return told;
  }

  async choose(engine) {
    const { name } = this.told.engines.find((one) => one.engine === engine);
    if (await this.ask({ type: "homedarts/set_speaker", engine })) this.chosen = name;
    else this.host._error = this.host._t("saying_failed");
    this.host._draw();
  }

  // One that nobody pays for comes first, and is enough.
  get offers() {
    const { engines } = this.told;
    const free = engines.filter(({ costs }) => !costs);
    return free.length ? free : engines;
  }

  html({ origin }) {
    const { told, chosen, host } = this;
    const line = (key, values) => `<p>${escapeHtml(host._t(key, values))}</p>`;
    if (told?.names && chosen) return `<div class="box" role="status">${line("voice_helper_done", { name: chosen })}</div>`;
    if (told?.names !== false || !told.settings.speakers.length || !(origin.goes_on || told.engines.length)) return "";
    // A voice that can learn them says them best, as it stays the same one.
    if (origin.goes_on) return `<div class="box" role="note">${line("voice_helper_lacks")}${line("voice_helper_learns", { button: host._t("voice_others_names") })}</div>`;
    const offers = this.offers.map(({ engine, name, costs, at_home: atHome, limit }) => {
      const words = costs ? host._t("speaker_engine_costs", { name }) : name;
      const price = Number.isInteger(limit) ? line("speaker_engine_limit", { limit: formatNumber(host._hass, limit) }) : "";
      const button = host._button("_sayNames", "voice_helper_choose", `helper ${engine}`, { engine }, "", { name: words });
      return `${atHome ? "" : line("voice_names_go")}${price}<div class="chips">${button}</div>`;
    });
    return `<div class="box" role="note">${line("voice_helper_lacks")}${offers.join("")}</div>`;
  }
}
