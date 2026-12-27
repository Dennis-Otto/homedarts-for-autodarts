---
description: "Why a sentence with the name of a player is recorded as a whole while the evening goes on, and why it is no part of the voice pack."
---

# A sentence with a name is one take, said while the evening goes on

- Status: accepted
- Date: 2026-12-27

## Context

A voice pack has a sound for each name and the parts of each sentence around it. So a pack can say anything at once and without the internet, and a new player costs a dozen characters. But no voice knows, as it says "against", which name comes next: the melody starts anew at every seam. The host says who plays whom before each match, and that is what a presenter is measured by.

All sentences with all names ahead of time are no way out: with eight players, the host alone would need about a thousand recordings, most of which nobody ever hears.

## Options

1. **Parts only,** with better pauses between them. It never sounds like one sentence.
2. **Everything ahead of time,** as soon as the players are known. Expensive, and most of it for nothing.
3. **One sentence at the moment in which it is told,** where there is time for it.

## Decision

Option 3. The board chooses what the host says and tells it as a fact. The scoreboard that speaks asks for the sound of this fact, and waits for three seconds at most. If it isn't there by then, the parts of the pack speak, as they always did. So a take can only make an evening better: no engine, no internet or no credits left sound like before.

- **Only where nobody throws:** before a match, between two legs and after the last dart. What is said between two darts has no time to wait.
- **A page asks for a fact, never for a text.** The words are composed on the server from its own list and the names of the players. Otherwise, whoever may look at a scoreboard could let a paid voice say anything.
- **Known by what is heard:** voice, model, settings, mood and finished words make the name of the file. The same sentence with the same names is there at once the next time and costs nothing, also in another match.
- **In a folder of its own,** `homedarts/takes`, not in the pack. A pack may be shared, and what was said about guests must not go with it. A take goes after 30 days in which nobody has heard it, with the profile of a player in it, and with the last board. The name of a guest without a profile stays for the evening: whoever leaves and comes back is not paid for again.
- **A limit for the evening, within that of the month.** Takes are the first thing that costs something again and again, not once. So a paid engine says none until somebody allows it, and then no more than so many characters in one evening, 2,000 as the suggestion. An evening ends at six in the morning. The one place that decides about every paid sentence, see [decision 1102](1102-elevenlabs-through-home-assistants-client.md), counts them as well.
- **An engine that fails or is too late is left alone:** after three sentences in a row. Three seconds of silence before each sentence would be worse than the parts, and each would be paid all the same. The server measures how long the engine takes, as a page that gives up tells nobody. From then on, the parts speak at once, and every ten minutes one sentence is said behind them, which shows whether the engine is quicker by now.
- **Asked for when the board tells it,** not when its turn comes: the calls before it are the time in which it gets ready.
- **Nothing is paid that can't be kept.** The folder has to take a file before an engine is asked. What it doesn't take all the same waits in memory for room, and no other sentence is said until then.
- **No name is a stage direction.** Engines read `[shouts]` and `<break>` as orders. Names and spellings lose their brackets and whatever nobody sees before any engine gets them.

## Consequences

- The first time, a sentence comes up to three seconds later than its parts would. Nobody throws then, and a dart ends the wait.
- Two scoreboards with sound ask for the same take. The second one waits for the first and gets the same file.
- A sentence that takes the engine longer than three seconds is kept all the same, for the next time.
