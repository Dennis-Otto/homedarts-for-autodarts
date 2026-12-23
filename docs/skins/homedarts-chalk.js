// A skin that draws every game, for you to copy and change. How skins work:
// https://dennis-otto.github.io/homedarts-for-autodarts/skins.html
// Licence of this file: MIT-0.
// @ts-check

// `cqw` and `cqh` are a hundredth of the scene, whatever its size, and --size is the room that
// each side has.
const styles = `
  .wall {
    box-sizing: border-box; height: 100%; padding: 2cqmin; display: grid; gap: 2cqmin;
    grid-template-columns: repeat(var(--columns), minmax(0, 1fr)); grid-auto-rows: minmax(0, 1fr);
    --size: min(calc(95cqw / var(--columns)), calc(115cqh / var(--rows)));
    font-family: "Segoe Print", "Bradley Hand", "Chalkboard SE", "Comic Sans MS", ui-rounded, sans-serif; text-align: center;
  }
  .side {
    display: flex; flex-direction: column; align-items: center; justify-content: space-evenly; overflow: hidden;
    border: .5cqmin solid #f4f1e633; border-radius: 3cqmin; transition: border-color .3s, opacity .3s;
  }
  .side.up { border-color: var(--chalk); }
  .side.won { background: #f4f1e622; }
  .side.out { opacity: .4; }
  .name { font-size: calc(var(--size) * .1); line-height: 1.3; max-width: 95%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .score { font-size: calc(var(--size) * .34); line-height: 1; }
  .cricket .score { font-size: calc(var(--size) * .14); }
  .note { font-size: calc(var(--size) * .075); line-height: 1.2; min-height: 1.2em; color: var(--chalk); }
  .more { font-size: calc(var(--size) * .055); line-height: 1.2; min-height: 1.2em; opacity: .8; }
  .marks {
    display: grid; grid-auto-flow: column; grid-template-rows: repeat(var(--lines), auto); column-gap: 1em;
    font-size: calc(var(--size) * .3 / var(--lines)); line-height: 1.25;
  }
  .row { display: grid; grid-template-columns: 2.6em 1.6em; white-space: nowrap; }
  .row.dead { opacity: .3; }
`;

/** @type {import("./homedarts-skin.js").Scene<import("./homedarts-skin.js").GameState>} */
const game = ({ game, match, room }, ui) => {
  // Three fields are enough for every game: its sides, the score of each, and the note that the
  // card has for the moment.
  const count = game.sides.length;
  const columns = room.width < room.height ? (count < 4 ? 1 : 2) : count < 5 ? count : Math.ceil(count / 2);
  const side = (one) => ui.html`
    <section class="side ${one.up ? "up" : ""} ${one.won ? "won" : ""} ${one.out ? "out" : ""}" data-key=${one.key}>
      <div class="name">${one.name}</div>
      <div class="score">${one.score ?? "–"}</div>
      ${game.mode === "cricket" && marks(game.rows, one.marks)}
      <div class="note">${(one.up || game.over) && game.note}</div>
      <div class="more">${more(one).filter(Boolean).join(" · ")}</div>
    </section>`;

  // What some games have besides. A game that comes next year simply shows less.
  const marks = (rows, marks) => ui.html`
    <div class="marks" style="--lines: ${marks.length > 7 ? Math.ceil(marks.length / 2) : marks.length}">
      ${rows.map((row, index) => ui.html`
        <div class="row ${row.dead ? "dead" : ""}">
          <span>${row.name}</span><b>${["", "/", "X", "Ⓧ"][marks[index]]}</b>
        </div>`)}
    </div>`;
  const more = (one) => [
    one.number && `D${one.number}`,
    match && match.legsToWin > 1 && `${ui.t("score_legs")} ${one.legs}`,
    match && match.setsToWin > 1 && `${ui.t("score_sets")} ${one.sets}`,
    one.out && ui.t("out"),
  ];

  return ui.html`
    <div class="wall ${game.mode}" style="--columns: ${columns}; --rows: ${Math.ceil(count / columns)}; --chalk: ${ui.settings.chalk}">
      ${game.sides.map(side)}
    </div>`;
};

/** @type {import("./homedarts-skin.js").Skin} */
const chalk = {
  id: "chalk",
  name: { en: "Chalk", de: "Kreide" },
  version: "1.0.0",
  api: 1,
  issues: "https://github.com/Dennis-Otto/homedarts-for-autodarts/issues",
  settings: [{ id: "chalk", type: "color", label: { en: "Colored chalk", de: "Bunte Kreide" }, default: "#ffd866" }],
  colors: { background: "#22312b", text: "#f4f1e6", muted: "#c3cbc2", line: "#5b6d64", accent: "#ffd866", tile: "#2d3f37" },
  styles,
  scenes: { game },
};
(window.homedartsSkins ??= []).push(chalk);
