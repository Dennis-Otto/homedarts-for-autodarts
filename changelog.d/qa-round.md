### Bug fixes

- **A few darts in the pause of a tournament no longer get in the way of *Undo the result*.** They count for no match, and the undo now takes back the visit that decided the last one, also when the pause ended while they were still in the board.
- **The points for a win, a draw and a loss survive a restart one by one.** While they made no sense together yet, such as 5 for a draw before you set 5 for a win, a restart put all three back to 2, 1 and 0.
