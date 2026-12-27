### Features

- **A training plan ends with its result.** It used to end with a plain 0. Now the scoreboard says how each step went, with its number, the darts and the hit rate, what your best was before, and every new record. It stays until your next dart or game, or for at least a minute before the new game screen opens by itself, and the keypad stays beside it. One tap below it starts what you can practise next.
- **Your best at each step counts, not only that of a whole game.** Ten rounds of doubles compare with your own best ten rounds of doubles, for every player by themselves. A game played to its end compares with your own best as well, and with the record of the board as long as there is none.
- **For automations:** `plan_step_finished` and the results of `plan_finished` say `value`, `unit`, `best`, `board_best`, `new_best` and `first` of a step, and whether it was `stopped`, and `plan_finished` has the `minutes`. The attribute `plan_result` of the practice sensor keeps what the last plan brought.
- **For makers of skins:** the scene `planResult` draws the result of a training plan, with a state of its own.
