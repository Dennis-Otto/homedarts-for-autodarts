### Features

- **Everybody walks on before the first match of an evening.** A march plays and everybody claps while the host says something true about a player: who won the last evening, who has thrown a 180 here before, who is new. Then a roll of the drum, the name, and the band and the crowd let go. A voice of ElevenLabs draws the name out like a hall announcer. Whoever joins later has a walk-on as well, and the others are only named. The first dart ends it at once, and `call_show: false` leaves it out.
- **In a tournament, everybody is called once,** before their first match, and once more before the final. When several boards begin at the same moment, one of them has the march and the others only call the names.
- **The caller is easier to understand over music and a cheering crowd,** also on a tablet with a small speaker. Both are quieter while the caller speaks.
- **A prize giving at the end of the evening.** After a few matches, tap *New evening*, or let the board rest for a quarter of an hour, and the host calls everybody to the front, from the last place to the first, and nobody goes home without a prize: for the highest visit of the day, for the most breakfasts, or for what the wall had to take. Each prize has a reason that really happened. A tournament ends with one of its own, with third, second and first place, also when somebody has to go home before the last match.
- **The host has a tournament in hand:** he announces the final, sends you for a drink in a longer break, and calls you back a minute before it goes on.
- **The question of the evening stays open until somebody answers it.** Who stops the winner of last time? The host comes back to it, and whoever ends a losing streak is told so.
- **Nicknames.** Below every name on the new game screen, there is now room for a nickname: tap it and type one, or roll the die beside it until one fits. Guests get one by themselves, and with *A new one every evening* each evening brings a surprise. The scoreboard shows it small below the name, and the caller calls it over the whole room as everybody walks on: "Alex! The Kettle!" Statistics and records keep the name. The lists are made at home, written for each language on its own, and only as cheeky as the caller may be: while children are playing, all of them are nice.
- **For automations and skins:** `nickname` beside the `name` of a player in `scores`, `player.nickname` for a skin, and `ui.nicknames()` for its own new game screen.

### Bug fixes

- **Late into a knockout, as long as somebody hasn't begun.** With a bye in the bracket whose player had moved on already, the board said that it was too late, although others were still waiting for their first match. Now the newcomer plays one of them for the place in the bracket, as in a full one.
