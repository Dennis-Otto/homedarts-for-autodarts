### Features

- **A restart of Home Assistant in the middle of a visit keeps its darts.** The player goes on with the same score, with corrections and darts entered by hand, also at a dartboard without Autodarts, and the bot goes on with its visit. A dart that lands while Home Assistant restarts counts as well. Until now, the darts counted for the training but not for the game.
- **A player who has to go home can leave a tournament.** The new action `homedarts.withdraw_player` takes the player out, and the others play on: the matches still to come go to the opponents without a dart, and no statistic counts them. Until now, somebody had to throw for that player, or the tournament had to stop.
- **A wrong last dart no longer decides a tournament match for good.** When the board saw it in the wrong bed, *Undo* takes the visit and the result back until the first dart of the next match. Correct the dart, and the match goes on.

### Bug fixes

- **A session that ended while Home Assistant was off is announced to your automations.** Its end, and that of its game, came before the automations listened.
- **The expected end of a tournament on several boards** no longer counts on a board that was deleted from Home Assistant.
