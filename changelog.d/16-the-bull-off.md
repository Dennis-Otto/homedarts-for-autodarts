### Bug fixes

- **A bull-off ends when you pull the darts, also after a dart by hand.** When the board missed the last dart at the bull and you entered it, the bull-off waited for *Next player* even with an empty board, and the first dart of the match counted for nobody.
- **A dart that you took back stays with you.** After *Undo* in a bull-off and a restart of Home Assistant, pulling the darts booked it again before you could put it right.
- **A display shows who throws at the bull.** All through a bull-off, *Practice remaining score* named player 1 as the player at the board, and with it a display with the score, such as an LED matrix, and your own automations. The scoreboard always had it right.
- **A tap on the bed that the board has read already changes nothing.** For a bullseye and for a miss, it counted as a correction: the dart lost its place on the board, and with it its distance in a bull-off, and the correction rate of the detection went up.
