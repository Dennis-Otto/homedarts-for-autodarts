/*
 * The first steps of whoever begins: each idea changes "My first skin" at one place, so that
 * its code shows how it is done. An idea is there as long as the code has its place.
 */

export const IDEAS = [
  { id: "accent", find: /accent: "#ffcc00"/, put: 'accent: "#ff4fa3"' },
  {
    // As large as fits beside the others: four of them share a row.
    id: "big",
    find: /font-size: 2\.5em; line-height: 1\.1;/,
    put: "font-size: min(3.6em, 50cqw / var(--columns)); line-height: 1; font-weight: 900;",
    also: {
      find: /game\.sides\.length \/ 4\)\}"/,
      put: 'game.sides.length / 4)}; --columns: ${Math.min(game.sides.length, 4)}"',
    },
  },
  {
    id: "glow",
    find: /\.side\.up \{ opacity: 1; \}(?!\n {4}\.side\.up b)/,
    // In the accent color that the skin has by now.
    put: (code) => {
      const color = /accent: "(#[0-9a-f]{6})"/i.exec(code)?.[1] ?? "#ffcc00";
      return `.side.up { opacity: 1; }\n    .side.up b { color: ${color}; text-shadow: 0 0 .3em ${color}; }`;
    },
  },
  {
    id: "legs",
    find: /\$\{side\.name\} <b>/,
    put: '${side.name} ${"★".repeat(side.legs ?? 0)} <b>',
  },
  {
    id: "flash",
    find: /game: \(\{ game \}, ui\) => ui\.html`\n {6}<div class="wall"/,
    put: 'game: ({ game, visit }, ui) => ui.html`\n      <div class="wall ${visit.bust ? "bust" : ""}"',
    also: {
      find: / {4}small \{/,
      put: "    .bust { animation: shake .4s; }\n    @keyframes shake { 25% { transform: translateX(-2cqw); } 75% { transform: translateX(2cqw); } }\n    small {",
    },
    show: "bust",
  },
  {
    // A drawing right here needs no file beside the skin.
    id: "picture",
    find: /`,\n {2}scenes: \{/,
    put: `\`,
  pictures: {
    501: "data:image/svg+xml," + encodeURIComponent(\`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">
      <rect width="48" height="48" fill="#ffcc00"/>
      <text x="24" y="34" font-size="28" text-anchor="middle">🎯</text>
    </svg>\`),
  },
  scenes: {`,
    choosing: true,
  },
  {
    id: "page",
    find: /issues",\n {2}colors/,
    put: `issues",
  pages: {
    games: {
      // It opens in the place of the new game screen.
      newGame: true,
      mount(root, state, ui) {
        ui.render(root, ui.html\`
          <div class="games">
            \${ui.games().map(({ id, name }) => ui.html\`<button data-game="\${id}">\${name}</button>\`)}
            <button>More …</button>
          </div>\`);
        root.addEventListener("click", async ({ target }) => {
          const button = target.closest("button");
          if (!button) return;
          const { game } = button.dataset;
          // With the players and the rules of the last game. While one is being played, and for
          // everything else, the new game screen of HomeDarts opens.
          if (!game || !(await ui.start({ ...ui.lastGame(), game }))) ui.newGame();
        }, { signal: ui.signal });
      },
    },
  },
  colors`,
    also: {
      find: / {4}small \{/,
      put: `    .games { display: grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr)); gap: 12px; padding: 16px; }
    .games button { min-height: 72px; border: 0; border-radius: 12px; font: inherit; font-size: 20px; font-weight: 700; color: #101820; background: #ffcc00; }
    small {`,
    },
    choosing: true,
  },
  {
    id: "plan",
    find: /scenes: \{\n {4}game:/,
    put: `scenes: {
    planResult: ({ steps }, ui) => ui.html\`
      <div class="wall" style="--rows: \${Math.ceil(steps.length / 4)}; --columns: \${Math.min(steps.length, 4)}">
        \${steps.map((step) => ui.html\`
          <div class="side \${step.newBest ? "up" : ""}" style="white-space: normal">
            \${step.name} <b>\${ui.number(step.value)}</b> <small>\${step.newBest && "★"}</small>
          </div>\`)}
      </div>\`,
    game:`,
    show: "plan_result",
  },
];

export const fits = ({ find, also }, code) => find.test(code) && (!also || also.find.test(code));

// Where the code changes, from its end to its start, so that no change moves the next one.
export function changesOf({ find, put, also }, code) {
  return [{ find, put }, ...(also ? [also] : [])]
    .map((one) => {
      const { index, 0: old } = one.find.exec(code);
      return { from: index, to: index + old.length, text: typeof one.put === "function" ? one.put(code) : one.put };
    })
    .sort((one, other) => other.from - one.from);
}
