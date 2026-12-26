### Features

- **A training plan ends with its result.** It used to end with a plain 0. Now the scoreboard says how each step went, with its number, the darts and the hit rate, what your best was before, and every new record, until your next dart or game. One tap below it starts what you can practise next.
- **Your best at each step counts, not only that of a whole game.** Ten rounds of doubles compare with your own best ten rounds of doubles, for every player by themselves.
- **For automations:** `plan_step_finished` and the results of `plan_finished` say `value`, `unit`, `best` and `new_best` of a step, and whether it was `stopped`. The attribute `plan_result` of the practice sensor keeps what the last plan brought.
- **For makers of skins:** the scene `planResult` draws the result of a training plan, with a state of its own.
