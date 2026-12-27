---
description: "Why ElevenLabs speaks through the client that Home Assistant keeps, and why the limit of a voice that costs is kept in one place, before each sentence."
---

# ElevenLabs through Home Assistant's client, within a limit

- Status: accepted
- Date: 2026-12-26

## Context

ElevenLabs has the most lively voices, and a free account has 10,000 characters a month, enough for all calls of a game. With what the caller has to say besides, a voice in German counts up to 21,000. Its expressive models take a mood as a tag in the text, and act more or less by a number called stability. A referee's "forty-five" wants a steady voice, a 180 none at all.

Home Assistant has an integration for ElevenLabs. It has the key, and takes the voice and the model with each sentence. Stability, similarity and the rest are one setting for everything it says. It also doesn't tell how many characters the account has left.

It is the first engine of the caller that somebody may pay for by the character. A recording that starts with a tap and spends a month's credits on calls that a game says once a year is no good surprise.

## Options

1. **Everything through Home Assistant's engine,** with voice, model and tags. Clean, but one stability for all calls, no credits, and Home Assistant cuts a text of two sentences into two requests, of which only the first has the tag.
2. **A key of our own.** Everything is possible, but somebody has to enter the key twice, and HomeDarts would have to keep a secret.
3. **The client that the integration keeps while it is loaded,** in `runtime_data` of its entry.

## Decision

Option 3, with option 1 behind it. HomeDarts never reads the key: the client has it. `elevenlabs.py` asks this client for each sentence with its settings, and for the models and the credits of the account, which cost nothing, and, where Home Assistant doesn't keep them, as up to 2026.10, once for its voices.

There is no clean way in Home Assistant for this. An integration offers others its entities and actions, and what it keeps for itself may change with any release. So this is a convenience that may break, and it is built that way: a client that doesn't look as expected is left alone, and ElevenLabs then is an engine like every other, with the voice, the model and the tags, and only the stability of its own settings. Two tests notice a change before a user does. `tests/test_elevenlabs.py` compares what is used with the source of the integration in the Home Assistant of the tests, which Renovate brings up to date. The browser test sends a recording through the client that Home Assistant installs, also in the nightly run against the next release; its answers come from a function instead of from the internet.

### The limit is a promise about money

Whatever happens, less is recorded rather than more. So one place decides about every sentence that somebody may get a bill for, `voice_budget.py` on the server, and no page, action or timer goes around it:

- **It belongs to the engine, not to a pack.** The bill comes from the provider, and a pack can be copied, deleted and recorded anew. All voices of an engine, the names of new players, the samples and the actions share one limit, kept in `.storage/homedarts.voice_budget`. The packs of 2.21 kept a count of their own for names, which it takes over.
- **The account counts as the limit does.** What ElevenLabs says that is left is a second limit, asked for before each task and once a minute during it, also for an action without a limit: an account that goes on after its credits would send a bill for it. A sentence that is on its way isn't in that answer yet, so it is taken off, and of two answers of a month the lower one counts for a task. An account that says nothing leaves the limit alone, and the settings say so.
- **A sentence counts before the engine hears it,** and the count is on the disk by then: it is read again, because Home Assistant only logs a disk that takes nothing. A failure, a timeout, a restart or a power failure forgets nothing. Only what the provider itself says that a sentence has cost, in the header `character-cost`, corrects it. The price of a model comes from the account, never from the page, and so does that of a voice: some older ones of the library have a rate of their own, `sharing.rate`, by which every price is multiplied that HomeDarts shows or counts. The rate depends on the plan of whoever speaks as well, so it is an estimate until the header says more. Where nobody names a voice, as for the words on the speakers and in an action without `voice`, the rate is that of the voice in the options of Home Assistant's integration, which speaks then. A voice that Home Assistant hasn't heard of is asked for before it speaks. Where nobody tells the rate, or it is no number, ten times the price counts until the header says more, as no page of ElevenLabs names the highest one. Home Assistant passes no header on, so there it stays at that until somebody tells the rate.
- **A month opens once.** It is that of the account where the account tells when it turns, else that of the calendar. A clock that goes back opens no month a second time, and a sentence counts in the month in which it was said. Where the account tells its turn only later, what was said before counts in its month as well.
- **Around the turn, a sentence counts in both months.** Nobody knows which month the account counts it in: its answer is up to a minute old, its clock isn't ours, and a sentence takes a moment. So the new month begins with what was said in the last five minutes before the turn, and with everything after it until the account tells the next one. While the account is silent, that is a day before the turn, and a day after it the new month begins without its word.
- **"Not now" is not "no".** An engine that is busy, slow or out of reach is asked once more a moment later, and then half a day later at the earliest. Only an answer about the question itself takes a mood out of a recording, and only when it comes twice.
- **A voice that is refused is asked for once.** Only the codes that ElevenLabs documents for it count, by the voice, or by the voice and the model where a plan may lack that one, and only a success takes them back: a tap, and an automation that calls the action, ask for one character first. The action names no model, so what is refused there says nothing about a pack that has one. Everything else may pass, such as a bill that is still open. Of its default voices, no code counts: ElevenLabs switches them off on a day that it has named, and doesn't say what comes after it. An old identifier may lead to another voice, which nobody would notice before it says a name. So a pack keeps the last day of its voice, and from the day after, only a tap asks for it. An account no longer lists such a voice then, and many people update only in the new year, so HomeDarts has [the list of ElevenLabs](https://elevenlabs.io/docs/help-center/product/voices/my-voices/what-are-default-voices) as well, with nothing that no page of ElevenLabs calls a default voice. What the account says of a voice counts first.
- **A voice that nobody has named ends by a refusal alone.** The words of a speaker, and a pack of an action without a voice, come in the voice of the options of the integration, which Home Assistant has set to the first one by name. That is a default one in many accounts, and nobody chose it for HomeDarts. If HomeDarts stopped asking on the day after its last one, speakers would fall silent although ElevenLabs may still answer. So it says it beforehand, in the settings of the speakers and in the repairs, with the successor that ElevenLabs names, and leads to these options, which belong to the integration: HomeDarts changes none of them. From that day on, it goes on asking, and only what ElevenLabs refuses counts. A refusal is kept under the voice that was heard, so another one in the options starts anew. Nobody taps to try a voice again on a speaker, so after a refusal its words ask once an hour: a question with each name would use up the limit, which pays for the names in the packs as well.
- **Without a limit, nothing is recorded** in the settings and nothing by itself. Samples and the names of new players, which 2.21 recorded with a yes, stop together at 500 characters. The action is the exception: whoever wrote an automation that names a paid engine has said yes to it, and a release in between must not break it. It records without a limit, but no sentence twice, also in a pack of the settings, whose model and feeling it keeps, answers with the characters it has counted, and a repair suggests a limit.
- **The number before a tap is the number afterwards.** The settings ask for what is still to be recorded, in the pack that this tap would complete, and say how much of it fits into the month. What doesn't comes later, so the order counts: names, what a game needs, then the sayings by how often each is heard, measured with players of the tests. A pack without a saying keeps silent there, so a part of them is no broken voice.
- **Whether a pack goes on by itself** the next month, also with the calls of later releases, is a question that the settings ask before the first recording and that has no answer of its own. When the account has no credits, the recording stops as well.

