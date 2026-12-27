---
description: "Why every player walks on once in an evening, why the line has no name in it, and why the name is a sound of its own."
---

# Everybody walks on, once in an evening

- Status: accepted
- Date: 2026-12-27

## Context

On television, a darts match begins before the first dart: a march, a presenter, a name that lasts for three seconds, and a hall that goes wild. Whoever plays at home wants to be that person once. But people come to play. A show of half a minute before each game would be switched off on the second evening.

## Options

1. **Before every match.** It wears out, and with three legs of 301 the show is longer than the game.
2. **A button for it.** Nobody presses it, and whoever does announces themselves.
3. **Once in an evening for each player,** and again when it means something.

## Decision

Option 3. The first match of an evening has a walk-on, and so has one with somebody who hasn't had theirs. Only they walk on then, and whoever is there already is named after them, so that nobody stands there without a word. It was the other way round at first, everybody again: at a party with eight players where the winner stays on, one of them was called in all seven matches. The final of a tournament has another one. The board remembers it with the evening, so it doesn't depend on which screen speaks, and an undo brings it back.

- **Once in a tournament,** also with several boards in one room, and never at two of them at once, as two marches are only noise. At the other boards, the names come with the hit of the band alone, and that counts as the call: in a knockout, whoever loses the first match has no other one. The final has the march in any case.
- **For two to four players, in half a minute.** People want to throw. So two of three get a line and one of four, by chance, and the others only the name with the hit of the band.
- **A guest without a name walks on like everybody,** as "Player 3", and is counted by the seat.
- **Another game or somebody new before the first dart** ends the show, and it begins anew, without the opening, for those whose name wasn't called yet.
- **A bot waits for what somebody hears.** A page tells the integration which names it can say, by the seats, and tells it again when a name couldn't be recorded. The bot throws at once when nobody listens any more, and after somebody else's dart, which has ended the show.
- **The line says something true,** from the same place as everything that the host says: the winner of the last evening, a 180 at this board, somebody new. Where nothing is known, it is a joke about nobody in particular.
- **The line has no name in it.** The tension comes from the gap: first the line, then the roll, then the name. It also means that the line is a normal part of a voice pack, recorded once and for everybody.
- **The name is a take of its own,** see [decision 1133](1133-a-sentence-with-a-name-is-one-take.md), shouted, and with a vowel drawn out for a voice that acts. A voice that doesn't act may spell capitals, so it gets the name as it is written. All names are asked for as soon as the host begins to speak, so that nobody waits for them. Where there is none, the name of the pack takes its place, and where that is missing too, this player is left out: a band without a name is worse than none.
- **It is part of what the host says,** not a call of its own. So the first dart ends all of it at once, and "Game on!" waits however long it takes.
- **From a speaker, each of them is a sound of their own,** without the march, see [decision 1137](1137-the-page-says-what-the-speakers-play.md).
- **The march goes round and round,** as nobody knows how long a line lasts, and breaks off with the name.

## Consequences

- Five more sounds, about 200 KB together, load when somebody walks on for the first time, and never without the show.
- A device with little memory has the roll and the band, but no march.
- With a voice that costs something, the names of an evening with four players need about 65 characters and those of eight about 130, once a month.
- Behind the caller, the march and the crowd are more than 20 dB below the voice, and the band more than 25. We measured it with a program that writes down speech and 24 sentences, through the small speaker of a tablet and with some noise in the room: over the march and the crowd it understood about as many as without them, over the band as it was before not even half as many.
- The bot has the sound that every pack has for it. A name of its own needs its sound first.
