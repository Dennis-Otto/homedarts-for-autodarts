/*
 * The first steps of whoever begins: each idea changes "My first skin" at one place, so that
 * its code shows how it is done. An idea is there as long as the code has its place.
 */

export const IDEAS = [
  { id: "accent", find: /accent: "#ffcc00"/, put: 'accent: "#ff4fa3"' },
  { id: "big", find: /font-size: 2\.8em; line-height: 1\.1;/, put: "font-size: 3.6em; line-height: 1; font-weight: 900;" },
  {
    id: "glow",
    find: /\.side\.up \{ opacity: 1; \}(?!\n {4}\.side\.up b)/,
    put: ".side.up { opacity: 1; }\n    .side.up b { color: #ffcc00; text-shadow: 0 0 .3em #ffcc00; }",
  },
  {
    id: "legs",
    find: /\$\{side\.name\} <b>/,
    put: '${side.name} · ${ui.t("score_legs")} ${side.legs} <b>',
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
];

export const fits = ({ find, also }, code) => find.test(code) && (!also || also.find.test(code));

// Where the code changes, from its end to its start, so that no change moves the next one.
export function changesOf({ find, put, also }, code) {
  return [{ find, put }, ...(also ? [also] : [])]
    .map((one) => {
      const { index, 0: old } = one.find.exec(code);
      return { from: index, to: index + old.length, text: one.put };
    })
    .sort((one, other) => other.from - one.from);
}
