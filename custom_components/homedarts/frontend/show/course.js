/*
 * How the music follows the game: a level for what the board shows now, and a cue for what has just
 * happened. It knows neither a sound nor a clock, see conductor.js for both.
 *
 * The closer a leg gets to its end, the more of the band plays; a great visit brings more of it for a
 * while, and a bust takes some away. The end of the leg that decides a match is dark, and before the
 * dart that can win it there is nothing but a heart. Between two legs it plays softly, and where no game
 * is on the board, it comes from next door.
 */

// The three levels that a leg climbs, from its first dart on, and from which part of it the second and the third play.
// Without a game it is "muffled", near the end of a match "dark", and before its last dart "heart".
export const STEPS = ["calm", "grow", "full"];
const [GROWS, FILLS] = [1 / 3, 2 / 3];
// From here on the end of a match is near, see tension() in sayings.py.
const BREATHLESS = 4;
// How long a visit is heard in the music, in milliseconds: a great one or a bust, and the greatest that there is.
const LASTS = 16_000;
const PARTY = 32_000;
// Where nobody throws for so long, the music goes next door, and in the end it goes home.
const IDLES = 60_000;
export const SLEEP = 180_000;
// Whoever takes longer for a dart has gone for a drink.
const AIMS = 20_000;
// The most that one dart can bring, by the kind of count of visitCount() in caller.js, and what games.js calls it.
const DART = { score: { unit: "points", most: 60 }, marks: { unit: "marks", most: 3 } };
// Whoever looks for the right volume while nobody plays hears so much of the band.
const SAMPLE = 12_000;

// What ends a leg, and with it the turn of the band.
const ENDS = ["leg_won", "leg_tied", "match_won", "match_drawn", "drill_finished"];

const within = (step) => Math.min(STEPS.length - 1, Math.max(0, step));
// Whether somebody can throw for something: also in a training game and in the bull-off.
const isOn = ({ mode, winner, draw }) => mode !== "idle" && !draw && winner === null;
const plays = (state) => isOn(state) && !state.won;
// Whether somebody has taken a visit back since.
const isUndone = ({ id, visit }, { told }) => Boolean(told) && (told.visit < visit || (told.visit === visit && !told.facts.some((fact) => fact.id === id)));
const legOf = ({ mode, match, leg }) => `${mode} ${match} ${leg}`;

export class Course {
  // `greatOf(worth)` says how great a visit is, from 0 to 3, see games.js.
  constructor(greatOf) {
    this.greatOf = greatOf;
    // What the board says now, null before it said anything.
    this.current = null;
    // The leg that saw a dart last, null once it is over.
    this.leg = null;
    // When somebody threw a dart or began a game last, null as long as nobody has since the page is there: a tablet
    // that starts at night plays to nobody.
    this.awake = null;
    // How many steps a visit has brought or taken away, and until when, and until when all of the band plays.
    this.settle();
    this.sampled = -Infinity;
    // Until when the evening has a fever, see party-time.js.
    this.fever = 0;
  }

  // What a visit has brought is over; `visit` is the fact of the one that brought it last.
  settle(visit = null) {
    this.lift = { by: 0, until: 0 };
    this.party = 0;
    this.visit = visit;
  }

