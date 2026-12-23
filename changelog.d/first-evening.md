### Features

- **A player who has to go home can leave a match,** not only a tournament: the others play on from where they are. Tap *New game* on the scoreboard, then *A player has to go home*. This works in every game of three or more players, X01, Cricket and the party games. Until now, the match had to end, or somebody threw for the player who was gone.
- **A player who comes late joins a tournament,** a round robin of up to eight, and meets everybody. The results so far stay. Whoever left by mistake comes back into any tournament, until its bracket has gone on. The new action is `homedarts.join_tournament`.
- **By voice:** "Sam leaves the match", "Kim joins the tournament" and "Rematch", in English, German, Spanish, French and Dutch. The new action `homedarts.rematch` plays the match that has just ended once more. Re-import the blueprint *Start a game by voice* if you changed it.
- **The view *Game settings* of the automatic dashboard makes sense on the first evening.** It begins with the way to a new game, then come the game and its players, the rules of X01, the next tournament, the rules of single games and the bot. It shows a name and a start score for as many players as the next game has, and of a tournament only the settings that its format uses. Every setting is still there, and a dashboard that you took over as your own stays as it is.
- **Players side by side:** two to four players stand in one table on the players card, a column for each, with the best value of every row marked. On a phone, you no longer scroll from one to the next to compare them.
- **The board is away in the middle of a leg?** The scoreboard says that the game waits, and one tap on *Enter the darts by hand* shows the keypad, so that you can finish it.
- **The new game screen says more.** On a phone, where the players are below all the games, the start bar says who plays, and a tap goes there. A tournament format says in a sentence how it is played, and how many matches it has with your players.
- **The export of the players card fits your spreadsheet:** it takes the CSV with semicolons and decimal commas where the number format of your profile has a decimal comma. If you want the file as before, set *Export format* to *CSV*.

### Bug fixes

- **Both brackets of a double elimination show on a TV.** With eight players, the losers' bracket lay below the edge, where nobody can scroll. And the trophy stays beside a very long name of the winner.
- **New game stays in sight on a phone** at a dartboard without Autodarts: before the first game, the darts of the visit covered half of the button.
- **A second tablet follows a new match.** When somebody started one on another screen while a game was running, the new game screen stayed open here.
- **A new match no longer shows the last visit of the game before** beside the darts.
- **The view *Players* is there from the start.** It came with the first named player, but only after the dashboard was loaded again.
- **The new game screen answers** a name that is in the list already, and says how many players a game takes when no more fit. While a game is being played, it says that the start ends it.
- **Killer says that a number is taken** when somebody throws one that another player has.
- A badge says which goal is the next one, so that *Bronze* no longer reads like the goal of silver, and a trend shows once a player has two weeks of it.
- Home Assistant shows a board that it found as *Autodarts Board* with its address, no longer as a bare address.
