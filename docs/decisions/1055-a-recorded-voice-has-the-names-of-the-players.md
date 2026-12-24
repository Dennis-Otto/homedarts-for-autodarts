---
description: "Why a voice that HomeDarts records has the names of the players, only the chosen engine gets them, and the browser joins the sounds."
---

# A recorded voice has the names of the players

- Status: accepted
- Date: 2026-12-24

## Context

Voice packs give the caller a real voice ([0015](0015-voice-packs-in-the-file-names-of-darts-caller.md)), but nearly nobody found the action that records one: it asks for an engine, a language and a folder. Its pack had no names, so "Alex, you require 40" was half a person and half the robot of the browser, with a hole between them. A name is personal, and some engines speak in the cloud.

## Options

1. **An engine speaks every call as it comes.** Every name and every call sounds right, but each waits for the engine, a scoreboard is silent without it, and an engine in the cloud hears the whole evening.
2. **Everything is recorded once, the names of the players too,** and the sounds of a call are joined as they play.
3. **The files are cut and leveled when they are recorded.** It needs a decoder on the server for every format, and does nothing for the packs that are there.

## Decision

Option 2. The settings of the caller record a pack in the background, and choose it as the recording starts. The hidden file of the pack keeps its engine, language and voice, and the file of each name. After each finished leg, and when a player is renamed or deleted, the integration compares these names with the profiles of all boards and records or removes the difference, in the pack's own engine and voice. A name is removed only while every board is loaded, as a board that is away can't tell who is gone.

A name goes only to the engine that somebody chose for the pack, where the settings say whether it speaks at home, by the `iot_class` of its integration; one that doesn't say so counts as being on the internet. The action `homedarts.generate_voice_pack` records no names, as nothing tells an automation where they go. Packs without the hidden file, and files in a pack that aren't in its list of names, are never changed.

Packs get shared, and the engine of another home often has the same name here. So the hidden file also has the home that recorded the pack, as a hash of the instance ID of Home Assistant: a pack of another home is a copied one, which gets no name and loses none. A pack that the action recorded stays without names, since the tap that brings it new calls says nothing of names or of where its engine speaks.

The browser finds the first and the last tone of each sound as it loads, puts the sounds of a call on the clock of its audio context with the pause of a comma, and plays the sounds of a pack that the integration recorded equally loud. A pack from elsewhere keeps the loudness that its maker gave it.

## Consequences

- Every call of the caller has a sound, 474 in all, and the browser's voice speaks only while a pack is recorded or lacks one.
- A new call of the caller needs its words in `pack_words` of `voices.py` and its sounds in `callerSounds` of `caller.js`. A pack from before gets it with a tap, since recording costs time and, with some engines, money.
- After a new installation of Home Assistant without its backup, a recorded pack is a copied one: it still speaks, and gets new names and calls only when it is recorded again.
- Calls whose number of sentences is too large for a file each, such as a checkout route, are joined from the sounds of their parts.
