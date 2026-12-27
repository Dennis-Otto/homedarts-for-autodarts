### Bug fixes

- **The darts of a player who goes home count for nobody else.** With darts still in the board, a player who left before the bot's turn made the bot throw all its darts at once, and the darts left behind then counted for the next player. They did so too when you started a new leg that the bot begins. And in Killer, the scoreboard kept showing the player who had left until the darts were pulled, and the next player's first darts on the keypad counted for nothing. Now the next player, or the bot, is up at once.
- **The bot no longer throws in your turn.** When you threw so soon that the board never said it was empty, your new dart counted for the bot, and the bot's three darts for you. Now the bot throws first, and the dart is yours.
- **A corrected dart stays corrected when another one falls out.** If a dart that landed before it fell out of the board, the wrong reading came back.
- **A dart thrown too early counts once.** When you threw during the bot's turn, and the bot won the leg, the next leg and with it the set at once, your dart counted twice in the statistics if the bot also began the next set. Now the bot throws every visit that it is up for first.
