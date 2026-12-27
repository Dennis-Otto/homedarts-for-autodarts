### Bug fixes

- **The keypad is free again once the bot has won:** it went on saying "The bot is throwing; the pad waits for your turn." until the next match, and on the live card, the last visit couldn't be undone. It now works as after a win of your own, in every game.
- **No cheer for darts that bring nothing:** whoever needed the 16 in Round the World and threw 17, 18 and 19 got "Onwards and upwards!", as if they had counted. A visit that is worth nothing in its game gets no cheer now, in every game and in training, however well it was thrown. A joke about it may still come, and the caller says "Look who's in front!" only when your own darts brought you there.
- **A skin knows the points in the play-off of Killer:** after a tie, the visit with the most points wins, but `visit.scored` was `null` there. It has the points of the visit now, as in Round the World and Gotcha.
