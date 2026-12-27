---
description: "Why a call that somebody speaks themselves is a file of the voice pack like any other, why no engine ever says it over, and why it needs https."
---

# What somebody says themselves stays

- Status: accepted
- Date: 2026-12-27

## Context

A voice from an engine says everything, and the one call that everybody at home waits for, the 180, is the one that somebody would love to shout themselves. A voice pack could take such a file for a long time: whoever knew its folder and its name put it there by hand. Nobody did.

## Options

1. **A pack of one's own,** with nothing but what somebody has spoken. It would leave out most of what the caller says, or somebody would speak several hundred calls.
2. **A second folder over a pack,** whose files go first. Every screen, every automation and every export would have to know of two places.
3. **A file in the pack of the engine,** in the place of the engine's.

## Decision

Option 3. *Say it yourself* in the settings of the caller takes a call or the name of a player with the microphone, cuts the words out and puts them into a pack that HomeDarts recorded.

- **It is a file like any other,** named like the engine's, so nothing that plays a pack needs to know of it. The hidden file of the pack says which calls they are.
- **It replaces all takes of the engine.** Whoever has shouted the 180 wants to hear that, and not the engine every second time. Several takes of their own change with each other.
- **No recording says it over,** also not one with another voice. What somebody has spoken can't be made again by a machine, so the pack doesn't ask the engine for it. A file that somebody put there by hand is put aside, not deleted, and so is the next one.
- **Removing it gives the call back** to the engine, which says it again: by itself where that costs nothing, with a tap where it may.
- **The room says how loud silence is.** An engine is silent before and after its words, so a hundredth of the loudest moment is a good border there. A room hums, and its loudest moment may be the tap on the screen. The quietest moments before and after the words are the measure instead, and what stands out of them for longer than a tap is a word. The page brings it to the level of an engine: a speaker plays the file for an automation as it is. A room that is loud next to the voice covers soft endings, and no cut finds what nobody can hear. The page says so and leaves it to whoever listens, as most calls are whole there.
- **It comes along into another voice** when somebody wants that, as a copy. The settings ask, since nobody would think of it: the calls would only be missing one evening.
- **The name of a player goes along with the player.** A rename takes it along, as the player is the same. Once the player is gone, it leaves the pack, since it is a recording of a person's name in a person's voice, but nothing deletes it: whoever removes the only board, or deletes a profile by mistake, would lose what no machine can say again. It lies in a hidden folder of the pack and comes back with a player of that name. A bot is none: its first names are those of many people, and the voice of somebody who is gone would call a machine. So its names stay in a pack only as the engine has said them, and it takes no name that somebody has said themselves. A real voice that stays on a disk is nothing to find out by chance, so the dialog says it before it deletes the player or merges two of them, with the way to remove it for good. After a rename, it says that the caller goes on with the old name, and has the microphone for the new one.
- **All of it, or nothing.** Whatever needs room on the disk is written first, beside what is there. Only then do the files of the engine go, so a full disk leaves the pack as it was.
- **It stays at home.** The page sends a WAV file to Home Assistant and to nobody else, 15 seconds at most. A voice that somebody shares from the settings has nothing of it.

## Consequences

- Browsers give the microphone only to an address with https. Where Home Assistant has none, the settings say so, and the rest of the voice works as before.
- A pack that is shared as a folder has the voice of whoever spoke in it. The documentation says that where it explains the button.
- Packs that somebody copied from elsewhere stay as they are: HomeDarts changes only what it recorded itself.
