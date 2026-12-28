### Features

- A party: several short games that everybody plays together, such as Count-Up, Shanghai and Killer. The places bring points, the next game starts by itself, the last one counts double, and whoever has the most points in the end has won. People can join late and go home, a game can be left out, and a restart loses nothing. See [Party](https://dennis-otto.github.io/homedarts-for-autodarts/games.html#party).
- A party on the scoreboard: tap **New game**, then **Party**, and choose a short, a medium or a long evening from three bills, let the die roll another mixture or put the games together yourself. After each game, the table shows what it brought everybody and who has moved up, beside the next game with its picture, its rule in one sentence and a countdown. At the end, the first three stand behind curtains that open one after the other. It works with every skin, and names stay whole on every screen. See [A party](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html#a-party).
- For your automations and skins: the action `homedarts.start_party` starts a party as well, and the new sensor *Party* has the games, the table and the time of the next game. See [the entities of a party](https://dennis-otto.github.io/homedarts-for-autodarts/entities.html#party).
- For your automations and skins: every match that ends says who came where. `match_won` and `match_drawn` have the new list `places`, with the place of everybody in the order of `scores`. In a party game, everybody gets a place of their own, not only the winner: in Killer, whoever stayed in for longer is ahead.

### Bug fixes

- What you choose on the board during a tournament stays after it: another game with other players, or a setting. The players and the settings from before no longer come back over it.
- A long play-off in Golf or Baseball that starts again at hole or inning 1 keeps its number in the title once somebody has won: "Play-off · Hole 4" stays that and no longer turns into "Play-off · Hole 24".
