---
description: "Why the bot has a first name from a fixed pool in the language of Home Assistant, which every screen writes with (Bot) and every voice says alone."
---

# The bot has a name from a fixed pool

- Status: accepted
- Date: 2026-12-27

## Context

The bot was called *Bot* everywhere, on the scoreboard, by the caller and in the history. That is right and says little: nobody cheers against *Bot*, and the caller sounds like a machine that talks about a machine. A name makes it an opponent. It must never look like a person, though: not on a screen, not in the statistics, and not to an automation.

## Options

1. **A name that somebody types:** personal, but nobody does it before a game, and the voice packs can't know it.
2. **Names from anywhere,** such as a list on the internet or an engine: endless, but another request, a surprise now and then, and no recorded voice can say them.
3. **A fixed pool:** some forty first names in each language of the integration, drawn by chance.

And for the word *Bot*: a badge beside the name, a sign in front of it, or a part of the name.

## Decision

Option 3. `bot_names.py` holds the pool: forty names each in German, English, Spanish, French and Dutch, of seven letters at most, easy to say and none of them a call of the caller. A voice pack can record all of them, so names may join the pool at its end, and none leaves it.

- **On a screen it is *Nora (Bot)*,** put together at one place, `botTitle` of the cards. Where a name has no room, it is cut before the bracket, never in it.
- **For the ear it is *Nora*.** The caller of the scoreboard, the voice assistant and the sayings get the name without the bracket. The events say "Bot" in their `call`, as before, and have the words with the name in `named`: every name makes new sentences, some three times as many characters over twenty matches, and nobody pays for that who hasn't asked for it. So the practice caller has a switch, which is off.
- **For everything else it stays the bot.** Its seat has no name, as before, and `bot: true`; the first name is a field of its own, `bot_name`. So no profile, statistic or leaderboard finds a person, and automations and skins that ask for the bot work as before.
- **No name twice:** another one in every new match, none of a player in the game or with a profile, without regard to case and accents and by the first word alone, as Nora K. is Nora for a caller, and the boards of a home know each other's; and none again before the pool is through. A rematch and a restart of Home Assistant keep it. A player who joins with its name keeps theirs, and the bot takes another one.

## Consequences

- The name is drawn by the integration, not by a card, so that every screen shows the same one. The die on the new game screen asks for it with a websocket command.
- A voice pack without the names says *Bot* where a call needs somebody, such as whose turn it is, and leaves the name out where it doesn't, as in "Game shot, and the match".
- Another language of the cards needs its own forty names.
