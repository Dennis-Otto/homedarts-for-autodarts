---
description: "Why the caller asks the state of the game before each call, which calls it leaves out or cuts short, and why the browser gets one call at a time."
---

# The caller says what still holds

- Status: accepted; since [1086](1086-a-dart-ends-what-only-prepares-it.md), a dart ends what only prepares a throw also with nothing new to say, and the last dart of a visit ends the one before
- Date: 2026-12-24

## Context

The calls of the scoreboard waited in one line, first come, first served. That is enough for the score of a visit and what the next player requires. With every dart and the route of a checkout, the settings that the documentation recommends to blind players, the words of a visit take longer than the visit. In a simulation with the times that a voice really takes, the caller was 16 to 32 seconds behind after four visits with a dart every 2.5 seconds, and what it said by then was wrong: it named the way out for a score of long ago. An undo didn't end a call either. The browser's own voice made it worse, as the browser keeps a line of its own.

## Options

1. **Speak faster the longer the line is.** Works for the browser's voice only, and what comes late is still wrong, only shorter.
2. **Drop what waited too long.** Simple, but age says nothing about truth: a score is worth saying after four seconds, and the bed to aim at isn't after one, once the dart has landed.
3. **Each call knows the state that brought it, and the state of now decides** whether it is still said.

## Decision

Option 3, in `caller-queue.js`. The calls are of three kinds. What a visit counted and what a leg decided is always said, unless the integration took its fact back ([1010](1010-the-integration-tells-what-happened.md)) or it waited for a quarter of a minute, as while a tablet slept. A dart waits only until the next one lands, and once it is being said, it is said to its end. What a player needs to know before the throw, such as what they require, the route, the target and who throws first, is over with the throw: it is dropped, or cut off as soon as there is something new to say. Of visits that come together, only the last one is called dart by dart, the others by their scores.

After a dart, only the score that is left and the next bed are said. The whole route belongs to the start of a visit, when there is time for it.

The browser's voice goes through the same line, so the browser never has more than one call. A sound of a pack that isn't there in 1.2 seconds leaves its call to the browser's voice. Where the browser has none, as in the app of Home Assistant on Android, a score or a result waits up to eight seconds for its sound.

`caller-queue.test.mjs` plays matches with a dart every 2.5 seconds against a clock that is a mock, with the measured times of a voice: no call begins more than 1.5 seconds late, no score is missing, and nothing is said that is over.

## Consequences

- A blind player who throws fast hears the first words of what is over by the next dart, and every score.
- A new kind of call needs a place in `ADVICE` or `TOLD_BY` of `caller-queue.js`. Without one, it is said in any case.
- The frame of a match, who throws first and the score in legs, is left out by a pack that has no sounds for it, instead of going to the browser's voice: it is on by default, and nobody asked for a second voice between the calls of the first one.
