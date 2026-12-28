/*
 * Sending the file of a report, with the menu that a phone has for that, or else saving it: only with a tap, and after
 * somebody has said that it is all right with everybody who is named in it. What the voice of it allows,
 * broadcast_sound.py knows.
 */

const KIND = { type: "audio/mpeg" };

export class ReportShare {
  // `asks` is the report about which the page asks, and `file` its file on the way.
  constructor(sheet) {
    Object.assign(this, { sheet, asks: null, file: null });
    // Only a phone has a menu for a file, and only where the page came over https.
    const sample = typeof window.File === "function" && new window.File([""], "report.mp3", KIND);
    this.menu = Boolean(sample && navigator.canShare?.({ files: [sample] }));
  }

  sends = (sound) => this.menu && sound.allows !== "save";

  // What the page says of it: the button, and once somebody has tapped on it, the question.
  view({ id, names, sound }) {
    const t = (key, values) => this.sheet.words(key, values);
    if (sound.state !== "there" || !sound.allows) return {};
    if (this.asks !== id) return { says: t(this.sends(sound) ? "broadcast_share" : "broadcast_save") };
    const { language } = this.sheet.tools;
    const all = new Intl.ListFormat(language(this.sheet.card._hass)).format(names);
    const rights = { save: t("broadcast_rights"), private: t("broadcast_private") }[sound.allows] ?? "";
    return { question: t("broadcast_ask", { names: all }), rights, yes: t("broadcast_yes"), no: t("broadcast_no") };
  }

  // The file comes while somebody reads the question: a phone opens its menu only right after a tap.
  ask({ id, sound }) {
    this.asks = id;
    this.file = this.sends(sound) ? this.fetch(sound).catch(() => null) : null;
  }

  async fetch({ url, title }) {
    const answer = await window.fetch(url);
    if (!answer.ok) throw new Error(String(answer.status));
    return new window.File([await answer.blob()], `${title}.mp3`, KIND);
  }

  leave() {
    Object.assign(this, { asks: null, file: null });
  }

  async send({ sound }) {
    const coming = this.file;
    this.leave();
    const file = await coming;
    if (!file) return this.save(sound);
    try {
      await navigator.share({ files: [file], title: sound.title });
    } catch (error) {
      // Somebody has closed the menu again, or the browser has none for this file after all.
      if (error?.name !== "AbortError") this.save(sound);
    }
  }

  save({ url, title }) {
    const link = document.createElement("a");
    link.href = url;
    link.download = `${title}.mp3`;
    this.sheet.host.shadowRoot.append(link);
    link.click();
    link.remove();
  }
}
