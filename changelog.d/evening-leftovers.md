### Features

- **For makers of skins:** in an extra round after a tie of Killer, Round the World and Gotcha, `side.shot` has the points that everybody has thrown in it, and not only those of the visit at the board.

### Bug fixes

- **Whoever has gone home isn't called to the front any more.** If somebody left a match of three or more with *A player has to go home*, the host still gave them a prize at the end of the evening. Now he only names them if they have won it, and calls them again once they play again.
- **The bot takes the name that you choose for it,** also when somebody here is called the same. Often it got another one, such as after a game with a player of that name. Only somebody who plays right now, or who has said their name for a voice themselves, keeps it.
- **A fault in the drawn darts of the players leaves the scoreboard as it is.** Before, it could show no game at all.
- **A restart of Home Assistant no longer takes the prize giving of a tournament away.** If it came right after the last match, nobody was called to the front. Now that happens as soon as Home Assistant is back, once, as long as nobody has begun another game and half an hour hasn't passed.
- **Killer no longer waits for somebody who has gone home.** In a match of several legs, the next leg wanted a number from them, and a rematch had a seat for them. Now those who stayed play on in their order, and whoever you add again by hand is back. A leg without them begins as calmly as any other, and no longer counts in their profile.
- **In Killer, *A player has to go home* offers the right people:** also whoever has no life left, and nobody while only two are left and another leg follows.
