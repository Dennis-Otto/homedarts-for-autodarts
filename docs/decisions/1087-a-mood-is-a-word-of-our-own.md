---
description: "Why every call has a mood of our own that a table translates for each engine, and why a recorded pack keeps its recipe beside its sounds."
---

# A mood is a word of our own, and a pack keeps its recipe

- Status: accepted
- Date: 2026-12-26

## Context

A recorded voice ([1055](1055-a-recorded-voice-has-the-names-of-the-players.md)) sounds like a person, but like one who reads out the time: a 180 and a 26 come in the same tone. Engines can do more, each in a way of its own. Piper has voices whose speakers are moods. Home Assistant Cloud has variants of some voices, such as `en-US-AriaNeural||shouting`. Google Gemini takes a sentence that describes the style, other engines take tags in the text, and most take nothing at all.

A pack is recorded once and completed for years: with the name of a new player, with the calls of a later release, and by whoever gets it from somebody else. All of that has to sound like the rest of it. Up to now, a pack kept its engine, its voice and the words of each call.

## Options

1. **Write each call for each engine,** with the speaker, the style or the tag of that engine. Every new call and every new engine then means changes in every place where the two meet.
2. **Let the user choose a style for a whole pack.** One tone for everything is what we have, only louder.
3. **Give each call a mood in words of our own,** and translate it for the engine in one table.

For what a pack keeps: all in its hidden file as before, or what may be shared in a file of its own.

## Decision

Option 3. `moods.py` has ten moods: calm, happy, excited, shout, teasing, annoyed, whisper, tipsy, sleepy and surprised. A call has a mood, never an engine. The tables of the same file say how Piper's voices, Home Assistant Cloud and Google Gemini are asked for each; a mood that a voice lacks is said as a calm call, also when the engine refuses it later, and a voice without moods gets the punctuation alone. The user chooses how much of it a pack gets: none, the moods as they are, or each a step further.

The great calls have several takes, in the file names of darts-caller ([0015](0015-voice-packs-in-the-file-names-of-darts-caller.md)), such as `180+2.mp3`. They are written in each language and not translated.

A pack keeps its recipe in `recipe.json`: the engine and its integration, the language, the voice, the feeling, how each mood was asked for, and the words and the mood of every sound. What a pack lacks is found by comparing this with the calls of today, and it is recorded as the recipe says, not as the tables of today say. So a better table never changes the voice of a pack that is there. The names of the players and the home that recorded the pack stay in the hidden file: the recipe may be shared as it is. A key of an engine never comes near either of them, as Home Assistant has it.

The recipe also has a checksum of each sound that was recorded. A file with another one is somebody's own, and nothing ever replaces it. For what a pack of an earlier release has, nobody kept that. There, a file in another format than the rest is somebody's own, as an engine speaks everything in the same, and of every other one that is replaced, a copy stays in a hidden folder of the pack. The same goes for a file about which a power failure left nobody sure. What was put aside of a player's name goes with the player.

What a pack gets by itself steps aside for a recording that somebody asks for. The settings record into the pack itself, in the order of what a game needs most. A recording that breaks off leaves a pack that speaks and knows what it lacks. The action still records beside the pack and replaces it at the end, for automations that rely on that.

## Consequences

- A new engine with moods needs a table in `moods.py`, and nothing else.
- A new call needs its words, its mood and its place in the order of `pack_calls.py`. Packs that are there get it by themselves.
- Packs of darts-caller and of earlier releases go on as they are. One that the settings recorded gets the new takes and words while nobody plays, as with every new call. Its moods come only when somebody records the voice once more: they can be another speaker, or four of them, which is nothing for an update to decide.
- An engine on the internet for which somebody may get a bill records new calls only after a tap. Whether it is one, its integration says: neither at home, nor Home Assistant Cloud, nor Google Translate. The settings say so before a recording. The names of new players still come by themselves, as a game wants them at once, but only 500 characters a month, and with a switch to turn it off. One place decides that, the `Purse`: an attempt counts before the engine hears a word, in the month of that moment, and stays counted when it fails, as nobody knows whether its provider bills it. After a failure, the engine is left alone for half a day.
- An engine that refuses a mood loses it, one that is only busy, slow or out of order doesn't: the status of the provider tells the two apart, and where there is none, the same mood has to fail twice while the engine speaks calmly in between.
- A pack is bound to the integration of its engine. When another one takes the name of its entity, it gets no name and no call until somebody records the voice again.
- The four speakers of Piper's English voice with moods are four people, so its caller changes with the mood. There is no better one.
- Nobody but a person can hear whether a mood sounds right. The settings let each be heard before anything is recorded.
