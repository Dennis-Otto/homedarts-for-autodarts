/*
 * The birthday of a player in the dialog of the nickname: the day and the month, never a year, and a switch for a party
 * on another day, which a guest has alone. Nobody is asked for any of it, and the integration tells the day to nobody but
 * this dialog (birthdays.py).
 */

import { escapeHtml, fill, language, translate } from "./texts.js";

export const BIRTHDAY_CSS = `
  .birthday { margin: 14px 0 0; padding: 10px 0 0; border: 0; border-top: 1px solid var(--ad-line, rgba(127, 127, 127, .3)); min-width: 0; }
  .birthday h3 { margin: 0 0 6px; font-size: 15px; }
  .birthday-day { display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 3fr); gap: 10px; }
  .birthday-day .manage-field { margin-bottom: 4px; }
  .birthday-day select { width: 100%; }
  .birthday .nick-fresh:has(input:disabled) { opacity: .55; }
`;

const MONTHS = Array.from({ length: 12 }, (_, index) => index + 1);
const DAYS = Array.from({ length: 31 }, (_, index) => index + 1);
const padded = (number) => String(number).padStart(2, "0");
// The year 2000 had a February 29.
const daysIn = (month) => new Date(Date.UTC(2000, Number(month), 0)).getUTCDate();

// A day of a profile, such as "03-05", as people say it.
export const birthdayWords = (hass, day) =>
  new Intl.DateTimeFormat(language(hass), { day: "numeric", month: "long", timeZone: "UTC" }).format(new Date(`2000-${day}T00:00:00Z`));

// The question for the birthday of whoever has this `seat` among the players of a game, after a change of it.
export const askBirthday = (card, { players, guests = players.map(() => ""), seat }, change = {}) =>
  card._hass.callWS({ type: "homedarts/birthday", device_id: card._deviceId, players: players.map((name) => name || ""), guests, seat, ...change });

// The part of the dialog about it, or null where the integration doesn't know of birthdays yet. `change` takes a wish
// to it and gives what holds then, null where that didn't work.
export function birthdayField(card, { told: first, shown, guest, change }) {
  if (typeof first?.today !== "boolean") return null;
  const t = (key) => escapeHtml(fill(translate(card._hass, key), { name: shown }));
  const months = new Intl.DateTimeFormat(language(card._hass), { month: "long", timeZone: "UTC" });
  const option = (value, words) => `<option value="${padded(value)}">${escapeHtml(words)}</option>`;
  const select = (what, label, options) => `<label class="manage-field">${label}<select data-birthday="${what}"><option value="">–</option>${options.join("")}</select></label>`;
  const days = DAYS.map((day) => option(day, String(day)));
  const names = MONTHS.map((month) => option(month, months.format(Date.UTC(2000, month - 1, 1))));
  const part = document.createElement("div");
  part.className = "birthday";
  part.setAttribute("role", "group");
  part.setAttribute("aria-labelledby", "birthday-title");
  part.innerHTML =
    `<h3 id="birthday-title">${t("birthday")}</h3><p class="muted" aria-live="polite"></p>` +
    (guest ? "" : `<div class="birthday-day">${select("day", t("birthday_day"), days)}${select("month", t("birthday_month"), names)}</div>`) +
    `<label class="nick-fresh"><input type="checkbox" data-birthday="today">${t("birthday_today")}</label>`;
  const [day, month, today] = ["day", "month", "today"].map((what) => part.querySelector(`[data-birthday="${what}"]`));
  let now = first;
  const fits = () => {
    const last = month.value ? daysIn(month.value) : DAYS.length;
    for (const one of day.options) one.disabled = Number(one.value) > last;
    if (Number(day.value) > last) day.value = "";
  };
  // A day that a shorter month doesn't have goes from the page and not from the profile, until there is another one.
  const about = () => {
    if (now.birthday && !(day.value && month.value)) {
      return fill(translate(card._hass, "birthday_kept"), { day: birthdayWords(card._hass, now.birthday) });
    }
    if (now.away) return fill(translate(card._hass, "birthday_away"), { name: shown, boards: now.away.join(", ") });
    return fill(translate(card._hass, now.spared ? "birthday_spared" : "birthday_about"), { name: shown });
  };
  const tell = () => (part.querySelector("p").textContent = about());
  const show = () => {
    if (!guest) {
      [month.value, day.value] = now.birthday ? now.birthday.split("-") : ["", ""];
      fits();
    }
    today.checked = now.today;
    today.disabled = now.spared;
    tell();
  };
  const wish = async (wanted) => {
    now = (await change(wanted)) ?? now;
    show();
  };
  part.addEventListener("change", ({ target }) => {
    if (target === today) return wish({ today: today.checked });
    fits();
    tell();
    if (day.value && month.value) return wish({ birthday: `${month.value}-${day.value}` });
    // Whoever takes one of them back takes back both, and one alone is no day yet.
    return now.birthday && !target.value ? wish({ birthday: "" }) : null;
  });
  show();
  return part;
}
