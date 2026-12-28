/*
 * The meter of the evening on the scoreboard: a thin line in the gap below the heading, which nothing has to make
 * room for. A spark runs up the edge from the darts to its end, which grows by what the visit brought, and a pill
 * there says why. Once it is full, the next dart lights the fever: the line burns down in sixty seconds, the edge of the
 * card glows, and nothing lies over the scores.
 *
 * All that moves is moved by the graphics card alone (transform and opacity). Whoever asked for less motion, and a
 * device that can't keep up, gets the line, the words and a glow that stands still.
 */

// How long a fever lasts, see fever.py, how long the pill stays that says why, and the way of the spark, in
// milliseconds.
const BURNS = 60_000;
const SAYS = 4000;
const FLIES = 850;
// A line that grew waits so long for what it grew by, as a look draws the game before anything else.
const HESITATES = 500;
// From here on, the end of the line breathes: the next ones may fill it.
const NEAR = 0.85;
const SPARKS = 4;

// Written for Chrome 85 as well, which knows neither inset nor :is().
export const PARTY_CSS = `
  .scoreboard > header.parties { position: relative; }
  /* The gap of the scoreboard is as high as this, see SCOREBOARD_CSS. */
  .party-line {
    --m: 0; position: absolute; z-index: 4; left: 0; right: 0; top: 100%; height: clamp(12px, 2cqi, 24px); pointer-events: none; direction: ltr;
  }
  .party-way {
    position: absolute; left: 0; right: 0; top: 50%; height: clamp(4px, .5cqi, 8px); transform: translateY(-50%); overflow: hidden; border-radius: 99px;
  }
  /* The part that is empty, without color-mix, which would make nothing of it in an older browser. */
  .party-way::before { content: ""; position: absolute; top: 0; right: 0; bottom: 0; left: 0; background: var(--ad-text); opacity: .16; }
  .party-fill, .party-end { position: absolute; top: 0; right: 0; bottom: 0; left: 0; transform: translateX(calc((var(--m) - 1) * 100%)); transition: transform .7s cubic-bezier(.2,.9,.3,1); }
  .party-fill { border-radius: 99px; background: linear-gradient(90deg, #ff7a00, #ffb300 60%, #ffd60a); }
  .party-end i {
    position: absolute; right: -9px; top: 50%; width: 18px; height: 18px; margin-top: -9px; border-radius: 50%; opacity: .9;
    background: radial-gradient(circle, #fff3b0 0 16%, #ffc400 34%, rgba(255, 150, 0, .35) 55%, transparent 70%);
  }
  .party-line.empty .party-end { opacity: 0; }
  .party-line.near .party-end i, .party-line.full .party-end i { animation: party-breath 1.4s ease-in-out infinite alternate; }
  /* In small steps, as a line that moves with every frame would keep the graphics card at work for the whole minute. */
  .party-line.hot .party-fill, .party-line.hot .party-end { transition: transform var(--burns) steps(240); }
  .party-word {
    position: absolute; top: 50%; left: calc(var(--m) * 100%); transform: translate(calc(var(--m) * -100%), -50%); box-sizing: border-box; max-width: 100%;
    padding: .2em .8em; border-radius: 99px; font-size: clamp(13px, 1.5cqi, 26px); font-weight: 700; line-height: 1.25; white-space: nowrap; overflow: hidden;
    text-overflow: ellipsis; font-variant-numeric: tabular-nums; color: #1d1500; background: #ffd60a; box-shadow: 0 2px 8px rgba(0, 0, 0, .35);
    opacity: 0; transition: opacity .25s;
  }
  .party-word.said { opacity: 1; }
  .party-line.full .party-word, .party-line.hot .party-word { left: 50%; transform: translate(-50%, -50%); }
  /* A phone lying down has a gap that is lower, and the keys right below it. */
  @media (max-height: 500px) and (orientation: landscape) { .party-line { height: 8px; } .party-word { padding-block: 0; font-size: 12px; } }
  .party-spark {
    position: absolute; z-index: 4; left: -10px; top: -10px; width: 20px; height: 20px; border-radius: 50%; pointer-events: none; opacity: 0;
    background: radial-gradient(circle, #fff 0 12%, #ffe27a 28%, #ffab00 44%, rgba(255, 122, 0, .4) 58%, transparent 70%);
  }
  /* One picture that only gets lighter and darker, once in five seconds. */
  .party-glow {
    position: absolute; top: 0; right: 0; bottom: 0; left: 0; z-index: 2; overflow: hidden; border-radius: inherit; pointer-events: none; transition: opacity .8s;
  }
  .party-glow::before {
    content: ""; position: absolute; top: 0; right: 0; bottom: 0; left: 0; border-radius: inherit;
    box-shadow: inset 0 0 0 clamp(2px, .3cqi, 5px) #ffc400, inset 0 0 var(--ad-pad) calc(var(--ad-pad) * .3) rgba(255, 170, 0, .8);
    animation: party-breath 2.5s steps(24) infinite alternate;
  }
  .party-glow.gone, .party-glow.yields { opacity: 0; }
  @keyframes party-breath { from { opacity: 1; } to { opacity: .45; } }
  /* Each spark is a strip as high as the card, with the spark at its lower end. They rise on one side at a time and
     then rest, so that a graphics card never has to draw the scores between them again. */
  .party-glow i { position: absolute; top: 0; bottom: 0; width: clamp(5px, .7cqi, 11px); transform: translateY(0); opacity: 0; animation: party-rises 12s linear var(--after) infinite; }
  .party-glow i::after { content: ""; position: absolute; bottom: 0; left: 0; width: 100%; padding-top: 100%; border-radius: 50%; background: #ffe27a; }
  @keyframes party-rises { 0% { opacity: 0; } 2% { opacity: 1; } 14% { opacity: .8; } 20%, 100% { opacity: 0; transform: translateY(-100%); } }
  .party-still * , .party-still::before { animation: none !important; transition: none !important; }
  @media (prefers-reduced-motion: reduce) { .party-line *, .party-glow::before { animation: none !important; transition: none !important; } .party-glow i { display: none; } }
`;

