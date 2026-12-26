---
description: "Why the caller falls silent the moment a dart lands, and why the last dart of a fast visit gives way to what the visit brought."
---

# A dart ends what only prepares it

- Status: accepted
- Date: 2026-12-26

## Context

[Decision 1062](1062-the-caller-says-what-still-holds.md) gave each call the state of the game that brought it. A call that only prepares a throw, such as what a player requires, was cut off once there was something new to say, and a dart that was being said was said to its end. Measured in Chrome with a German voice pack, from the seat of a player who throws while the caller speaks, two faults were left. With the calls that are on by default, a dart brings nothing new to say, so "Alex, du brauchst 121" went on for up to two seconds into the visit. With every dart called, the last bed, a pause and the score took up to 2.4 seconds after the last dart, when the player was on the way to the board.

## Options

1. **Only cut the advice, also with nothing new to say.** Mends the first fault. The second one stays, as "Triple 20" and "140" take longer than a second and a half however they are cut.
2. **Never call the last dart of a visit by itself.** Always short, but a blind player who listens before each throw loses the bed they hit.
3. **Leave out the last dart only for a player who doesn't wait:** the caller still speaks as it lands, or it lands within two and a half seconds after the one before.

## Decision

Option 3, in `caller-queue.js`:

- What only prepares a throw ends with the dart: it fades out in 0.12 seconds, or `speechSynthesis` cancels it. The numbers that a leg of Random Cricket drew end like that too once they are being said; those that still wait hold until the leg is over.
- A dart that is being said ends with the last one of its visit, and otherwise is said to its end.
- What the visit brought comes first after its last dart, and a player who doesn't wait hears nothing before it. After a visit, nobody hears a target: one that the last dart moved on comes with the next visit.
- A result is never cut. Once the next player throws, a leg whose winner everybody saw at the board loses the name.

`caller-queue.test.mjs` throws five visits at five paces, from 0.7 to 2.5 seconds a dart, with the measured times of a voice, once with every call and once with those that are on by default: what prepared a throw is over within 0.12 seconds, and the caller is silent within a second and a half after the last dart, with the score said.

## Consequences

- Whoever wants to hear the bed of every dart waits for the caller before the last one.
- A new kind of call that prepares a throw needs its place in `ADVICE` of `caller-queue.js`.
