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

**The music comes once in a leg, for a minute at most.** A bed that comes back whenever somebody else is up makes the end smaller each time, and a clock that ticks for five minutes is only a noise. The desk ends it by itself, whatever the game says: a tick that never stops, as after a draw, is worse than none.

**Not every victory is the same.** Seventeen seconds are great once, and too long twenty times an evening. The first win of a player tonight, a final, a comeback and a long match get all of it, the next ones about eight seconds, and the same ones who play on and on about four. The page decides that from what the board tells it, as only a page that speaks needs it. The band has three pieces and never plays the same one twice in a row, and each piece has an end after two hits and after a phrase, so three lengths take no files of their own.

**Nothing is louder than the voice.** The band and the crowd together stay below the loudness of a recorded voice, and all of it follows the volume of the caller, also while it plays.

**Quiet before the word, not with it.** The desk makes room 320 milliseconds ahead, as the first syllable is otherwise under the music. It hears the clock of the audio, as the timers of a page come late just when a victory draws a lot.

**A cue sheet, not code,** says what sounds when. Nobody knows how long a word lasts in a browser's voice, so a sound may begin after a part of the voice. The speakers of a home can play the same sheet.

**The sounds are made by formulas** in `tools/sounds/`, without a recording of anybody. So they belong to the project, stay small enough for a tablet, and can be changed in a line. A real band would sound better; we have none that may be given to everybody.

**Whoever plays by ear keeps the whole words.** Where every dart, the route or the target is called, nothing is whispered or shortened, and no music lies under the game: making room for a word would make it 320 milliseconds late.

It is on by default: who switched the caller on wants to hear him. A setting of the card leaves it out, and so does one without the calls of the results, where it would lead up to nothing. One place in the code asks whether there is a show, so that whatever decides it for a whole evening finds it there.

## Consequences

- The whole show needs the audio of the page. Without a tap for the sound, or where a film or a skin has a sound of its own for the victory, the caller says what he said before.
- A device with little memory plays no music under the game, and every device keeps one piece of the band at a time.
- A page that loads in the middle of an evening knows how many matches each has won, and not that the same ones have played on and on.
- Six files, about 600 KB together. A match loads one piece of the band and the other three sounds, about 340 KB, once its end is near, and whoever trains alone loads none.
- A change of `tools/sounds/` needs the sounds made anew, which a test asks for.
- The caller on the speakers of the home doesn't stage anything yet, and skins don't see how tense it is.
