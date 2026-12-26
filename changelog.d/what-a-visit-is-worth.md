### Features

- **The visit says what it is worth in your game.** The tile beside the darts added up the beds, which says little outside of X01: T18, S18 and Bull were 122 in Cricket, and S2 and D2 were 6 at the second hole of Golf. It now says *6 marks* and *1 stroke*, *2 runs* in Baseball, *1 life* in Killer, the targets you hit in Round the World and the points that count in Halve-It, Shanghai, Bermuda and the training games. *Last* says the same of the visit before, and below each dart stands what that dart counts. Where there is no room for the words, the number stands alone, and a screen reader still says them. X01 and Count-Up stay as they were.
- **Five marks and more in Cricket glow.** A visit of five, seven or nine marks is celebrated as one of 100, 140 or 180 points is in X01, on the scoreboard and on a second screen for the big moments.
- **Golf keeps an early dart with one tap.** The last dart counts there, so stopping after a good one is a normal choice, and the button for the next player no longer asks *Confirm?*. A hole without any dart still asks.
- **A phone lying down has more room for the scores.** With the keypad open, the title and the buttons share one row, the picture of the game gets the room of the second one, and the keys grow into the height that was empty below them.
- **For makers of skins:** `visit.worth` and `event.worth` say what a visit is worth in every game, with the words for it in the language of the user, `dart.worth` the same of a dart, and `great` how great a visit is, from 0 to 3.

### Bug fixes

- **A won leg ends the visit.** After *Game shot!* with one or two darts, the keypad took another dart, and *Continue* asked *Confirm?*. Now it takes none, and one tap goes on. So does the first dart that picks your number in Killer or is thrown at the bull for who begins.
- **After a bust, *Last* says 0.** It showed the points of the darts, such as 120, though none of them counted.
- **In Cricket, only marks that count are called and celebrated.** Three trebles on numbers that nobody needs any more were called as nine marks and glowed in gold, and a film for 100 points or more played for darts that counted nothing.
- **A record of points needs a game that counts points.** *New best: highest visit 114* came in Cricket as well, and after a bust. The highest visit of the board now takes only points that count. A record that Cricket has set before stays, as nobody can tell where it came from.
- **Tactics and Wild Mouse show every row on a phone lying down.** With the keypad open, their last numbers and the points were cut off at the bottom. On a very small phone the numbers scroll, and the points stay in sight.
