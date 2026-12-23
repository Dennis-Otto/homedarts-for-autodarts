### Features

- **The scoreboard misses no moment any more.** A 180, a bust or a checkout entered as its score is called and celebrated like one that was thrown, and so is a visit whose takeout the board noticed late. The match is called with the dart that decides it, once, and a visit that you take back stays silent.
- **A leg that ends in a tie says so.** In Shanghai, Halve-It and Bermuda, the scoreboard, its caller, the voice assistant and the practice caller say that the leg is played again. The new event `leg_tied` is there for your automations.
- **For cards and templates:** *Practice remaining score* tells in [`moments`](https://dennis-otto.github.io/homedarts-for-autodarts/entities.html#what-the-last-visits-did) what every dart, visit and leg did, such as a life lost in Killer or a number closed in Cricket, and in `result`, `leg`, `last_leg`, `starter` and `visit_id` what no card could tell from the scores. `stakes` says before the dart whether it can win the leg, the set or the match, for a light that dims or a crowd that falls silent.

### Bug fixes

- **Killer and Cut-Throat name the right winner.** Whoever loses the own last life no longer reads *Game shot!*, a player who is out is no *Killer* any more, and a leg that a dart gives to somebody else shows and says who won it.
