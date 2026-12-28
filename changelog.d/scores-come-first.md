### Bug fixes

- **A score no longer waits for house rules.** After a visit with two or three rules at once, the score of the next one could be more than seven seconds late. Now it cuts a rule off, and the scoreboard still shows it. A speaker of Music Assistant can't be interrupted, so it only says the rules that are over about twelve seconds after the visit.
- **A house rule no longer breaks off in the middle of a word** where a speaker has several to say at once. What doesn't fit comes right afterwards, unless the next score is there first.
- **"You require 40" no longer waits for house rules** before a dart that can win a leg. On a speaker, the call and its heart take the place of a rule, and on a screen, the call comes before the rules that still wait.
- **The heart before the last dart beats on every screen of the board when the speaker doesn't play it,** for example because it was busy. Until now, only one screen noticed, and the others stayed silent until the first dart.
