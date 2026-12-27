---
description: "Why a voice says every name in up to seven tones, how the nearest one is found, and how the parts of a call are joined."
---

# A name in the tone of what stands beside it

- Status: accepted
- Date: 2026-12-27

## Context

"Alex, you require 40" is calm and goes on after the name. "Game shot, and the leg, Alex!" is loud and ends with it. A voice pack had one sound for both, always in the same cheerful tone. With a voice that has moods, everybody hears it: the name is higher and livelier than what stands beside it, and it falls where the sentence goes on.

We measured it with a German voice with moods, which said the same sentences once in one go and once in parts. The pitch of the name was off by 4.1 semitones with the one sound, by 1.3 in the mood of the part beside it, and by 1.1 where the name also knew whether the sentence goes on. A name in one go differs by about as much from one take to the next.

## Options

1. **One sound, and the page changes its pitch and its speed.** Cheap, but a calm name is more than a lively one played lower, and everybody hears the effect.
2. **Every name in every mood.** Thirteen sounds for each player, most of which nobody tells from the next.
3. **Every name in the tones that differ to the ear,** each for a sentence that goes on or for one that ends.
4. **Whole sentences only.** The best sound, but a player would cost thousands of characters before the first dart, see [decision 1149](1149-the-sentences-of-the-regulars-are-recorded-ahead.md).

## Decision

Option 3, with seven tones, the most useful first: the plain name, calm, warm and loud, whispered, and calm, warm and loud where it matters whether the sentence goes on. The first four are 97 of 100 names in an evening.

- **The plain name stays what it was.** `alex.mp3` is the first tone, and the others stand beside it, such as `alex_calm_on.mp3`. So every pack goes on as it is: those of darts-caller, those that somebody made by hand, those that somebody shares, and those of today until they have the rest. Whoever makes a pack by hand can add tones as well.
- **A voice without moods gets no more files than before.** It would say the same seven times. The same holds for two tones that a voice is asked for in the same way.
- **The page takes the nearest tone that is there.** It knows the mood of every call and every saying, and whether anything follows the name. First comes the right mood in the other place, then the neighbor in the same place, and at last the plain name.
- **A comma says that something follows.** An engine gets "Alex," or "Alex." and does the rest itself: the melody stays up or falls. For the same reason, the words before a name have a comma at their end where they had nothing, such as "Game shot, and the leg,".
- **All parts of a call are as loud as the quietest of them can be.** How loud a part is comes from what is loud in it, and not from the mood: a pause within a sentence made it seem quieter, so it was played louder than the name beside it.
- **The breath goes, a soft word stays.** Only what is 26 decibels quieter than the loudest moment is no word any more: in six voices of Piper, in five languages, no word at the edge of a call was quieter than 23. What is quieter than that for longer than a consonant before the first word is a breath. Cut at the first word itself, "Sam" would be "am".
- **The pause follows from the marks.** None where the words belong together, a tenth of a second for a comma, and more for a new sentence. A voice that whispers breathes in audibly where the comma is, so it gets no pause besides.
- **A name once, then the scores, then the other tones.** A voice that stops at its limit has to be of use. With thirty names on a board, their seven tones would have used up 2,000 characters before the first "180". Whoever plays has their tones first, one tone after the other as a game needs them, and then come those of whoever was there last.
- **A score in legs is one sound.** "leads", "2", "to" and "1" are four words of which each is drawn out: with two English voices of Piper, a speech recognizer took the right numbers from 42 of 48 such calls, and from all 48 where "leads 2 to 1" was one sound, which also takes 0.4 to 0.8 seconds less. So a voice says each score up to four legs once, 120 to 260 characters depending on the language. The words alone stay for more legs, and for packs that have only them.
- **A tone that a voice has no more is not heard.** Somebody who records a lively voice once more as a plain one gets the plain name everywhere. The tones of before go with the end of that recording.
- **A speaker of the home joins them in the same way.** Home Assistant puts the parts into one file there (`mixing.py`), with the same pauses, the same loudness and without the breath, so nobody hears from where a call comes.
- **A name in the voice of somebody themselves is alone.** Who has put an `alex.mp3` of their own into a recorded voice hears it everywhere, without a tone of the engine beside it.
- **Nothing is recorded twice.** An update asks for the tones that are missing and for the words before a name whose melody changes. Both count as new calls, not as new names: they come by themselves only where somebody has allowed the voice to grow, and the settings say before how many characters that is.

## Consequences

- With a voice that has all seven tones, a player costs about 60 characters more, once. The words before a name are 30 to 42 parts and 690 to 960 characters, once for each voice, depending on the language.
- What is left is that nobody knows the next word: a name in the right tone still is no sentence in one go. Whoever wants that records the sentences themselves ahead.
