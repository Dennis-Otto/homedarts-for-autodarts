### Features

- **The evening so far:** the players card says who has won what tonight, over all games: matches, legs and the highest visit of everybody, also of guests without a name, and who leads. It begins with the first dart, survives a restart, and after six hours without a dart the next visit begins another evening, so the last one is still there in the morning. *New evening* starts it anew at any time. [The evening](https://dennis-otto.github.io/homedarts-for-autodarts/statistics.html#the-evening) has the rest.
- **For skins, the scoreboard remembers:** `evening` has the players of the evening, who leads, and the surprises and big moments that were seen, each with who and how often. Everybody has a `key` for the whole evening, also a guest who changes seats. `side.lead` says how far a side is ahead and `game.progress` how close the leg is to its end, both from 0 to 1 and by one rule in every game, so a picture can lean and music can grow without a rule of any game in the skin.
- **For automations and templates:** the same is in the attributes `evening`, `leg_progress` and `lead` of *Practice remaining score*, none of them in the history, and the action `homedarts.new_evening` forgets the evening.

### Bug fixes

- **The diagnostics leave out the name of whoever held a personal best before.** It stood in what the last visits did.
- ***Delete player* also forgets somebody who has not finished a leg yet,** and a name of more than 20 characters in every place.
