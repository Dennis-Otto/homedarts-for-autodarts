---
description: "Why the caller hosts the evening with sayings about the match itself, how the board knows what is true of whom, and why none of it is a switch of its own."
---

# The host speaks of what is true

- Status: accepted
- Date: 2026-12-27

## Context

With sayings ([1097](1097-the-board-decides-what-the-caller-says.md)), the caller comments on visits. Whoever leads through an evening does more: he welcomes people, says who plays whom and why that is worth watching, knows where the match stands, and ends the evening. Such words are about two players at once, and only good while they are true: "three in a row for Alex" is embarrassing after two.

## Options

1. **Lines without facts,** such as "Let's go!" before each match. Always true, and nobody listens after the third one.
2. **A setting and a voice of its own for the host.** One more thing to understand, for something that belongs to the caller.
3. **Sayings that ask for a fact,** chosen by the board that remembers the evening.

## Decision

Option 3. `host.py` says at each moment what is true and of whom, such as `last` for the winner of the last match and the one who lost it. A line asks for that, and may name both. **The board chooses first whom the host speaks of, once for all languages,** and then the words of each, so that two screens in two languages speak of the same player.

What is rare goes before what always fits: a comeback before a level match, a rematch before "who plays whom". Each line comes once in an evening, and the host speaks more rarely than there are moments: always at the first match, then as often as somebody chose for the sayings.

**Everybody hears the host, so he is as mild as the one who minds most wants him.** His words before a match or a leg come before "Game on!" and go with the first throw. After a match he asks for another one, once.

**A break is not the end of an evening.** He says good night to a long one only after fifteen minutes without a dart, or when somebody ends it by hand, and again after another match. Whoever comes back sooner, after five minutes or more, is welcomed back, at most once an hour. A good night in the first break was the first thing that the review found: the evening went on for two hours after it.

**A bot waits for him, a person doesn't.** A bot throws after two seconds, into every line of the host. So where it begins a leg, the host takes one of at most 75 letters, and the bot waits until that is said, for six seconds at most. It does so only while a page has told Home Assistant that somebody sees and hears the caller there: most play without him, and a game of theirs is as fast as before. A dart of a person ends any line at once.

**An evening has a thread.** At its beginning the host asks who stops the winner of the last one, and the match or the good night answers it. The answer is told only where the question was, so nobody hears "the question was" out of nowhere, and the evening itself remembers who was the first to beat the winner, so nobody hears "nobody did" where the host had no time for the answer. A joke works the same way: the first 26 of an evening is explained, later ones build on it, and a win with 26 left pays it off.

**It ends with prizes that are true as well.** Everybody who can be called by a name gets one, from the last to the first, for what this player did more of than anybody else today, or for being there. Who has heard "I still need you today" is told why. Two prizes for the same thing, a prize drawn by lot and a list of numbers were left out: the first two aren't true, and nobody listens to the third. "More than anybody" includes the guests and the bot, whom he can't call: a prize that one of them would win isn't given, as "the highest visit of the day" for the second best is no truth. Prizes for what went wrong were on the same beginner nearly every evening, so nobody gets one twice in a row. The host works each step out when it is due and keeps no list of names.

**A tournament has one ceremony, wherever its boards hang.** It is at the board of the last match, for everybody who played at any of them, as mild as the mildest of them, and the other boards have no winner of their own to crown that evening. Two ceremonies at once, each with another winner, were what the review heard.

**One number says how tense a match is,** `tension` from 0 to 4, by what the next dart can decide and how close the leg is to its end. The host needs it to say less when it counts, and so does a light, so the scoreboard entity has it.

**How long a line may be goes by its moment:** about five seconds between two visits, ten while nobody can throw.

There is no switch of its own: *How often* and *How cheeky* hold for the host as well, and *Never* silences him.

## Consequences

- What the host says of a match is a fact in the journal with the seats, the words and, for a line that greets it, the name of the room. So a later version can add what else belongs to a show without another way to the screens: a whole sentence recorded ahead with the names in it, as chance comes from a seed and the next line can be known before it is due; music for a walk-on; or a sentence written elsewhere, with these lines for when none comes.
- The name of the room comes from the area of the board in Home Assistant, and a recorded voice records it like the name of a player: only the engine chosen for that voice gets it.
- A fact about the evening that no line asks for costs nothing, and a new line about a known fact needs only its line in the file.
- A player who leaves the match takes along what was said of them, also as the second one of a line.
- The evening remembers who played the last match, who won how often in a row and how often each has won against each other one, which an undo takes back like everything else of it.
