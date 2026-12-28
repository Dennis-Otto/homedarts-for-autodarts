### Features

- A party: several short games that everybody plays together, such as Count-Up, Shanghai and Killer. The places bring points, the next game starts by itself, the last one counts double, and whoever has the most points in the end has won. People can join late and go home, a game can be left out, and a restart loses nothing. For now, the action `homedarts.start_party` starts it, and the new sensor *Party* has the games and the table for your automations and skins; the screens for it follow. See [Party](https://dennis-otto.github.io/homedarts-for-autodarts/games.html#party).
- For your automations and skins: every match that ends says who came where. `match_won` and `match_drawn` have the new list `places`, with the place of everybody in the order of `scores`. In a party game, everybody gets a place of their own, not only the winner: in Killer, whoever stayed in for longer is ahead.

### Bug fixes

- A long play-off in Golf or Baseball that starts again at hole or inning 1 keeps its number in the title once somebody has won: "Play-off · Hole 4" stays that and no longer turns into "Play-off · Hole 24".