const made = (tag, className, parent) => {
  const element = document.createElement(tag);
  element.className = className;
  parent.append(element);
  return element;
};

export class Party {
  // `show` is that of the scoreboard, `card` what it takes from the cards.
  constructor(show, card) {
    this.show = show;
    this.card = card;
    this.line = null;
    this.glow = null;
    // How full the line is drawn, what the last visit brought as long as nobody has seen it, and when the fever ends
    // that burns.
    this.share = 0;
    this.gain = null;
    this.burns = 0;
    // The clocks of the line that grows, of the pill, of the seconds and of the glow that goes.
    this.rising = this.reading = this.ticking = this.fading = null;
  }

  // What this screen knows of the party, see party-time.js.
  get party() {
    return this.show.time.party;
  }

  // Whether nothing may move.
  get still() {
    return this.show.time.calm || this.show.stage.slow;
  }

  // A second screen has no line, nor has one whose skin draws the meter itself.
  get shows() {
    const { party, show } = this;
    return party.on && party.awake && !show.time.only && !show.time.draws("meter");
  }

  // With each update of the card.
  draw() {
    if (!this.shows) {
      this.off();
      return;
    }
    const { party } = this;
    if (!this.line) this.stand();
    if (party.hot) {
      if (this.burns !== party.ends) this.burn();
      this.gleam();
      return;
    }
    if (this.burns) this.ends();
    const { meter } = party;
    if (meter > this.share) this.rising ??= setTimeout(() => this.fill(), HESITATES);
    else if (meter < this.share) this.fill();
  }

  // The line, as full as it is now.
  stand() {
    const { board } = this.show.time.parts;
    const header = board.querySelector("header");
    header.classList.add("parties");
    this.line = made("div", "party-line", header);
    const way = made("div", "party-way", this.line);
    const label = this.show.t("party_meter");
    for (const [name, value] of Object.entries({ role: "meter", "aria-label": label, "aria-valuemin": 0, "aria-valuemax": 100 })) way.setAttribute(name, value);
    const fill = made("div", "party-fill", way);
    const end = made("div", "party-end", this.line);
    made("i", "", end);
    const word = made("div", "party-word", this.line);
    word.setAttribute("aria-hidden", "true");
    word.append("");
    this.parts = { header, way, fill, end, word };
    this.fill();
  }

  fill() {
    clearTimeout(this.rising);
    this.rising = null;
    if (!this.line) return;
    const { meter, full } = this.party;
    this.share = meter;
    this.mark(meter);
    const { classList } = this.line;
    classList.toggle("empty", meter === 0);
    classList.toggle("near", meter >= NEAR && !full);
    classList.toggle("full", full);
    classList.toggle("party-still", this.still);
    if (!this.reading) this.rest();
  }

  mark(share) {
    this.line.style.setProperty("--m", share);
    this.parts.way.setAttribute("aria-valuenow", Math.round(share * 100));
  }

  // What the pill says when nobody needs a reason any more.
  rest() {
    this.reading = null;
    if (this.party.full) this.say(this.show.t("party_full"));
    else this.parts.word.classList.remove("said");
  }

  say(words) {
    const { word } = this.parts;
    // The seconds change the text itself: a new one would make the browser look at the styles of the whole card again.
    word.firstChild.data = words;
    word.classList.add("said");
  }

  // What a visit brought. It shows behind whatever plays for the visit itself.
  warm(facts) {
    const { card, show } = this;
    const { time } = show;
    const gain = this.line && card.gainOf(facts, { t: time.t, wants: (fact) => time.wants(fact), titleOf: (fact) => show.titleOf(fact), greatOf: card.greatOf });
    if (!gain) return;
    this.gain = gain;
    clearTimeout(this.rising);
    this.rising = null;
    if (!show.stage.playing) this.rests();
  }