  // What is new at the board, at a time in milliseconds: its state, the facts since the last one, and whether what
  // was before is over, as after a dart. `first` is the state that a card begins with, which is no news. Returns
  // the cues for what happened, in their order: "bust", "drop" for the greatest visit, "break" for the end of a
  // leg, "win" for that of a match, and "go" where another game begins, somebody throws, or the dart that ended a leg
  // is taken back.
  follow({ current, facts = [], clear = false, first = false }, now) {
    const before = this.current;
    this.current = current;
    const leg = legOf(current);
    if (first || !before) {
      // Somebody may be in the middle of a leg.
      if (plays(current) && (current.progress > 0 || current.darts > 0)) this.leg = leg;
      return [];
    }
    const begins = plays(current) && (before.match !== current.match || before.mode !== current.mode);
    const again = plays(current) && !plays(before) && legOf(before) === leg;
    if (clear || facts.length || begins || again) this.awake = now;
    if (this.visit && isUndone(this.visit, current)) this.settle();
    if (again) this.leg = leg;
    // Another match begins at once, and another leg of it with its first dart.
    if ((begins || (clear && current.darts > 0)) && this.leg !== leg) {
      this.leg = leg;
      this.settle();
    }
    const cues = begins || again || (clear && current.darts > 0) ? ["go"] : [];
    for (const fact of facts.filter(({ type }) => type === "visit")) {
      const great = this.greatOf(fact.worth);
      if (fact.bust) {
        this.settle(fact);
        this.lift = { by: -1, until: now + LASTS };
        cues.push("bust");
      } else if (great > 0) {
        this.visit = fact;
        if (great < 3) this.lift = { by: 1, until: now + LASTS };
        else {
          this.drop(now);
          cues.push("drop");
        }
      }
    }
    const ends = facts.filter(({ type }) => ENDS.includes(type)).map(({ type }) => type);
    if (!ends.length) return cues;
    this.leg = null;
    this.party = 0;
    // Nobody cheers for a machine.
    const won = ends.includes("match_won") && !current.winnerIs?.bot;
    return [...cues.filter((cue) => cue === "go"), won ? "win" : "break"];
  }

  // Whether a leg has begun and goes on.
  get goesOn() {
    const { current, leg } = this;
    return Boolean(current) && plays(current) && leg === legOf(current);
  }

  // Whether a match is on the board whose next leg waits for its first dart.
  get waits() {
    return Boolean(this.current) && isOn(this.current) && !this.goesOn;
  }

  // Whether nobody has thrown for so long that nobody is there, or not at all.
  sleeps(now) {
    return this.awake === null || now - this.awake >= SLEEP;
  }

  // Whether somebody aims at a great visit: two darts are triples, or as good as two of them, and the third one can make
  // it 140 or more, or seven marks. A dart that is there, taken back or corrected says so by itself.
  hopes(now) {
    const { current, greatOf } = this;
    if (!this.goesOn || current.darts !== 2 || now - this.awake >= AIMS) return false;
    const { count, remaining, visit } = current;
    const dart = DART[count?.kind];
    if (!dart) return false;
    const { unit } = dart;
    const value = count[count.kind];
    const two = visit.split(" ").every((bed) => bed.startsWith("T")) || greatOf({ unit, value }) > 0;
    return two && greatOf({ unit, value: value + Math.min(dart.most, remaining ?? Infinity) }) > 1;
  }

  // Somebody has switched the music on or changed its volume at that time, and wants to hear it.
  sample(at) {
    if (!(at > this.sampled)) return;
    this.sampled = this.awake = at;
  }

  // All of the band for a while, as a moment of a skin can ask for it.
  drop(now) {
    this.party = now + PARTY;
  }

  // Whether all of the band plays now, whatever the leg says: after the greatest visit that there is, and for as long as
  // the evening has a fever and a match is on the board.
  parties(now) {
    return now < this.party || (now < this.fever && (this.goesOn || this.waits));
  }

  // How much of the band plays now. `asked` is the level that a skin wants, undefined where it leaves that to us. No
  // skin has a say before the dart that can win a match, nor where nobody has thrown for a while.
  level(now, asked) {
    const { awake, current, lift } = this;
    const pause = now - awake >= IDLES;
    const wish = pause ? undefined : asked;
    if (wish === "heart" || (current?.stakes === "match" && plays(current))) return "heart";
    if (this.parties(now)) return "full";
    if (wish) return wish;
    if (!this.goesOn || pause) return now - this.sampled < SAMPLE ? "grow" : this.waits && !pause ? "calm" : "muffled";
    if (current.closes && current.tension >= BREATHLESS) return "dark";
    const step = current.progress < GROWS ? 0 : current.progress < FILLS ? 1 : 2;
    return STEPS[within(step + (now < lift.until ? lift.by : 0))];
  }
}
