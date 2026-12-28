---
description: "Why the integration keeps a party of several short games itself, beside the tournament, and which rules its points and its players follow."
---

# A party is a series of games on the board

- Status: accepted
- Date: 2026-12-28

## Context

A mixed group wants to play an evening together: several short games, everybody in each of them, and a winner in the end. A tournament is something else, as it finds the best at one game, two at a time. A skin showed how well a party works, and where a skin ends: its points were on one device only, and a game was missed when that screen was off.

## Options

1. **The evening remembers who came where,** and each skin adds the points up. Little to build, but the next game, the players who come and go and the ceremony stay with each skin, differently in each.
2. **A fifth format of the tournament.** The pause, the undo and the restart are there. But every match of a tournament has two players and one game, its table counts matches and legs, and its settings, its texts and the cards say so in many places.
3. **A director of its own beside the tournament,** which sets the practice game up in the same way.

## Decision

Option 3: `series.py`, with the class `SeriesDirector`. In the code, it is a series, as `party` was taken by the party games and by the meter of an evening; everybody else reads *Party*.

- **Every match says who came where.** The places belong to the practice game and to every match (`standing.py`), not to the party, so that automations and skins have them as well.
- **The points are few and easy to add up:** 3, 2 and 1 among up to four players. From five on, there is one for everybody behind you, as a third of the room would go home with nothing otherwise. Whoever is last gets none.
- **The last game counts double.** Otherwise the winner is known before it too often, with two players and three games in every second party.
- **The table is never stored, it is the sum of the games.** So it can't disagree with them after an undo, a game that was left out or somebody who left. What a last game is worth follows from the list as well.
- **Every game ends.** Where the rules have no last round, a party sets one, and the places decide.
- **Level at the top, three darts each decide,** as a game of its own at the end of the list. A game that is level inside a party is not played on: the players share the place. In a match of its own, nothing changes.
- **Whoever comes late begins with the points of whoever is last then,** and whoever leaves keeps theirs. With none, somebody who comes late could only lose.
- **Everybody has a number that stays,** by which a guest is called, however often the order changes.
- **A party does nothing to a game that somebody else has begun.** It waits, without a clock, until somebody goes on with it.
- **The practice settings come back** after the party, as after a tournament. What somebody has chosen since goes before them: another game with other players, or a single setting.
- **A name is one person for the whole party,** also of somebody who waits or has gone home. The bot keeps its own as well, unless somebody comes who has it.
- **The bot plays along and can't win.** It fills an evening for two, and a crown is for somebody who is there.
- **Every screen shows the party from the sensor alone.** So a tablet that is switched on during a pause or after the end shows the same table as the one at the board. Only what a screen has seen is its own: the ceremony is for those who were there, and closing the final table counts for one screen.

## Consequences

- A board plays a party or a tournament, and a party has one board. Guests of a party would need an answer to who *Player 2* is on another board.
- `tests/test_random_parties.py` plays parties in which people come and go, games are left out, results are undone and the board restarts, and holds the table to a referee that knows only the rules of [the games page](../games.md#party).
- A new game needs its places in `stands()` of its mode, and for a party its number of rounds in `rounds_of()` where it has no last one.
- There is one sensor and no button, number or select for the party. The screens for it use the actions, as the ones for a new game do.
