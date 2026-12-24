/*
 * The editor of a dart: the large dart on the left tries everything on at once, three rows of
 * choices beside it, and below them what the evening does to this very dart. In a dialog of the
 * card, for a finger on a tablet, a phone and the keyboard: the choices are radio buttons.
 */

import { arms, at, box, circle, CREAM, INK, MOVES_CSS, oval, path, PLAIN, times, WHITE } from "./parts.js";
import { hero, HERO_CSS, HERO_FACES, HERO_HATS } from "./hero.js";

export const DRESSER_CSS = `
  ${MOVES_CSS}${HERO_CSS}
  .dresser {
    width: min(1180px, calc(100vw - 24px)); max-width: none; max-height: calc(100vh - 24px); box-sizing: border-box; padding: 0; overflow: auto;
    border: 0; border-radius: 28px; background: ${INK}; color: #eef1f7; font-size: 16px; line-height: 1.4;
  }
  .dresser::backdrop { background: rgba(5, 8, 14, .7); }
  .dresser * { box-sizing: border-box; }
  .dresser form { display: grid; grid-template: "stage choices" 1fr "stage foot" auto / 36% 1fr; min-height: min(770px, calc(100vh - 24px)); }
  .dresser .stage { grid-area: stage; position: relative; overflow: hidden; background: color-mix(in srgb, var(--flight) 58%, ${INK}); }
  .dresser .picture > svg { position: absolute; inset: 0; width: 100%; height: 100%; }
  .dresser .shines { animation: turn 60s linear infinite; }
  .dresser .hops { animation: hops 1.5s ease-in-out infinite; }
  .dresser .hops.new { animation: lands .5s cubic-bezier(.3,1.6,.6,1), hops 1.5s .5s ease-in-out infinite; }
  @keyframes hops { 0%, 100% { transform: translateY(0) rotate(-3deg); } 50% { transform: translateY(-9px) rotate(3deg); } }
  @keyframes lands { from { transform: translateY(-16px) scale(1.1, .9); } }
  .dresser button { font: inherit; font-weight: 700; min-height: 56px; border: 0; border-radius: 16px; cursor: pointer; background: ${CREAM}; color: ${INK}; }
  .dresser .dice {
    position: absolute; left: 50%; bottom: 22px; transform: translateX(-50%); display: flex; align-items: center; gap: 12px;
    padding: 0 24px 0 18px; border-radius: 999px; white-space: nowrap;
  }
  .dresser .dice svg { width: 30px; height: 30px; }
  .dresser .choices { grid-area: choices; padding: 26px 34px 18px; display: grid; align-content: space-between; gap: 14px; min-width: 0; }
  .dresser h2 { margin: 0; font-size: 26px; font-weight: 700; line-height: 1.2; overflow-wrap: anywhere; }
  .dresser .lead { margin: 4px 0 0; color: #b4bed0; }
  .dresser fieldset { margin: 0; padding: 0; border: 0; min-width: 0; }
  .dresser :is(legend, h3) { margin: 0 0 8px; padding: 0; font-size: 16px; font-weight: 650; }
  .dresser .row { display: grid; grid-template-columns: repeat(8, minmax(0, 76px)); justify-content: space-between; gap: 8px; }
  .dresser .pick { position: relative; aspect-ratio: 1; min-width: 0; cursor: pointer; }
  .dresser .pick input { position: absolute; inset: 0; width: 100%; height: 100%; margin: 0; opacity: 0; cursor: pointer; }
  .dresser .pick span { display: block; height: 100%; border: 3px solid transparent; border-radius: 50%; background: #2a3347; }
  .dresser .pick span svg { display: block; width: 100%; height: 100%; border-radius: 50%; overflow: hidden; }
  .dresser .pick input:checked + span { border-color: ${CREAM}; box-shadow: 0 0 0 4px var(--flight); }
  .dresser .pick input:focus-visible + span, .dresser button:focus-visible { outline: 3px solid #9bdcff; outline-offset: 4px; }
  .dresser .lives { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin: 0; padding: 0; list-style: none; }
  .dresser .lives li { display: grid; grid-template-columns: 78px 1fr; align-items: center; gap: 8px; font-size: 14px; line-height: 1.3; color: #b4bed0; }
  .dresser .lives svg { width: 78px; height: 112px; overflow: visible; }
  .dresser .foot { grid-area: foot; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px 16px; padding: 0 34px 24px; }
  .dresser .foot button { padding: 0 34px; font-size: 18px; }
  .dresser .foot .first { padding: 0 4px; background: none; color: #b4bed0; font-weight: 500; font-size: 16px; text-decoration: underline; text-underline-offset: 4px; }
  .dresser .wrong { margin: 0; flex: 1 1 100%; color: #ffb4ab; }
  .dresser .wrong:empty { display: none; }
  @media (max-width: 860px) {
    .dresser { border-radius: 20px; }
    .dresser form { grid-template: "stage" 232px "choices" auto "foot" auto / 1fr; min-height: 0; }
    .dresser .stage { position: sticky; top: 0; z-index: 1; }
    .dresser .dice { left: auto; right: 12px; bottom: 12px; transform: none; min-height: 48px; padding: 0 16px 0 12px; }
    .dresser .choices { padding: 18px 16px 8px; gap: 16px; }
    .dresser .row { grid-template-columns: repeat(4, minmax(0, 76px)); }
    .dresser .lives { grid-template-columns: 1fr 1fr; }
    .dresser .lives li { grid-template-columns: 62px 1fr; }
    .dresser .lives svg { width: 62px; height: 90px; }
    .dresser .foot { padding: 10px 16px 18px; }
  }
  @media (prefers-reduced-motion: reduce) { .dresser * { animation: none !important; } }
`;

