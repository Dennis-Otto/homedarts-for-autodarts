### Bug fixes

- A dart that you throw while the bot is at the board always counts for you. When the bot won the bull-off, or a leg before the one that it starts, it was up a second time, and your dart counted as its own and could even end the match.
- The keypad, `homedarts.throw_dart` and `homedarts.enter_visit` work when the board PC has been off since Home Assistant started. The darts vanished without a word before, and the bot played with one dart less.
- Changing a setting in the middle of a visit, such as the daily goal, the pause of the bot or the pause of a tournament, no longer ends a visit entered by hand or the visit of the bot. A new game, a new leg and the end of a training session still do.
- On Board Manager 2.1, a dart that lands while the integration moves to the board's second connection no longer disappears from the cards until the next read.
- The training calendar reads a year of sessions and matches much faster, so that a Raspberry Pi with many of them no longer stops for a moment when the calendar opens. The highlight gallery opens faster too, and it no longer fails when a photo is deleted at the same moment.
- The words of the cards are clearer: a bust in the rules in German, French and Dutch, rounds that the French rules called legs, a draw that the French caller called worthless, two columns of the Dutch tournament table with the same letter, and one word for one thing in Dutch and Spanish.
