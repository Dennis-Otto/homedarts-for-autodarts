### Features

- **The practice caller calls the score of every visit, if you like.** While a game of X01 was played, the dart caller left the floor to the practice caller, which never said what a visit scored. Its new setting *Score of a visit* does, with the number, in your own words or, with `{{ visit_call }}`, as "No score" and "One hundred and eighty!" in the language of Home Assistant, also with the sounds of a voice pack. A short visit and the next player come in one call, so that neither cuts off the other.
- **The events of a visit say what it counts in the game.** In X01, `scored` is what comes off the score, `bust` marks a visit that busts and `won` one that wins the leg, for automations of your own.

### Bug fixes

- **A visit that busts is no high score for the blueprints.** 140 points that bust brought a highlight photo, your celebration or a flash of the pixel display when they reached the score you had set, and the dart caller called them. A visit of X01 now counts what comes off the score, so a bust counts nothing, and neither do darts before the opening double.
- **The score display stays dark after a restart at night.** Every restart of Home Assistant showed the score of the game that was still set for five minutes, even hours after the last dart. After the idle time, a restart now only brings back the clock.
