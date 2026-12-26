---
description: "Why ElevenLabs speaks through the client that Home Assistant's integration keeps, what happens when that changes, and why a voice that costs has a budget of its own for each month."
---

# ElevenLabs through Home Assistant's client, within a budget

- Status: accepted
- Date: 2026-12-26

## Context

ElevenLabs has the most lively voices, and a free account has enough characters for a whole voice. Its expressive models take a mood as a tag in the text, and act more or less by a number called stability. A referee's "forty-five" wants a steady voice, a 180 none at all.

Home Assistant has an integration for ElevenLabs. It has the key, and takes the voice and the model with each sentence. Stability, similarity and the rest are one setting for everything it says. It also doesn't tell how many characters the account has left.

It is the first engine of the caller that somebody may pay for by the character. A recording that starts with a tap and spends a month's credits on calls that a game says once a year is no good surprise.

## Options

1. **Everything through Home Assistant's engine,** with voice, model and tags. Clean, but one stability for all calls, no credits, and Home Assistant cuts a text of two sentences into two requests, of which only the first has the tag.
2. **A key of our own.** Everything is possible, but somebody has to enter the key twice, and HomeDarts would have to keep a secret.
3. **The client that the integration keeps while it is loaded,** in `runtime_data` of its entry.

## Decision

Option 3, with option 1 behind it. HomeDarts never reads the key: the client has it. `elevenlabs.py` asks this client for each sentence with its settings, and for the models and the credits of the account, which cost nothing.

There is no clean way in Home Assistant for this. An integration offers others its entities and actions, and what it keeps for itself may change with any release. So this is a convenience that may break, and it is built that way: a client that doesn't look as expected is left alone, and ElevenLabs then is an engine like every other, with the voice, the model and the tags, and only the stability of its own settings. Two tests notice a change before a user does. `tests/test_elevenlabs.py` compares what is used with the source of the integration in the Home Assistant of the tests, which Renovate brings up to date. The browser test sends a recording through the client that Home Assistant installs, also in the nightly run against the next release; its answers come from a function instead of from the internet.

An engine that may cost gets a budget with the recording: how many characters a month it may use for this voice. The settings say before how many the voice counts and, where the account tells, how many are left. The pack fills in the order of what a game needs most, and stops before the first sentence that the budget doesn't reach. Whether it goes on by itself the next month, also with the calls of later releases, is a question that the settings ask before the first recording and that has no answer of its own: nothing is spent without somebody who said so. It can be changed later, as the limit can. When the account has no credits, the recording stops as well, and asks again at the earliest half a day later. Without a yes, as in a pack from before, only a tap records new calls.

## Consequences

- Samples in the settings count at ElevenLabs, but not in the budget: each is a tap of its own, and the settings say what it costs.
- The month of the budget is that of the calendar, while an account fills up on a day of its own. In between, a voice may wait for credits although its budget is new.
- The model costs of today are in `moods.py` for the case that the account doesn't tell them.
- A model that doesn't act would read a tag aloud, so only `eleven_v4`, `eleven_v4_turbo` and `eleven_v3` get tags.
- Voice design, speech to speech, sound effects and music go past Home Assistant's integration as well. Whether they may use the same client is decided with them.
