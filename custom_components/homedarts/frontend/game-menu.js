/*
 * What somebody can do with the game on the board, in the menu of the scoreboard: take a player out, take
 * the last visit back, and end it. Each needs a second tap, and what doesn't work now says why, as nobody
 * finds what is missing.
 */

import { cueHtml } from "./styles.js";
import { escapeHtml, fill } from "./texts.js";

// The words of the button that ends the game, here and on the new game screen: a tournament ends with its
// game, and the second tap answers a question.
export const endWords = (tournament, sure) =>
  sure ? (tournament ? "confirm_tournament" : "confirm_end") : tournament ? "tournament_stop" : "lobby_end";

// `sure` is what waits for its second tap. `leave` is null where there is nobody to take out, and `why` says what
// is in the way of it; `undo` and `end` are null where they are not for now.
export function gameMenuHtml({ tournament, leave, undo, end, open, sure, error }, t) {
  const words = (key, values) => escapeHtml(values ? fill(t(key), values) : t(key));
  const item = (action, icon, key, more = "", cue = "") =>
    `<button type="button" class="item${sure === action ? " confirm" : ""}" data-game="${action}" data-focus="game:${action}"${more}>` +
    `<ha-icon icon="mdi:${icon}" aria-hidden="true"></ha-icon><span>${words(key)}</span>${cue}</button>`;
  const player = ({ value, label }) => {
    const asked = sure === `player:${value}`;
    return (
      `<button type="button" class="suggestion${asked ? " confirm" : ""}" data-game="player" data-value="${escapeHtml(value)}"` +
      ` data-focus="${escapeHtml(`game:player:${value}`)}">${asked ? words("tournament_leave_confirm", { name: label }) : escapeHtml(label)}</button>`
    );
  };
  const opened = () =>
    leave.why
      ? `<div class="game-opened"><p class="muted">${words(leave.why, { end: t("lobby_end") })}</p></div>`
      : `<div class="game-opened"><p class="muted">${words(tournament ? "tournament_leave_hint" : "match_leave_hint")}</p>` +
        `<div class="suggestions">${leave.players.map(player).join("")}</div></div>`;
  const parts = [
    leave && item("leave", "account-minus-outline", "tournament_leave", ` aria-expanded="${open}"`, cueHtml("expand", true)) + (open ? opened() : ""),
    error && `<p class="lobby-hint lobby-error">${escapeHtml(error)}</p>`,
    undo && item("undo", "undo-variant", sure === "undo" ? "undo_short" : undo),
    end && `${item("end", "stop-circle-outline", endWords(tournament, sure === "end"))}<p class="muted">${words(end)}</p>`,
  ].filter(Boolean);
  return parts.length ? `<div class="section-label" id="menu-game">${words("menu_game")}</div>${parts.join("")}` : "";
}
