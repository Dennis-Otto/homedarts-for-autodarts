---
description: "Why the end of a match gets fewer words, silence and music, why the page that speaks stages it, and why its sounds are made by formulas."
---

# The page stages the end of a match

- Status: accepted
- Date: 2026-12-27

## Context

The caller said the same sentences before the first dart of a match and before the last one, and the match ended with the words of any leg. On television, the end is what people remember: the room gets quiet, the commentator says less and less, and then everything comes at once.

People play in a living room, on a tablet with a small speaker, with the voice of the browser or a recorded one. A match goes on while something sounds, darts fall in the middle of a word, and an undo can take back a victory.

## Options

1. **One recording for each occasion,** with music and crowd mixed under the words. It sounds best, and works for one voice, one language and names that never change.
2. **The integration mixes the sound** and sends it to the screen. It knows the game, but not when a word has been said, and every dart would come late by the way to the server and back.
3. **The page mixes it** from parts, as it says the words, and the integration tells how tense it is.

## Decision

Option 3. `tension()` in `sayings.py` says once for everybody how tense a match is before the next dart, from 0 to 4, by what the dart can decide and how far the leg is. It is an attribute, so that a light or another voice follows the same evening.

**Less, the closer it comes.** From 3 on, a name and a number are enough. At 4, the number is left, whispered, after a silence. The silence is the loudest part of the show, so nothing fills it: no saying and no crowd.

**The music breaks off once in a leg and stays away.** A bed that comes back whenever somebody else is up makes the end smaller each time.

**Quiet before the word, not with it.** The desk makes room 320 milliseconds ahead, as the first syllable is otherwise under the music. It hears the clock of the audio, as the timers of a page come late just when a victory draws a lot.

**A cue sheet, not code,** says what sounds when. Nobody knows how long a word lasts in a browser's voice, so a sound may begin after a part of the voice. The speakers of a home can play the same sheet.

**The sounds are made by formulas** in `tools/sounds/`, without a recording of anybody. So they belong to the project, stay small enough for a tablet, and can be changed in a line. A real band would sound better; we have none that may be given to everybody.

**One switch leaves the calls alone.** It stands beside the caller, as somebody who has had enough wants it now and not in the settings, and it silences everything besides the calls: music, crowd and sayings.

**Whoever plays by ear keeps the whole words.** Where every dart, the route or the target is called, nothing is whispered or shortened.

It is on by default: who switched the caller on wants to hear him, and one tap stops it.

## Consequences

- The whole show needs the audio of the page. Without a tap for the sound, or where a film or a skin has a sound of its own for the victory, the caller says what he said before.
- A device with little memory plays no music under the game.
- Four files, about 390 KB together, load once the end of a match is near, and never for somebody who trains alone.
- A change of `tools/sounds/` needs the sounds made anew, which a test asks for.
- The caller on the speakers of the home doesn't stage anything yet, and skins don't see how tense it is.
