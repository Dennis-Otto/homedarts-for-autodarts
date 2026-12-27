// A skin that draws every game, for you to copy and change. How skins work:
// https://dennis-otto.github.io/homedarts-for-autodarts/skins.html
// Licence of this file: MIT-0. Its handwriting is the font Kalam, with a licence of its own:
// kalam-OFL.txt. Put kalam.woff2 beside this file; without it, the skin has a plain font.
/// <reference path="homedarts-skin.d.ts" />

// `cqw` and `cqh` are a hundredth of the scene, whatever its size, --wide and --high are the room
// that each side has, and --size is the smaller one of them. What is read from three metres takes
// all of it: the score as wide as its digits let it, and what to throw next below it.
const styles = `
  .wall {
    box-sizing: border-box; height: 100%; padding: 2cqmin; display: grid; gap: 2cqmin;
    grid-template-columns: repeat(var(--columns), minmax(0, 1fr)); grid-auto-rows: minmax(0, 1fr);
    --size: min(calc(95cqw / var(--columns)), calc(115cqh / var(--rows)));
    --wide: calc(92cqw / var(--columns)); --high: calc(92cqh / var(--rows));
    font-family: Kalam, sans-serif; text-align: center;
  }
  .side {
    display: flex; flex-direction: column; align-items: center; justify-content: space-evenly; overflow: hidden;
    border: .5cqmin solid #f4f1e633; border-radius: 3cqmin; transition: border-color .3s, opacity .3s;
  }
  .side.up { border-color: var(--chalk); }
  .side.won { background: #f4f1e622; }
  .side.out { opacity: .4; }
  .name { font-size: min(calc(var(--wide) * .13), calc(var(--high) * .11)); line-height: 1.3; max-width: 95%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .score { font-size: min(calc(var(--wide) * 1.7 / var(--digits)), calc(var(--high) * .5)); line-height: 1; }
  .cricket .score { font-size: calc(var(--size) * .14); }
  .note { font-size: min(calc(var(--wide) * .135), calc(var(--high) * .1)); line-height: 1.2; min-height: 1.2em; color: var(--chalk); }
  .more { font-size: min(calc(var(--wide) * .08), calc(var(--high) * .08)); line-height: 1.2; min-height: 1.2em; opacity: .8; }
  .marks {
    display: grid; grid-auto-flow: column; grid-template-rows: repeat(var(--lines), auto); column-gap: 1em;
    font-size: min(calc(var(--size) * .3 / var(--lines)), calc(85cqw / var(--columns) / var(--letters))); line-height: 1.25;
  }
  .cricket.wide .side { display: grid; grid: "name marks" auto "score marks" 1fr "note marks" auto "more marks" auto / 2fr 3fr; align-items: center; }
  .wide .marks {
    grid-area: marks; justify-self: center; line-height: 1.5;
    font-size: min(calc(var(--size) * .5 / var(--lines)), calc(52cqw / var(--columns) / var(--letters)));
  }
  .cricket.wide .score { font-size: calc(var(--size) * .24); }
  .row { display: grid; grid-template-columns: calc(var(--word) * 1em) 1.6em; white-space: nowrap; }
  .row.dead { opacity: .5; }
`;

/** @type {import("./homedarts-skin.js").Scene<import("./homedarts-skin.js").GameState>} */
const game = ({ game, match, room }, ui) => {
  // Three fields are enough for every game: its sides, the score of each, and the note that the
  // card has for the moment.
  const count = game.sides.length;
  const columns = room.width < room.height ? (count < 4 ? 1 : 2) : count < 5 ? count : Math.ceil(count / 2);
  const rows = Math.ceil(count / columns);
  // Cricket has its rows beside the score, where a side is wide enough.
  const shape = room.width / columns > room.height / rows ? "wide" : "";
  // The longest score of the game says how large all of them can be.
  const digits = Math.max(3, ...game.sides.map((one) => String(one.score ?? "").length));
  const side = (one) => ui.html`
    <section class="side ${one.up ? "up" : ""} ${one.won ? "won" : ""} ${one.out ? "out" : ""}" data-key=${one.key}>
      <div class="name">${one.name}</div>
      <div class="score">${one.score ?? "–"}</div>
      ${game.mode === "cricket" && marks(game.rows, one.marks)}
      <div class="note">${(one.up || game.over) && game.note}</div>
      <div class="more">${more(one).filter(Boolean).join(" · ")}</div>
    </section>`;

  // What some games have besides. A game that comes next year simply shows less.
  const marks = (rows, marks) => {
    const parts = rows.length > 7 ? 2 : 1;
    const word = Math.max(2.6, ...rows.map((row) => row.name.length / 2));
    return ui.html`
      <div class="marks" style="--lines: ${Math.ceil(rows.length / parts)}; --word: ${word}; --letters: ${parts * (word + 2.6)}">
        ${rows.map((row, index) => ui.html`
          <div class="row ${row.dead ? "dead" : ""}">
            <span>${row.name}</span><b>${["", "/", "X", "Ⓧ"][marks[index]]}</b>
          </div>`)}
      </div>`;
  };
  const more = (one) => [
    one.number && `D${one.number}`,
    match && match.legsToWin > 1 && `${ui.t("score_legs")} ${one.legs}`,
    match && match.setsToWin > 1 && `${ui.t("score_sets")} ${one.sets}`,
    one.out && ui.t("out"),
  ];

  return ui.html`
    <div class="wall ${game.mode} ${shape}" style="--columns: ${columns}; --rows: ${rows}; --digits: ${digits}; --chalk: ${ui.settings.chalk}">
      ${game.sides.map(side)}
    </div>`;
};

/** @type {import("./homedarts-skin.js").Skin} */
const chalk = {
  id: "chalk",
  name: { en: "Chalk", de: "Kreide" },
  about: { en: "Every game in chalk on a green board.", de: "Jedes Spiel mit Kreide auf einer grünen Tafel." },
  version: "1.0.0",
  api: 1,
  issues: "https://github.com/Dennis-Otto/homedarts-for-autodarts/issues",
  // The card looks for the font and the picture, which is for whoever chooses a look, beside this file.
  from: import.meta.url,
  picture: "homedarts-chalk.webp",
  fonts: [{ family: "Kalam", file: "kalam.woff2", weight: "100 900" }],
  settings: [{ id: "chalk", type: "color", label: { en: "Colored chalk", de: "Bunte Kreide" }, default: "#ffd866" }],
  colors: { background: "#22312b", text: "#f4f1e6", muted: "#c3cbc2", line: "#5b6d64", accent: "#ffd866", tile: "#2d3f37" },
  styles,
  scenes: { game },
};
(window.homedartsSkins ??= []).push(chalk);
