### Features

- **A player who comes late joins every tournament,** not only a round robin. In a knockout and in a double elimination, the newcomer takes a bye, or plays somebody who has not begun yet for the place in the bracket; in groups, the newcomer meets everybody of a group until the knockout begins. All results stay, and the match on the board goes on. Tap *New game*, then *A player comes late*.
- **Undo a whole round:** undo the last visit, and then the one before it, up to the last ten. The visit that came back keeps the arrow on its tile, and *Undo last visit* on the keypad and the action `homedarts.undo_visit` go on in the same way. Until now, only one visit came back.
- **From the end of the set-up to the dashboard:** the last dialog has a link to *Settings → Dashboards*, where *Add dashboard* waits.

### Bug fixes

- **Darts count again a second or two after the Wi-Fi of the board is back.** Until now, it could take up to 15 seconds until the integration found the board again, and a visit thrown in that time was lost. A board that is away is asked every second for ten minutes, then every 15 seconds.
