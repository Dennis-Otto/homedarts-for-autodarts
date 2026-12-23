// The smallest skin: a name and a number for each side, in every game.
// Licence of this file: MIT-0.
(window.homedartsSkins ??= []).push({
  id: "first",
  name: "My first skin",
  version: "0.1.0",
  api: 1,
  issues: "https://github.com/your-name/homedarts-first/issues",
  colors: { background: "#101820", text: "#ffffff", muted: "#b8c4ce", accent: "#ffcc00", tile: "#22303c" },
  styles: `
    .wall { height: 100%; display: grid; grid-template-columns: repeat(auto-fit, minmax(22cqw, 1fr)); align-content: center; text-align: center; }
    .side { font-size: min(5cqw, 17cqh / var(--rows)); opacity: .6; transition: opacity .3s; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .side.up { opacity: 1; }
    b { display: block; font-size: 2.5em; line-height: 1.1; }
    small { display: block; min-height: 1.3em; font-size: .6em; white-space: normal; }
  `,
  scenes: {
    game: ({ game }, ui) => ui.html`
      <div class="wall" style="--rows: ${Math.ceil(game.sides.length / 4)}">
        ${game.sides.map((side) => ui.html`
          <div class="side ${side.up ? "up" : ""}" data-key=${side.key}>
            ${side.name} <b>${side.score ?? "–"}</b> <small>${(side.up || game.over) && game.note}</small>
          </div>`)}
      </div>`,
  },
});