A test throws random events at it: errors before and after the bill, restarts, a wrong clock, two browsers, an automation, new players, a limit that changes, and an account with little in it that somebody else uses as well. At no moment may the bill be higher than what somebody allowed, or than what the account had. Another one lets several sentences at a time go on across the turn of the month, with a clock that is up to 20 hours off and an account that is silent at times.

### A new voice, without leaving the settings

The same client also lists the library of ElevenLabs, takes a voice from it and makes three proposals from a description. `elevenlabs_library.py` and `elevenlabs_make.py` use it for that, under the same rule: a client that doesn't look as expected is left alone, and the settings then say how to do it at elevenlabs.io.

- **A description costs as a sentence does.** ElevenLabs counts the characters of the sample once for all three, so they go through `voice_budget.py` before it hears them, and the button names the price. The three stay with the server until somebody takes one or asks for others: a page that is closed loses nothing that is paid for.
- **The library costs nothing** and takes no place for own voices. Left out are the voices that count more than usual, and those whose every text ElevenLabs checks first, which could refuse a saying in the middle of a recording.
- **The page names a voice, never an address.** The server takes only what it has listed itself, and loads a sample only from the storage of ElevenLabs, without the key.
- **A voice of the library belongs to somebody else.** So the settings say for how long it stays once its owner takes it back, HomeDarts looks once a day whether that has happened, and a notice comes before the last day.
- **A paid plan may end.** The voices of the library then record nothing new, which the plan of the account says before ElevenLabs does. So nothing is asked for in vain, and the settings say in time what to record before. For a voice of one's own, ElevenLabs promises free accounts a place but not expressly the API, and neither do the settings.

## Consequences

- An engine whose provider bills something that nobody sent, such as a minimum for each sentence, and doesn't say so, can cost more than was counted. ElevenLabs says it.
- What somebody else uses of the same account isn't in the limit, only in what the account has left, up to a minute late.
- Whoever has used up the credits and would pay for more can't do it through HomeDarts. That is the lesser evil: nobody gets a bill by surprise.
- Whether an engine is asked for one sentence at a time matters: the answer about the cost comes with the sound.
- A clock that is more than a day off while the account is silent can open a month too early, or count in the one before. Nobody could know. The month of the calendar, for an account that never tells its own, is always that of our clock.
- A recording right before the turn of the month leaves less for the new one, as it counts there as well.
- The model costs of today are in `moods.py` for the case that the account doesn't tell them.
- A model that doesn't act would read a tag aloud, so only `eleven_v4`, `eleven_v4_turbo` and `eleven_v3` get tags.
- A key that Home Assistant's own guide describes may read voices, not add any. Whoever takes or invents one gives it more permissions, and the settings say which and where.
- The successors of the default voices are a list of ElevenLabs from December 2026, in `elevenlabs_library.py`. It can go once nobody has a default voice any more.
- Speech to speech, sound effects and music go past Home Assistant's integration as well. Whether they may use the same client is decided with them.
