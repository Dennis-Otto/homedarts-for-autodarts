### Features

- **The caller can be found.** A dashboard that you add has the button **Caller** on its scoreboard from the start, for everybody, and before the first game, a line at the top says once what it does. It stays silent until somebody taps it. A dashboard that you have stays as it is: to have the button there, open the settings of the dashboard with the pencil at the top right, on a phone with the menu (⋮) → **Edit dashboard**, and switch on **Caller** in the section *Scoreboard view*.
- **The new game screen on a phone lying down shows the games at once.** What is being played and the start take one line each, also with a tournament, and with the keyboard open the name that you type is no longer half covered.
- **501 is called 501** when you play against somebody. Alone, it is still *Practice 501*.

### Bug fixes

- **A guest without a name has the same name everywhere.** Whoever was *Player 4* in the match is *Player 4* in the table of the evening as well, and no longer *Guest 2*. And they stay it until the match ends: when *Player 2* goes home, nobody else is called *Player 3* all at once, neither on the scoreboard nor by the caller.
- **An automation that takes a player without a name out by a number means the one on the scoreboard.** Once *Player 2* has gone home, `player: 4` of `homedarts.withdraw_player` is the one the scoreboard calls *Player 4*. Until now it counted the seats, so that player was `3`. If an automation of yours takes the number from an event or an attribute, let it use `place`, and `player` only where there is no `place`. The same goes for messages of your own that say "Player 4"; [the guide](https://dennis-otto.github.io/homedarts-for-autodarts/entities.html#board-events) shows how. With names, nothing changes.
