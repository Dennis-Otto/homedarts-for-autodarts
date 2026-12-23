### Features

- **The scoreboard offers what you need most.** Once Home Assistant knows which skill holds you back, the idle scoreboard offers the training for it in place of the plan of the day: *Alex · Practise next: Doubles*, with the reason below. One tap starts it. Once it is done for today, the plan of the day is back, and a plan of your own keeps its weekday.
- **Your reports say what gets better.** The training report and the weekly report end with *Alex gets better: doubles. Practise next: checkouts.*, in the language of Home Assistant. For your own automations, the new event `form_improved` comes at the end of a session in which a skill got better, at most once in four weeks for each skill.
- **Ask Assist "Am I getting better?" and "What should I practise?",** for yourself or for another player, in English, German, Spanish, French and Dutch. If you changed the blueprint *Ask Assist about your darts*, import it again.
- **A training game for your scoring: 99 at treble 20.** 33 visits, about a quarter of an hour, and the 3-dart average that you score with, as before the checkout of a leg. It has a personal best, and it is the training for the scoring in the plan *Weak spot*.

### Bug fixes

- **The caller of the scoreboard speaks again after the tablet slept.** Where the screen went off, or a phone call came in between, the browser can leave the sound asleep: the recorded calls of a voice pack and the fanfare then stayed silent until you switched the caller off and on. The sound now wakes up with the page, or with the next tap.
- **A restore no longer pushes out the backup that it brings back.** What the board holds is backed up first, which removed the oldest of the five backups, even when that was the one you were restoring.
- Darts entered by hand that a new game sets aside can no longer be undone in that game, where *Undo* showed a visit of the game before.
- A start score of 3 set for an empty seat no longer gives a player who takes it a leg that nobody can win with double in and double out: the seat then plays the score of the game.
- When a board does not unload for a restore, the message says so in your language, and what helps.
- The small badge beside a name on the live card, such as the start score of a handicap, is easier to read in the light theme.
- The training card shows no empty space above *Completed visits appear here.* before the first visit.
- German: the best result of a training game is called *Bestwert*, no longer *Bestes*.
