/*
 * The finale of a match: once everything about the winner is over, the picture, the call, the crowd, whatever plays, the
 * surprises of the evening take a bow (tricks/bows.js). The board says after which match there are enough new ones
 * (fever.py). It is the last thing to come and the first to go: a dart, a tap or another game ends it, and where a
 * film or a skin has celebrated the match, there is none.
 *
 * The award for whoever came last (tricks/award.js) waits for the same, and comes before them.
 */

// The surprise that is the award.
export const AWARD = "last_place";

// The glow and the confetti of the card have so long for themselves, and nobody waits longer than that for the caller,
// in milliseconds.
const [FIRST, LATEST] = [3500, 20_000];
const LOOKS = 250;
// The band plays that long for the winner alone. A longer piece goes on while the others bow.
const TURN = 5000;
// So many of them take a bow, and with fewer than that there is none.
const [MOST, LEAST] = [8, 3];

// The surprises of the evening that this screen `wants`, each of them once, the newest last.
export function castOf({ tricks = [], players = [] }, { wants, titleOf }) {
  const found = new Map();
  for (const one of tricks) {
    const fact = { ...one, type: "trick" };
    if (!wants(fact)) continue;
    found.delete(one.trick);
    found.set(one.trick, { fact, title: titleOf(fact), wears: players.find(({ key }) => key === one.key)?.dart });
  }
  return [...found.values()].slice(-MOST);
}

export class Finale {
  // `show` is that of the scoreboard, `card` what it takes from the cards.
  constructor(show, card) {
    this.show = show;
    this.card = card;
    this.won = null;
    this.award = null;
    this.clock = null;
    // Since when the band plays.
    this.began = null;
  }

  // Somebody has won the match.
  comes(won) {
    this.drop();
    const { time } = this.show;
    if (time.party.finale !== won.id || !time.bows || time.rule(won) !== "full") return;
    Object.assign(this, { won, since: Date.now(), began: null });
    this.look();
  }

  // There is an award as well: with the winner, or once the darts are pulled.
  gives(award) {
    clearTimeout(this.clock);
    if (!this.won) Object.assign(this, { since: Date.now(), began: null });
    this.award = award;
    this.look();
  }

  // Until the stage and the voice are free, and the winner had the band.
  look = () => {
    const { award, since, show, won } = this;
    const { stage, time } = show;
    const waited = Date.now() - since;
    if (time.fanfare) this.began ??= Date.now();
    // The award is told with the takeout, so the others wait for that, but not for ever.
    const early = !award && time.awaits;
    if (waited > LATEST + (early ? FIRST : 0) || !(award ? time.mayStay : time.bows) || document.visibilityState === "hidden") {
      this.drop();
      return;
    }
    if (waited < (early ? LATEST : FIRST) || stage.playing || time.talks || (time.fanfare && Date.now() - this.began < TURN)) {
      this.clock = setTimeout(this.look, LOOKS);
      return;
    }
    this.drop();
    if (!award) {
      this.play(won);
      return;
    }
    stage.follow({ facts: [award], clear: false });
    if (won) this.comes(won);
  };

  play({ id, winners }) {
    const { card, show } = this;
    const { stage, time } = show;
    const figures = castOf(time.evening, { wants: (fact) => time.wants(fact), titleOf: (fact) => card.escapeHtml(show.titleOf(fact)) });
    if (figures.length < LEAST) return;
    const { names } = time;
    const name = winners.map((seat) => names[seat] ?? "").filter(Boolean).join(" & ");
    const [face = null] = winners.length === 1 ? time.faces(winners) : [];
    const winner = { name: card.escapeHtml(name), wears: time.dartOf(winners[0]), face: face && card.escapeHtml(face) };
    const answer = time.stickers.bows({ figures, winner, title: card.escapeHtml(show.t("party_bows")) }, { styles: card.styles, still: time.calm || stage.slow });
    stage.start({ fact: { id, type: "finale" }, answer, otherwise() {} });
    time.takesBow();
  }

  // Somebody plays on, maybe from another screen: nobody bows over the next match.
  ends() {
    const { stage } = this.show;
    this.drop();
    const { type, trick } = stage.playing?.fact ?? {};
    if (type === "finale" || trick === AWARD) stage.clear("dart");
  }

  drop() {
    clearTimeout(this.clock);
    this.won = null;
    this.award = null;
  }
}
