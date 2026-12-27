### Features

- **The rules of a game are where you choose it:** below the chosen game stands what most depends on it, such as how X01 ends, the holes of Golf, the rounds of Count-Up or the target of Gotcha, which had to be set elsewhere until now. The other rules wait behind *Options*, which says what isn't as usual, so that a quick game needs no tap more.
- **Half a sentence below each rule says what it means,** so that somebody who has never played darts can choose: *The last dart has to be a double: in the narrow ring at the edge or in the red center.*
- **The list of the players is calmer:** each has one row, and the start scores show only with *Different start scores* or *Fair start*. Teams show with colors who plays with whom, and what both teams score on average.
- **Skins:** a page of a skin gets the same: `ui.games()` has the rules of each game with these sentences, and `ui.arrange()` shuffles the players, with their start scores, and makes the teams.
- **With new partners, somebody else begins:** whoever has waited longest for it, so that after four games each of you has begun once. What you put in order by hand and a bull-off go before that.

### Bug fixes

- **A rematch of three players and the bot as two teams keeps the partners.** Until now, everybody moved up by one, and somebody else played with the bot.
- **Everybody keeps a start score of their own in teams.** `start_scores` of `homedarts.start_game` takes one for each of the four, too. Two are still those of the two teams, so your automations start the same match as before; only when the next match has no teams and names no start scores, both partners go on with theirs, and no longer the first one alone. Two players without a name keep theirs in a rematch.
- **A player without a name who plays the bot** sees the legs, the sets and the bull-off that the match starts with.
