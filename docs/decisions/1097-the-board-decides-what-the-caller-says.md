---
description: "Why the integration decides what the caller says besides the numbers, why the sayings are data in each language, and how they stay funny and out of the way."
---

# The board decides what the caller says besides the numbers

- Status: accepted
- Date: 2026-12-26

## Context

The caller read out numbers. People who play together want somebody in the room: a comment after three misses, a wink at the third 26, praise for whoever recovers. Such a joke lives from its moment and dies when it comes twice, comes late, comes over a call that matters, or hits somebody who has a bad day.

A home has several screens at one board, in the languages of their users, with the browser's voice or a recorded one. What was said has to be known over the games of an evening, and a correction or an undo can make it untrue.

## Options

1. **The scoreboard decides.** It has everything of the game that it shows. Two screens would say two jokes, each would remember its own evening and forget it with a reload, and the pace of the darts reaches it late.
2. **The words come from a language model.** Always new, never quite safe for a room with children, a service on the internet or a slow computer, and no voice pack could record them.
3. **The integration decides, from sayings that people wrote,** as it does with the tricks ([1010](1010-the-integration-tells-what-happened.md), [1040](1040-the-integration-remembers-the-evening.md)).

## Decision

Option 3. `sayings.py` finds the moments of a visit and chooses, and the journal tells the saying as a fact, so whatever takes a visit back takes it back as well. Chance is thrown once for a visit.

**The words are data in the language in which they are said,** and none is a translation: a joke that is translated is none. So an identifier belongs to one language, and a fact names one saying for each of the five. A screen takes that of its voice.

**Moods, not sounds.** A saying has a mood in our own words, such as teasing or sleepy. The browser's voice gets a speed and a pitch for it, and a recording what its engine understands. A pack that lacks a saying is silent instead of mixing two voices, and the crowd alone reacts.

**Three levels,** and the mildest is the default. Swearing is only in the third, which asks before it is switched on. All of them are about the throwing: nothing about looks, body, origin, gender, religion, illness or family, and nothing sexual about a person. A test keeps the swear words out of the first two; the rest is for whoever reads a new saying.

**Fair and rare.** Nobody is teased twice without a kind word in between, nobody hears more than two in a row while others play, and none comes twice in an evening while others of its moment are left. A player who holds a dart for long hears of it once in an evening at most: some can't let go of it, and that is no joke for them. Each player's pace is measured against their own.

Whoever is simply slow is asked once where they are: the call teaches the caller their pace. A second one needs a pace that is known, a turn that is far from it, and ten visits of peace before.

**It only fills a silence.** In the queue of the caller, the next dart ends it. Every other call waits for its end: at first they ended it as well, so whoever pulled the darts after two seconds heard hardly any of them to its end. Nobody says anything before a dart that can win the match. A screen that was away says nothing of what it missed.

**A visit has one saying at most, chosen once.** As long as its darts are the same, the board keeps it, whatever changes in the settings. When somebody doesn't want it, the fact goes, every screen falls silent, and nothing comes in its place.

**In doubt, the milder one.** While somebody plays along who is left out of the cheek, nobody swears at anybody. The list in the settings shows and plays only what may be said. A backup that is restored keeps the lock for children, the milder of both levels and all bans, as nobody restores one to hear swearing.

**The settings belong to the board, not to a card,** and to no visit, so an undo doesn't bring back what somebody banned. A ban holds for every board. Whoever may control the board may choose, as at a tablet on the wall; only an administrator takes the lock for children off.

It is on by default, now and then and nice, as the tricks were: who switched the caller on wants to hear him, and it takes one tap to stop it.

## Consequences

- A saying needs a line in a file, and nothing of the code.
- An identifier is never given again, as bans and recorded sounds go by it.
- A new language of the integration has no sayings until somebody writes them; the caller then has the English ones.
- A voice pack that the integration records has the sayings up to the level that some board wants, after the calls that every game needs.
- The practice caller on the speakers of the home doesn't say them yet: it hears the events of the board, and a saying is none so far. Skins don't see them either.
