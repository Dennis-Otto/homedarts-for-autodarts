### Features

- **The scoreboard shows when a tournament at one board will end.** The expected end stands between the next match and the table or the bracket, and in idle mode. So far only a tournament on several boards showed it.

### Bug fixes

- **A tournament goes on by itself after a draw.** With the best of an even number of legs, a match can end level in a round robin and in the groups. The next match then never started when the pause was over, and darts didn't count until somebody pressed *Next tournament match* or *Start now*.
- **A night in the middle of a tournament no longer spoils its expected end.** A match that was interrupted for hours counted as a very slow one, so that the forecast lay days ahead.
- **A voice assistant names the player who really won.** When the round limit of X01 decided a leg for the other player, the answer called the last visit a bust, or congratulated the player who threw it. Cut-Throat and the party games could name the wrong winner too.
- **The recorded calls of a voice pack start faster.** The callers of the blueprints read the folder of the pack with every call; with a few thousand player names in it, that takes about a fifth of the time now, which you notice most on a Raspberry Pi.
- **A new recording of a voice pack that can't take its place leaves the one before,** as it already did when the recording itself failed.