  // Nothing plays on the stage any more.
  rests() {
    const { gain, party } = this;
    this.gain = null;
    // Somebody has taken the visit back since, or the fever has begun with the next dart.
    if (!gain || !this.line || party.hot || party.meter <= this.share) return;
    const spark = this.still ? null : this.fly();
    clearTimeout(this.rising);
    this.rising = setTimeout(() => {
      spark?.remove();
      this.fill();
      this.why(gain);
    }, spark ? FLIES : 0);
  }

  // The spark: from the darts to the left edge of the card, up beside the scores and along the line to its end.
  // Returns nothing where the browser can't move it.
  fly() {
    const { board, main } = this.show.time.parts;
    const visit = board.querySelector(".visit:not([hidden])") ?? main;
    const [box, from, way] = [board, visit, this.parts.way].map((part) => part.getBoundingClientRect());
    const spark = made("i", "party-spark", board);
    if (typeof spark.animate !== "function") {
      spark.remove();
      return null;
    }
    const at = (x, y, more) => ({ transform: `translate(${(x - box.left).toFixed(1)}px, ${(y - box.top).toFixed(1)}px)`, ...more });
    const [edge, low, high] = [(box.left + from.left) / 2, from.bottom - Math.min(40, from.height / 2), way.top + way.height / 2];
    spark.animate(
      [
        at(from.left + 24, low, { opacity: 0, easing: "ease-in" }),
        at(edge, low, { opacity: 1, offset: 0.15, easing: "ease-in" }),
        at(edge, high, { opacity: 1, offset: 0.7, easing: "ease-out" }),
        at(way.left + way.width * this.share, high, { opacity: 1 }),
      ],
      { duration: FLIES }
    );
    return spark;
  }

  // Why the line has grown. A visit like any other only makes it longer.
  why({ heat, why }) {
    if (!why) return;
    this.say(this.card.fill(this.show.t("party_gain"), { heat, why }));
    clearTimeout(this.reading);
    this.reading = setTimeout(() => this.rest(), SAYS);
  }

  // The fever: from now on, the line burns down.
  burn() {
    const { line, party } = this;
    this.settle();
    this.burns = party.ends;
    this.share = 0;
    line.classList.remove("empty", "near", "full");
    line.classList.add("hot");
    line.classList.toggle("party-still", this.still);
    line.style.setProperty("--burns", "0s");
    this.mark(party.left / BURNS);
    if (!this.still) {
      // From here on it moves by itself.
      line.getBoundingClientRect();
      line.style.setProperty("--burns", `${party.left}ms`);
      line.style.setProperty("--m", 0);
    }
    this.tick();
  }

  // The glow of the fever: not in the quiet hours, which may begin in it, and out of the way of a dart that can win the
  // match, whose heart beats at the same edge.
  gleam() {
    const { night, decides } = this.show.time;
    if (night) this.dark();
    else if (!this.glow || this.glow.classList.contains("gone")) this.shines();
    this.glow?.classList.toggle("yields", decides);
  }

  // The edge of the card in gold, with sparks that rise.
  shines() {
    const { board } = this.show.time.parts;
    this.dark();
    this.glow = made("div", `party-glow${this.still ? " party-still" : ""}`, board);
    this.glow.setAttribute("aria-hidden", "true");
    for (let index = 0; index < SPARKS && !this.still; index += 1) {
      const spark = made("i", "", this.glow);
      const side = index % 2 ? "right" : "left";
      Object.assign(spark.style, { [side]: `${2 + ((index * 5) % 9)}px` });
      spark.style.setProperty("--after", `${(index % 2) * 6 + (index >> 1) * 0.5}s`);
    }
  }

  // The seconds that are left.
  tick() {
    const { left } = this.party;
    if (!left) return;
    this.say(this.card.fill(this.show.t("party_burns"), { seconds: Math.ceil(left / 1000) }));
    const { style } = this.line;
    if (this.still) style.setProperty("--m", left / BURNS);
    this.parts.way.setAttribute("aria-valuenow", Math.round((100 * left) / BURNS));
    this.ticking = setTimeout(() => this.tick(), left % 1000 || 1000);
  }

  // It is over, or the dart that began it was none.
  ends() {
    this.settle();
    this.line.classList.remove("hot");
    this.fill();
  }

  // Nothing of it goes on. The glow fades.
  settle() {
    for (const clock of [this.rising, this.reading, this.ticking, this.fading]) clearTimeout(clock);
    Object.assign(this, { rising: null, reading: null, ticking: null, gain: null, burns: 0 });
    this.glow?.classList.add("gone");
    this.fading = setTimeout(() => this.dark(), 800);
  }

  dark() {
    clearTimeout(this.fading);
    this.glow?.remove();
    this.glow = null;
  }

  // The card leaves the page, or has no party any more.
  off() {
    if (!this.line) return;
    this.settle();
    this.dark();
    this.parts.header.classList.remove("parties");
    this.line.remove();
    this.line = null;
  }
}
