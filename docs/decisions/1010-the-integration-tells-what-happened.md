---
description: "Why the integration tells what every dart, visit and leg did, from the start of a visit, and the cards no longer compare states for it."
---

# The integration tells what happened in a game, once for everybody

- Status: accepted
- Date: 2026-12-23

## Context

The cards worked out what happened by comparing two states of the board: a visit was complete when three darts appeared, a leg was won when `won` turned true. The skins of [#1007](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/1007) need much more of that, such as who lost a life by whom, and each skin would have built a guess of its own.

A review played every game by chance and compared what two states tell with what happened:

- **A visit entered as its score** begins and ends in one step. Home Assistant sends both states in one message, so a card only sees the last one: all 257 busts and checkouts entered so were missed, and a 180 was neither called nor celebrated.
- **A takeout that comes with the next dart** hides the end of a visit: in Killer, 929 of 4,037 lost lives were missed or blamed on the wrong player.
- **A new leg** looks like scores that fell: 324 halved scores in Halve-It that nobody halved, beside 256 real ones.
- **Some things leave no trace at all:** the target of a dart that has landed, a leg that ends in a tie, and that a dart of Killer or Cut-Throat made somebody else win.

## Options

1. **Events of the board.** They come once, but the event entity has one state: of two events in one step, a card sees the last one, and a card that opens later sees none of the current visit.
2. **Better comparisons in the card,** with the number of the leg and of the visit in the state. They remove the false events of a new leg, but not what two states never held.
3. **A journal in the state,** which the integration works out itself.

## Decision

Option 3. *Practice remaining score* carries `moments`, the last 20 facts of the games on the board, which the recorder leaves out. [The documentation](../entities.md#what-the-last-visits-did) lists them.

- **From the start of the visit, never from two states.** The rules work out a visit from its start and its darts without booking it. The facts are what they make of the first, the second and the third dart, and what the takeout decides. A correction, an undo, a poll, the keypad and a restart are therefore the same case: the darts of the visit, whatever brought them.
- **A fact never changes.** It goes when a correction or a later dart makes it untrue, such as a bust after a *Gotcha*, and what is true instead gets a new number. An undo brings the facts back as they were before the visit was booked.
- **The numbers grow for ever.** They are the time in milliseconds, or one more than the last. A plain counter would fall behind what an open tablet has seen after a power cut, with a backup that comes back or with a board set up anew, and the tablet would then miss everything up to the old number.
- **The facts of the current visit are always complete,** also beyond the twenty, since a scoreboard shows what the visit has done until the darts are pulled.
- **A fact stands for itself.** It names seats, beds and targets in words that need no look at the game, as the board can play another one by the time somebody reads it. `25` and `BULL` mean different things in the attributes of the games; in a fact, `any_bull` is either bed and `BULL` the bullseye.
- **A fact comes with the state that shows it, and with the event of the same name.** So a leg that the last round decides is won at the takeout, not with the last dart.
- **The rest that two states can't tell** is an attribute beside the journal: `result`, `leg`, `visit_id`, `starter`, `last_leg`, `stakes` and `key` for each player. Every attribute from before keeps its name and its meaning.

- **What the next dart can decide,** in `stakes`, comes from the rules as well: they play the beds that can win the leg after the darts of the visit. Each game names those few, and only once the leg is that far, since trying all 63 beds after every dart would cost more than ten times as much. The test does try them all.

The scoreboard's own caller and its celebrations read the journal, and compare states only between games and where there is no journal.

## Consequences

- A new game says in `decisive`, or a party game in `deciding` and `best`, which beds can win a leg, and the test tries every bed against it.
- A new rule of a game that does something besides scoring says so in `effects` of its game, with a test in `tests/test_facts.py`, where a second, simple way works out the facts of every game played by chance.
- The state grows by about 2 KB, and what a card gets with a dart from some 150 bytes to 1.4 KB, of which about 50 bytes go over the connection where it is compressed. Working it out takes about 0.15 ms on a PC, and `stakes` less than 0.05 ms, at most half a millisecond at the end of a leg of Wild Mouse.
- The match is celebrated and called with the dart that decides it, no longer a second time at the takeout.
- Another fact or another field can be added at any time. A name or a meaning that changes breaks whoever reads it, so that is a decision of its own.
