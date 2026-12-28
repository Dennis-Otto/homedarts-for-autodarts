/*
 * The second screen shows nothing but the big moments. Where no film plays, it has no
 * scoreboard around the glow and the confetti that says what they are for: these words do.
 */

const WORDS = 4000;

// The large word of a moment, the small one, and the seats whose face belongs to it, or null for a moment without words.
// Whoever is out has no face here.
function wordsOf(fact, { names, t, greatOf, worthText }) {
  const name = names[fact.seat] ?? "";
  const winners = (fact.winners ?? []).map((seat) => names[seat]).filter(Boolean).join(" & ");
  if (fact.type === "match_won") return [winners || t("winner"), winners ? t("winner") : "", fact.winners ?? []];
  if (fact.type === "leg_won") return [t("game_shot"), winners, fact.winners ?? []];
  if (fact.type === "player_out") return [name, t("out"), []];
  const whole = fact.type === "visit" && fact.beds.length === 3 && !fact.bust;
  return whole && greatOf(fact.worth) ? [worthText(fact.worth, t), name, [fact.seat]] : null;
}

const WORDS_CSS = `
  .words {
    position: absolute; inset: 0; display: grid; place-content: center; justify-items: center; text-align: center; gap: .1em;
    font: 900 18vmin/1.05 system-ui, sans-serif; color: #fff; overflow-wrap: anywhere; animation: words-in .35s ease-out;
  }
  .words .faces { display: flex; justify-content: center; gap: 3vmin; margin-bottom: 2vmin; }
  .words .faces img { width: 38vmin; height: 38vmin; box-sizing: border-box; border: .8vmin solid #ffd60a; border-radius: 50%; object-fit: cover; }
  .words small { font-size: .4em; font-weight: 700; color: #ffd60a; }
  @keyframes words-in { from { opacity: 0; transform: scale(1.4); } }
  @media (prefers-reduced-motion: reduce) { .words { animation: none; } }
`;

export function words(fact, said) {
  const found = wordsOf(fact, said);
  if (!found) return undefined;
  return {
    over: "card",
    ms: WORDS,
    beside: true,
    mount({ root, room }) {
      const sheet = document.createElement("style");
      sheet.textContent = WORDS_CSS;
      root.append(sheet);
      const [large, small, seats] = found;
      const texts = [large, small].map((text, index) => {
        const shown = document.createElement(index ? "small" : "b");
        shown.textContent = text;
        return shown;
      });
      const box = document.createElement("div");
      box.className = "words";
      const faces = said.faces(seats).map((face) => Object.assign(document.createElement("img"), { src: face, alt: "" }));
      if (faces.length) {
        const row = document.createElement("div");
        row.className = "faces";
        row.append(...faces);
        box.append(row);
      }
      box.append(...texts);
      room.append(box);
      return {};
    },
  };
}
