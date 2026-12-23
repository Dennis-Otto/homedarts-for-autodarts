### Features

- **A restart of Home Assistant in the middle of a visit keeps its darts.** The player goes on with the same score, with corrections and darts entered by hand, also at a dartboard without Autodarts, and the bot goes on with its visit. A dart that lands while Home Assistant restarts counts as well. Until now, the darts counted for the training but not for the game.
- **A player who has to go home can leave a tournament.** The new action `homedarts.withdraw_player` takes the player out, and the others play on: the matches still to come go to the opponents without a dart, and no statistic counts them. Until now, somebody had to throw for that player, or the tournament had to stop.
- **A wrong last dart no longer decides a tournament match for good.** When the board saw it in the wrong bed, *Undo* takes the visit and the result back until the first dart of the next match. Correct the dart, and the match goes on.

- **Players with a name of several words by voice:** with a profile *Anna Lena*, "Start 501 for Alex and Anna Lena" is a game of two, not of three. The action `homedarts.start_game` takes the players as one text for this, in `spoken_players`, also in automations of your own.
- **The aim map and your grouping learn from Cricket.** Who plays nothing but Cricket had neither. Now the visit tells which number it was thrown at, and all its darts count, also those that went astray.
- **The checkout training has a personal best:** the highest score you checked out.
- **An export that Excel opens in columns** in German, French, Spanish and Dutch: `format: csv_semicolon` of `homedarts.export` has semicolons, decimal commas and local times.
- **The dart caller says "No score"** for a visit without one, in the language of Home Assistant, as a caller does, and no longer "0". A message of your own stays as it is.

### Bug fixes

- **After a training plan, the match has as many players as before.** A plan left the board at one player, and a player named for it pushed another one off the seats.

- **The cards show the darts that you enter by hand while the board is off.** They counted, but the darts of the visit stayed empty.
- **A session that ended while Home Assistant was off is announced to your automations.** Its end, and that of its game, came before the automations listened.
- **The expected end of a tournament on several boards** no longer counts on a board that was deleted from Home Assistant.
