---
description: "Why a tournament match can be the best of a number of legs, why only a match of a table can end in a draw, and how the points of the tables are set."
---

# Tournament matches as the best of a number of legs, with draws in the tables

- Status: accepted
- Date: 2026-12-19

## Context

Every tournament match was the first to a number of legs or sets, and a table gave 2 points for a win and none for a loss. A club that plays a league asked for matches of a fixed number of legs, the best of 4 with many players and the best of 6 with fewer, which can end level, and for a point for such a draw ([#854](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/854)). The club plays legs only, no sets. A knockout needs a winner of every match to go on, and the ratings, the head-to-head records and the profiles counted only matches with a winner.

## Options

1. **Draws in every format,** with a bull-off or a deciding leg wherever a winner is needed. The knockout would need a second way to decide a level match, and a drawn match would have to say which of its players goes on.
2. **Draws in the practice game,** for every match of two players. A match outside a tournament has no table that gives a draw its worth, and the history, the voice and the cards would show draws that rank nothing.
3. **Draws only where a table ranks the players,** in the round robin and the groups of *Groups and knockout*, and a deciding leg in every knockout match.

## Decision

Option 3.

- **The best of a number of legs** belongs to the tournament: `best_of`, from 2 to 21, plays every match in legs, one set to win `best_of // 2 + 1` legs, and 0 plays the legs and sets as before. There is no best of 1, which is a match of one leg; the setting steps from 0 to 2.
- **A draw** comes when both players are one leg short of winning after all the legs of an even best of, in a match of a table. The practice game ends it with `match_drawn` instead of `match_won` and `game_ended` with the reason `drawn`, and the tournament books the match with `draw: true` and without a winner or a loser.
- **A knockout match of an even best of plays a deciding leg,** in the knockout, in the knockout after the groups and in a double elimination, so it ends like the first to `best_of // 2 + 1`.
- **The points of the tables** are the tournament's: 2, 1 and 0 for a win, a draw and a loss by default, from 0 to 10 each. A win is worth more than a loss and a draw from a loss to a win; the start refuses other points, and stored points that break this order fall back to the defaults. The tie-breakers stay as they were, with the points of a draw in the matches among the level players.
- **What a draw counts for elsewhere:** a match played for both players and won by neither in the profiles, no change of the head-to-head records, and half a win in the ratings, as in Elo.

## Consequences

- A stored tournament from before keeps working: without `best_of` or points it plays the legs and sets and the points of before, and a stored draw that its format cannot have is no result.
- The cards, the caller, the voice and the practice caller blueprint say a draw in their own words; a voice pack has no sound for it, so the engine speaks it.
- A draw outside a tournament, or in a knockout, needs a decision of its own, with a way to rank or to decide a level match there.
