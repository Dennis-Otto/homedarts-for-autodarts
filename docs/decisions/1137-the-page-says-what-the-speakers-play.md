---
description: "Why the scoreboard decides what the speakers of Home Assistant play, why each call is one mixed file, and why what comes too late is left out."
---

# The page says what the speakers play

- Status: accepted
- Date: 2026-12-27

## Context

The caller, the crowd, the films and the sounds of a skin came out of the screen alone. A first Chromecast that shows the scoreboard stays silent, and people have better speakers in the room. Home Assistant has media players of every kind, but `play_media` only hands over an address: the player fetches the sound, fills a buffer and plays, between half a second and three seconds later by reports and estimates, and none of them tells when it is heard. A HomePod takes more than two seconds, 1.5 of them the buffer of AirPlay. Most players also replace what they play by the next address, and each new one costs the whole delay again.

The rules of what is said and when are in the page: [1062](1062-the-caller-says-what-still-holds.md) and [1086](1086-a-dart-ends-what-only-prepares-it.md) took the caller many rounds to get right.

## Options

1. **A caller of its own in Python.** Works without an open page. It would hold every rule a second time, in five languages, and the two would drift apart.
2. **One endless stream of everything that the page sounds.** Simple for the page and complete, but every player buffers a stream for several seconds and drifts, and it takes the speaker for the whole evening, music included.
3. **The page decides, Home Assistant plays:** each time, the page sends what is to be said with the sounds behind it, and Home Assistant makes one file of it.

## Decision

Option 3.

- A page sends a cue sheet: voice, sounds, and how long the play may wait to begin. `speakers.py` mixes one WAV and gives the players its address. The function takes no page, so an automation or a director of the show can call it later.
- One of the open scoreboards of a board leads, and the others stay silent for what the speakers say. One that somebody sees comes first, and of those one with a recorded voice, so the words don't depend on which page was open first. Where none is open, nothing plays: the blueprints are there for that.
- What a speaker gets goes by its delay, measured by ear in the settings. Single darts come from a speaker of up to 0.7 seconds, the score of a visit from one of up to three, a leg or a match from any. The rest stays on a screen with sound.
- What would come after the next player's first dart is left out. A film starts later by the delay, so that picture and sound come together. It waits for nothing else for long: 1.5 seconds for a speaker that is busy, and four seconds in all. Then it begins at once, with its sound from the screen.
- A [saying](1097-the-board-decides-what-the-caller-says.md) goes in the same sound behind the score, instead of costing the delay once more. The answer to a play tells when each part of the voice ends, so the next dart takes the place of the saying and of nothing else. The calls that come with the takeout wait for its end: at first they took its place as well, and hardly any saying was heard to its end.
- [The victory in a match](1123-the-page-stages-the-end-of-a-match.md) goes to a speaker as one sound, with the blow, the crowd and the band, as its cue sheet is the same. The music under the end of a match never does: it would come seconds late, break off after the dart that it has to be silent for, and each call would cut it off. It stays on a screen with sound.
- [Whoever walks on](1147-everybody-walks-on-once-in-an-evening.md) before a match has a sound of their own there, which ends with the crowd, and the next one waits for that. All of them in one would be longer than a play may be, and a speaker that can't stop would go on for half a minute after the first dart. The price is the delay once more for each of them, which the bot waits for as well. The march has no place in it, as a sound that goes round until a line is over can't be mixed before. A page that hears of new players tells their seats by `homedarts/speaker_show` and keeps its line: with a new one, another page could take the lead in the middle of a walk-on.
- What a speaker with *Only the calls* leaves out, a screen with sound plays in time with the words, as the answer tells when each of them ends. Before every step it asks whether the call still counts: an undo takes it back for good, also where the speaker can't be stopped.
- The next call of a board takes the place of what only follows its words, the crowd or the band, wherever a new sound replaces the old one. That is so on every player that doesn't announce, and on three that do: a clip of a Sonos [may interrupt](https://docs.sonos.com/reference/audioclip-loadaudioclip-playerid) another one of low priority, and Home Assistant gives none of them any other; ESPHome and a Squeezebox play the new announcement at once. Music Assistant plays announcements one after the other, so "Game on!" waits there until the band is through.
- Boards that share a speaker wait for each other. Where one would wait for longer than its call may, such as for the band of the other, Home Assistant says so at once, and the page says it itself.
- A page that nobody sees doesn't count as one that says a bust: it may be asleep in a pocket, and its connection holds on for a minute or more.
- [A sentence with a name in one take](1133-a-sentence-with-a-name-is-one-take.md) may take an engine seconds. A call doesn't wait for it, as everybody waits for the call. The sentence then comes by itself, after the crowd, instead of being paid and not heard.
- A bot waits for the host as much longer as the speaker is late, by one message of each page: `homedarts/speaker` says what somebody hears there, and who walks on.
- A speaker never holds up a game. One that fails is left alone for a minute, and the screens speak.
- What the caller borrows from a speaker goes back, the volume and the music each on its own (`borrowed.py`). It is on the disk until then, so a restart loses neither. A volume that nobody knows is never changed, and a hand on the volume wins over the caller.
- Whoever controls a board decides about the words that an engine says, but not about the bill: they go through the same purse as a recording, whose limit of the month holds.
- Samples are mixed in Python and sent as WAV. FFmpeg decodes each sound once. An FFmpeg for every call took 102 ms on a fast PC, which would be about half a second on a Raspberry Pi 4 by an estimate, and the join of two sounds in memory 0.3 ms. A film of 20 seconds with words over it takes half a second on that PC. Python does one thing at a time, so this happens in pieces of a millisecond: the event loop of Home Assistant waited 5 to 28 ms for it at the longest, and up to 160 ms before.
- A speaker has no login, so each sound has an address of 128 random bits for two minutes. The signed paths of Home Assistant hold for a day and are too long for some players.

## Consequences

- Loops, the music under the end of a match, the hits of a skin, the heartbeat and the tunes of the tricks stay on the screen, as they are worth nothing half a second later.
- A group that somebody made in Home Assistant tells neither the volume nor the music of its speakers. So HomeDarts changes neither of them there, and the page for users says to choose the speakers one by one.
- A page has to be open. On a Chromecast, the scoreboard itself is one.
- The delays in `DELAYS` are estimates where no maker names a number. Whoever measures better ones changes them there and in the [table for users](../speakers.md#how-late-is-it).
- A new kind of call needs its place in `callPlace()` of `speaker.js`; without one, it counts as the score of a visit.