const sketch = (view, what) =>
  `<svg viewBox="${view}" fill="none" stroke="${INK}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true">${what}</svg>`;
const DIE = sketch("-16 -16 32 32", box(-13, -13, 26, 26, 6, WHITE, 'stroke-width="3"') + [[-6, -6], [6, -6], [0, 0], [-6, 6], [6, 6]].map(([x, y]) => circle(x, y, 2.4, INK, PLAIN)).join(""));
const shines = `<g class="shines">${times(14, (index) => `<path d="M0 0L-70 -640H70Z" fill="#fff" opacity=".13" ${PLAIN} transform="rotate(${(index * 360) / 14})"/>`)}</g>`;
const PICKS = {
  color: (color) => sketch("-38 -38 76 76", circle(0, 0, 26, color, PLAIN)),
  face: (one) => sketch("-22 -24 44 44", circle(0, 0, 30, CREAM, PLAIN) + at(0, -4, HERO_FACES[one])),
  hat: (one) => sketch("-34 -34 68 68", circle(0, 0, 50, "#34405a", PLAIN) + path("M-10 44V14Q-10 6 0 6T10 14V44", CREAM) + at(0, 9, HERO_HATS[one], 0, 1.2)),
};

const LIVES = { hot: { now: ["hot"] }, plaster: { now: ["plaster"] }, sleepy: { now: ["sleepy"] }, cape: { earned: ["cape"] } };

// The dialog in `root` for the dart of `name`: `dart` is what it wears, `first` the one of the name,
// `all` what there is to wear. `save` gets the new one, or null for the first one.
export function dresser(root, { name, dart, first, all, t, escapeHtml, fill, styles, save }) {
  const PARTS = ["color", "face", "hat"];
  const text = (key) => escapeHtml(fill(t(`dress_${key}`), { name }));
  const worn = ({ color, face, hat }) => ({ color, face, hat });
  let chosen = worn(dart);
  const word = (part, one) => text(part === "color" ? `color_${all.color.indexOf(one)}` : one);
  const row = (part) =>
    `<fieldset><legend>${text(part)}</legend><div class="row">${all[part]
      .map((one) => `<label class="pick" title="${word(part, one)}"><input type="radio" name="${part}" value="${one}" aria-label="${word(part, one)}"><span>${PICKS[part](one)}</span></label>`)
      .join("")}</div></fieldset>`;
  const dialog = document.createElement("dialog");
  dialog.className = "dresser";
  dialog.setAttribute("aria-labelledby", "dresser-title");
  dialog.innerHTML =
    `<style>${styles(DRESSER_CSS)}</style><form method="dialog"><section class="stage"><div class="picture"></div>` +
    `<button type="button" class="dice">${DIE}${text("dice")}</button></section>` +
    `<section class="choices"><div><h2 id="dresser-title">${text("title")}</h2><p class="lead">${text("lead")}</p></div>` +
    `${PARTS.map(row).join("")}<div><h3>${text("evening")}</h3><ul class="lives"></ul></div></section>` +
    `<footer class="foot"><p class="wrong" role="alert"></p><button type="button" class="first">${text("first")}</button><button type="submit" class="done">${text("done")}</button></footer></form>`;
  const part = (selector) => dialog.querySelector(selector);

  function show() {
    dialog.style.setProperty("--flight", chosen.color);
    for (const key of PARTS) for (const input of dialog.querySelectorAll(`input[name=${key}]`)) input.checked = input.value === chosen[key];
    const ground = oval(0, 46, 78, 12, "#0004", PLAIN);
    const figure = hero({ ...chosen, earned: dart.earned }, undefined, { arms: arms([-30, -56], [30, -56]) });
    part(".picture").innerHTML = sketch("-210 -330 420 440", `${shines}${ground}<g transform="translate(0 34) scale(2.85)"><g class="hops new">${figure}</g></g>`);
    part(".lives").innerHTML = Object.entries(LIVES)
      .map(([life, more]) => `<li>${sketch("-44 -118 88 126", hero({ ...chosen, ...more }))}${text(life)}</li>`)
      .join("");
  }
  const wear = (more) => {
    chosen = { ...chosen, ...more };
    show();
  };

  // From the list, never from the page: what is chosen ends up in the picture.
  dialog.addEventListener("change", ({ target }) => wear({ [target.name]: all[target.name].find((one) => one === target.value) }));
  part(".dice").addEventListener("click", () => {
    const any = (list, but) => list.filter((one) => one !== but)[Math.floor(Math.random() * (list.length - 1))];
    wear(Object.fromEntries(PARTS.map((key) => [key, any(all[key], chosen[key])])));
  });
  part(".first").addEventListener("click", () => wear(worn(first)));
  dialog.addEventListener("close", () => dialog.remove());
  part("form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const done = part(".done");
    if (done.disabled) return;
    done.disabled = true;
    try {
      await save(PARTS.every((key) => chosen[key] === first[key]) ? null : chosen);
      dialog.close();
    } catch {
      part(".wrong").textContent = t("dress_failed");
      done.disabled = false;
    }
  });
  show();
  root.append(dialog);
  dialog.showModal();
  part("input:checked").focus();
  return dialog;
}
