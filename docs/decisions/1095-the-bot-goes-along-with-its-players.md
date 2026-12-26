---
description: "Why the bot that adapts follows the last visits of its players instead of the score, and why a weak bot steps closer to the board."
---

# The bot goes along with its players

- Status: accepted
- Date: 2026-12-26

## Context

The bot played a level that somebody had to choose, a 3-dart average from 20 to 120. Whoever had never kept statistics didn't know theirs, and the weakest bot was too good for somebody who throws for the first time. A level that fits in the first leg no longer does an hour later: players warm up, and they get tired. And a bot that only scatters more than level 20 never finishes: with double out, one leg of ten took it more than 270 visits.

## Options

1. **Follow the score:** a bot that is ahead plays worse, and one that is behind better. Close legs every time, and nobody has won one: the bot misses on purpose, which players notice.
2. **Follow the statistics:** the level is the recent average of the player, as *At my level* had it. Right for a whole evening, blind for the evening itself, and nothing for a guest.
3. **Follow the visits:** after each of them, the bot takes how well its players throw now as its level, and gives its best there.

For a bot that never finishes: play without double out, let the double count from a wider ring, or step closer to the board.

## Decision

Option 3. `form.py` works out the form of a player from each visit, in two memories, a short and a long one, so that two good visits show and a single 180 doesn't. The points, the doubles and the marks of Cricket are skills of their own. It starts from the statistics, and the evening keeps it ([1040](1040-the-integration-remembers-the-evening.md)). `rival.py` takes the middle of the players and never sees the score. Its mood, a level a little below or above, decides how often it wins, and good and bad spells of its own keep the end open.

Against darts that miss on purpose, the form never falls below three quarters of what a player has shown, and near the end of a leg the bot slackens only half as fast.

The form of a weak player looks better than the player is, as no visit brings less than nothing. `form.py` takes that off, more of it in Cricket, so that players of every level win about as often.

A bot below level 20 steps closer to the board once it gets nowhere, one step with each visit, as people do with a child. The scoreboard says so in a banner, large enough to read from the oche, and that the players may, too: the rules of the leg stay those that everybody chose, and nothing happens in secret. One that adapts does it only while its players get nowhere either, and takes half a step at most, a whole one as a challenge. With as many steps as the others, it was even for somebody who steps closer with it, and won nearly nine legs of ten against a real beginner who stays at the line, which is how most will play.

## Consequences

- *Practice bot level* changes by itself while the bot adapts; it is what it plays now.
- A stranger who can play 60 wins about two of three first legs, one who can play 90 eight of ten, as the bot begins carefully. From the second leg on, it is even. A stranger who hides what they can wins most legs of the first evening; nobody could tell.
- For somebody who throws for the first time, the moods lie closer together, 56, 50 and 36 % of the legs, as the double at the end is luck, and the bot can't play below level 5. Below level 8, it wins more than every second leg.
- Every number is one of a simulation, `tests/duels.py`: whoever changes one has to play the legs again.
- The caller, the surprises and skins hear of it by two facts, `bot_pace` and `bot_closer`, and by the attribute `bot`.
