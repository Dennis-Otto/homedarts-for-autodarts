---
description: "Develop the integration: the building blocks of the cards, the tests, the Docker end-to-end and browser tests, the screenshots, the live demo and the CI."
---

# Development

[← Documentation](README.md)

## Project layout

| Path | Contents |
| --- | --- |
| `custom_components/homedarts/` | The integration |
| `custom_components/homedarts/frontend/` | The seven dashboard cards and the automatic dashboard, [a file for each and those that they share](#the-files-of-the-cards), which a browser gets [as one file](#one-file-for-the-browser) |
| `custom_components/homedarts/frontend/homedarts-card.js` | The card module: it names every file of the cards, makes their elements and registers them, imported with the first card on a page |
| `custom_components/homedarts/frontend/homedarts-strategy.js` | What [every page gets](#how-a-page-gets-the-cards): stand-ins for the seven cards and the automatic dashboard's strategy element, registered before Home Assistant's five seconds run out, with the texts of the pickers; they load the rest from `homedarts-card.js` |
| `custom_components/homedarts/frontend/text/` | The [texts of the cards](#texts-of-the-cards), one file per language, which `texts.js` imports |
| `blueprints/automation/homedarts/` | Automation blueprints |
| `custom_components/homedarts/blueprints/` | The [blueprints of the release package](#blueprints-in-the-release-package), a copy of `blueprints/` with the fingerprint of every version in `blueprint_versions.json` |
| `tests/` | Unit and integration tests with `pytest-homeassistant` |
| `tests/frontend/` | Node tests of the card logic and of every card element in a browser DOM, including property-based tests with fast-check, and of the translation bot |
| `tests/e2e/` | Docker end-to-end test, demo instance, browser test and screenshot tool |
| `tests/fixtures/board_manager/` | [Recorded answers](#recorded-board-manager-answers) of Board Manager 1.0.7, 2.0.0, 2.0.2 and 2.1.0, which both doubles of the Board Manager answer like |
| `docs/` | Documentation and the [website](https://dennis-otto.github.io/homedarts-for-autodarts/), each German translation next to its page as `<name>.de.md` |
| `scripts/` | The checks, the [translation bot](#translation-bot) and the tools for media and diagrams |
| `.github/` | Workflows, issue forms, the labels in `labels.toml` and the settings of the [issue assistant](#issue-assistant) in `issue-assistant/` |

## The files of the cards

Each card is a file in `custom_components/homedarts/frontend/` with its class and the styles of that card alone, such as `scoreboard-card.js`, `training-card.js` or `status-card.js`. What several cards need is in files of its own. They build on each other from top to bottom, and none takes anything from one below it:

| File | Contents |
| --- | --- |
| `older-browsers.js` | What the cards do in a browser [older than those they are made for](scoreboard.md#browsers): the calls it lacks and the styles rewritten as it reads them |
| `texts.js` | The words, numbers and dates in the language and the formats of the user, and `escapeHtml` |
| `board.js` | The dartboard: its geometry, its beds as shapes, its styles and the colours that every card shares |
| `entities.js` | The options of every card with their defaults, the entities that a card reads, and what those say of the darts, the status of the board and the people behind the players |
| `page.js` | The page around the cards: light or dark, the overlay of a stream, full screen, the focus and what scrolls |
| `awake.js` | What [holds the screen on](#how-the-screen-stays-on) in full screen: the wake lock of the browser, or a silent video |
| `styles.js` | The [building blocks](#ui-building-blocks): shared styles and icons |
| `training.js`, `form.js`, `games.js` | What the entities tell of the training, of the form of a player and of the game being played |
| `game-panels.js`, `plans.js`, `players.js`, `tournament.js`, `lobby.js`, `game-menu.js`, `keypad.js`, `idle.js` | How a part of a card looks: a game, a training plan, the players, a tournament, the new game screen, what the menu does with the game, the keypad, the idle mode |
| `gotcha.js` | The hunt in Gotcha: how far ahead of whoever is at the board somebody is, and the easiest beds that send them back to 0 |
| `details.js` | The [large details](scoreboard.md#large-details) of the scoreboard: how wide each line can become, and the styles that share the room |
| `lobby-options.js`, `lineup.js` | The rules that each game can be played by, one entry each, for the new game screen and a page of a skin; who plays with whom: the order, other partners and even teams |
| `caller.js`, `aim-map.js` | What the caller says, in words or in the sounds of a voice pack, and where a player scores the most per dart |
| `card-caller.js`, `caller-queue.js`, `caller-voice.js` | The caller of a scoreboard with its button and hints, whose turn it is among the calls, how they sound, and the crowd after a 180 |
| `voice-picker.js`, `voice-names.js`, `voice-sentences.js`, `shared-voices.js`, `new-voice.js`, `library-voices.js`, `invent-voice.js`, `free-voice.js` | The voice of the caller in the settings: the voices that are there and the recording of a better one, the names, the whole sentences, the voices of others, and the ways to a new voice, each a layer on the one before |
| `second-voice.js` | [The second commentator](scoreboard.md#the-second-commentator) on the page *Sound & show*: who answers the host, and what that costs, on the settings of the voice |
| `own-name.js` | What the players card says of a name that somebody has spoken, after a rename, with the microphone for the new one |
| `photos.js`, `photo-field.js` | [The photos of the players](decisions/1188-a-photo-belongs-to-its-player.md): fetched once with the login of the user, where `personLinks()` of `entities.js` asks for one; and how somebody chooses, takes, cuts and removes one |
| `tile-faces.js` | The large faces on the tiles of the scoreboard: by the shape of a tile beside the score, beside the name or above it, in the room that the score leaves |
| `moment-faces.js` | The faces in the confetti of a great moment: where the game leaves the most room beside whoever it is about, so that nothing covers their name or the words of the win |
| `voice-mic.js`, `voice-take.js` | A call that somebody speaks into the microphone there, and how its words are cut out of the room around them |
| `direction.js`, `victories.js`, `desk.js` | [The show around the caller](#how-a-match-becomes-a-show): what sounds when and how a call is said then, how much of a victory there is, and the desk that plays it |
| `house-rules.js` | The [house rules](#how-a-house-rule-holds) on the scoreboard and in the voice of the caller |
| `sayings.js`, `sayings-picker.js`, `voice-gap.js` | What the caller [says besides the numbers](#how-the-caller-finds-something-to-say), its settings, and what a recorded voice still lacks for *Ragebait* |
| `speaker.js`, `speaker-picker.js` | The caller on [speakers of Home Assistant](#how-a-call-reaches-a-speaker): what comes from there and when, and how somebody chooses them |
| `signs.js` | The signs that the cards draw themselves, such as the triangle of a sample: an iPhone makes a colored emoji of many a character |
| `editors.js`, `dashboard.js` | The forms of the cards in the visual editor, and the automatic dashboard |
| `card-base.js` | The base classes of the cards: they build their parts once, draw what changed, keep the focus and correct darts |
| `<name>-card.js` | One card each |
| `homedarts-card.js` | The card module, which names all of them |
| `showtime.js`, `homedarts-show.js`, `show/` | What plays at the [big moments](#how-a-big-moment-reaches-the-scoreboard): what loads it, and a module of its own |
| `homedarts-tricks.js`, `tricks/` | The stickers of the [tricks](#how-a-trick-is-found-and-shown), a module of their own that `showtime.js` loads |
| `game-pictures.js`, `homedarts-pictures.js` | The pictures of the games on the new game screen: where they go and their colors, and the drawings, a module of their own that a page loads with its first new game screen |
| `new-version.js` | A page that stays open: which cards Home Assistant has now, and when the page loads itself again for them |
| `sound-button.js`, `homedarts-sound.js`, `sound/` | The page [Sound & show](#how-a-choice-at-the-board-reaches-the-scoreboard): its button, which loads it, and a module of its own |
| `broadcast-button.js`, `homedarts-broadcast.js`, `broadcast/` | The page of the [sports report](#how-the-report-of-an-evening-is-written): its button, which loads it, and a module of its own |
| `moods.js`, `chosen-note.js` | What people chose on that page, in layers over the settings, and the note in the editors that says so |
| `looks.js`, `homedarts-skins.js`, `skins/` | The [skins](#how-a-skin-reaches-the-scoreboard): what loads them, and a module of their own |

A new file needs its line in `homedarts-card.js`, and nothing else: no build and no list elsewhere. As a browser gets all files [joined into one](#one-file-for-the-browser), a file keeps to a few rules, which `tests/test_card_bundle.py` checks and names: it imports with `import { fill } from "./texts.js";` without giving a name another one, it exports at the declaration, no two files use the same name at their top level, exported or not, and no two import each other. The functions of `aim-map.js` that a web worker computes with travel there as their text, so they use nothing from outside of themselves.

### What the middle of the scoreboard shows

One surface at a time shows between the header and the darts of the scoreboard: the new game screen, an idle panel, a tournament between its matches, the summary of a match, the game, the board without a game, or nothing in the overlay of a stream. `_surface()` in `scoreboard-card.js` decides which, and gathers its data; `SURFACES` has a function for each that makes its texts and its markup of that data and the helpers of `ui` alone; and `_draw()` is the one place that puts them onto the screen. A new surface gets its function in `SURFACES` and its place in `_surface()`, and reads nothing from the card itself.

### What the cards know of a game

`gameView()` in `games.js` says everything about the game on the board: its mode, such as `x01` or `party`, and one part with every field of that game. It reads the two sensors of the practice game alone. Whatever draws a game takes it from there and never from the entity of a setting, which can already be that of the next leg.

`tests/frontend/game-view.mjs` lists every field with its type, what it means and the games that have it, in a form that a table or a file of types can be made of. `tests/frontend/game-view.test.mjs` holds the list against `tests/fixtures/game_states.json`, the states that the integration has of every game at the moments that differ, such as a bust, a won leg or an extra round. So a field that goes, comes or changes what it means fails a test, whichever side changes it: a new field gets its line in the list, and a new game its moments in `tests/test_game_states.py`. After a change on purpose, `GAME_STATES=write pytest tests/test_game_states.py` writes the states anew; look at their difference before you commit it.

### How a big moment reaches the scoreboard

A 180, a game shot or a won match can show a [film of the user](films.md) in place of the glow and the confetti. The integration says what happened ([decision 1010](decisions/1010-the-integration-tells-what-happened.md)), and `factsOf()` in `caller.js` finds what is new. `_celebrate()` in `scoreboard-card.js` hands that to its `Showtime`, and shows the glow only where nothing else comes.

| File of `show/` | What is in it |
| --- | --- |
| `stage.js` | The place where a moment plays: which one, over what, for how long, and everything that ends it |
| `film.js` | A film or a picture as a moment |
| `sound.js` | The sound of the page beside the caller: once for a board, quieter while the caller speaks |
| `films.js` | The films of the user: which one says a fact best, and what the page keeps in memory |
| `panel.js` | The list of the films on the scoreboard, where administrators add and delete them |
| `replay.js` | The clip of a highlight, which `highlights.py` tells of once it is recorded, with the word *Replay* in its corner |
| `tension.js`, `heart.js`, `words.js` | The heartbeat before a dart that can win, its formula, which `tools/sounds/` has as well for the speakers, and the words of the second screen |
| `show.js` | All of it for one scoreboard, with its buttons |

- **A module of its own.** The files of `show/` become `homedarts-show.js`, 13 KB. `showtime.js`, which is part of the card, loads it only where there is something to show: a film in the folder, the tension, the replay, the second screen, or an administrator on the new game screen. As with the skins, what it needs of the cards is handed over, in `SHOW_TOOLS`.
- **The score comes first.** A look draws with the next frame, so `_thenCelebrate()` of the scoreboard lets a new moment begin with the frame after that drawing, and after 250 ms at the latest, as no frame comes on a page that nobody sees. What plays ends at once all the same.
- **The card ends a moment, never the moment itself.** A dart, a tap, Escape, a correction, a hidden page or the clock ends it (`Stage.end()`), and its signal, its sounds, its film and its WebGL contexts go with it. So nothing can keep the scoreboard covered.
- **What plays is a source.** `stage.sources` are functions `(fact, light) => answer`, asked in their order: `undefined` asks on, and `null` means that the moment shows nothing. An answer has `over` (`"scene"`, `"card"` or `"screen"`), `ms` and `mount(place)`. The film of the user is the first source, so it wins over everything else, and the `moment` of a skin the second one ([decision 1019](decisions/1019-the-card-ends-every-big-moment.md)).
- **The names of the files** are read by `film_moment()` of `films.py`. The integration and the cards have to take the same players for one: `tests/fixtures/film_names.json` holds both to it.
- **Without Home Assistant,** `new Stage({ board, main, id, fills, types, play, complain })` needs nothing but elements, as `tests/frontend/show-stage.test.mjs` shows.

### How a call reaches a speaker

The page decides what is said and when, as it does for its own sound, and Home Assistant plays it ([decision 1137](decisions/1137-the-page-says-what-the-speakers-play.md)). A play is a cue sheet: `homedarts/speaker_play` takes the parts of the voice one after the other, the sounds behind them, and `start_by`, the milliseconds after which it is worth nothing any more. It is the sheet of [the desk](#how-a-match-becomes-a-show), so a victory goes to a speaker as `victorySheet()` has it, and whoever walks on as `walkOnSheet()` has it for one `afar`. `cue()` of `card-caller.js` makes one of each call, and `sheetOf()` of `speaker.js` one of all that come together.

| File | What is in it |
| --- | --- |
| `speaker.js` | One line to Home Assistant for each board of a page, `callPlace()` with what comes from a speaker by its delay, and `SpeakerTurns` with whose turn it is |
| `speakers.py` | The speakers of a board: which page leads, when a play may still begin, the addresses of the sounds |
| `borrowed.py` | The volume and the music that a player gets back, also after a restart |
| `speaker_sounds.py` | Every sound as samples, decoded once with FFmpeg and kept: of a voice pack, of a film, of an engine, or brought by the page |
| `mixing.py` | One WAV of a cue sheet, with the sounds quieter below the voice, and which house rules are over in time; plain Python, without NumPy |
| `speaker_api.py` | The WebSocket commands and the view that takes the sounds of a page |

- **Nobody waits for a speaker.** The order to the media player is a task of its own. The answer to the page says when the sound will be heard, and the film waits for that. `FILM` in `speaker.js` says how long it waits at the longest; then its sound comes from the screen, and the words go to the speaker without it.
- **Whatever waits asks again.** A play or a sound beside it may be taken back while the page waits for an engine, for Home Assistant or for the speaker. `counts()` of `SpeakerTurns` says so, and nothing begins after a wait without it.
- **A call waits for no engine.** A sentence that Home Assistant is still saying in one go gives `later` instead of its cue sheet: the calls before it are played without it, and it comes by itself after them. Only the first one of a play waits, by `TAKE_AFAR`.
- **Mixing leaves room for the rest of Home Assistant.** Whatever goes through many samples does so with `_pieces()` of `mixing.py`, which lets everybody else have a turn after each of them.
- **What a page alone has, it brings:** the sounds of a skin. Home Assistant names them by their hash and keeps them, and a page that hears `unknown_sound` brings them again. Every other sound is a file that ships with the integration, `desk-*.mp3` and `crowd-*.mp3`, and goes by its name.
- **The words come in any case.** A sound that isn't there 0.4 seconds before the play has to begin is left out (`WITHOUT` in `speaker.js`, `_WITHOUT` in `speakers.py`), and the page hears of it as `missing`.
- **`DELAYS` in `speakers.py`** says how late a kind of player is until somebody measures it. A better number is a change of one line, with its source in [the table for users](speakers.md#how-late-is-it).

### How the screen stays on

`holdScreen()` in `awake.js` gives the scoreboard in full screen a lock with `released` and `release()`. Browsers have a screen wake lock for that, but only in a secure context, and many people open Home Assistant at an address with `http://`. There the lock is a video that plays, as browsers hold the screen on for one by themselves. Each has rules of its own for which video counts:

| Browser | A video counts when | Where that stands |
| --- | --- | --- |
| Chromium | it comes from a `MediaStream`, or it has a sound that isn't muted, or it covers more than a fifth of the page. Older versions, such as 85 to 130, want a `MediaStream` within sight too | `ShouldBeActive()` in `video_wake_lock.cc` |
| Firefox | it comes from a `MediaStream`, or it has a sound track | `ShouldCreateVideoWakeLock()` in `HTMLVideoElement.cpp` |
| Safari and WebKit | it has a sound that isn't muted, and it doesn't loop | `shouldDisableSleep()` in `HTMLMediaElement.cpp` |

So the video is the stream of a canvas with a single picture, two pixels wide, see-through and in the corner of the page. The usual trick, a small muted file in a loop, holds nothing in either of the first two. Without a sound track there is nothing to duck, no media session, no media key that could pause it, and no tap that it needs, so it is back by itself after the page was loaded again. A sound would hold the screen of an iPad as well, but it would stop the music of other apps, so Safari gets the hint in place of a video.

The wake lock and the video reach the same place in the system. To see it on Linux, own the name `org.freedesktop.ScreenSaver` on a session bus of D-Bus and write down each `Inhibit` and `UnInhibit`: Chromium says *Blink Wake Lock* for the first and *Video Wake Lock* for the second. Without a desktop, it suspends the screen saver of X11 itself.

### How a trick is found and shown

A [trick](tricks.md) is a small surprise in a visit that is complete. `tricks.py` finds it, without Home Assistant: `Seen` is the visit with what the match (`Story`) and the evening (`Share`, of `evening.py`) brought its player before, `TRICKS` has each trick with its rarity, its mood and the question whether a visit is one, and `Tricks` decides whether it is told. The [journal](entities.md#what-the-last-visits-did) tells it as a fact, so a correction or an undo takes it back like every other one.

- **Chance is thrown once for each visit,** from a seed that the board keeps (`Tricks.rolls()`): every screen shows the same, and a restart or an undo throws the same again. A test sets `rolls` to what it needs; in every other test, `no_tricks` of `tests/conftest.py` keeps them away.
- **How often is measured.** `test_a_surprise_keeps_its_rules_for_everybody_who_sees_it` lets the bot play eight games at three levels and counts what a person sees at each setting. After a change of a trick or of `PACE`, measure the numbers in [the documentation](tricks.md#how-often-measured) again, for groups of two to four players.
- **`level` is the setting from which on a trick shows.** Whoever chose *Party* sees those of *Normal* and *Rare* as well. `Tricks.of()` puts what a visit is in order (`Tricks._in_order()`): a rare one for the first time in the match, one that the evening hasn't seen, and then the one that everybody has waited for longest, as `Share.came` of `evening.py` has them in the order in which they came last. The first one is for *Party* at least. *Normal* gets each one for the first time in the evening, and otherwise the first one that chance (`PACE`) and its rules allow (`Tricks._suits()`): never the same twice in a row, never two in a row that tease, and three cheers for two that tease (`PRAISE`, `COST`). At every level, nobody is teased more than twice in a row (`ENOUGH`): `Share.teased` counts them, a third one doesn't fit, and where nothing else does, the comfort comes. One that is more than a quarter of the evening (`MUCH`) goes behind the others that fit. `Seen.wrong` takes the cheers from a visit that went wrong in its game, and the bot gets none. The scoreboard leaves out what its user doesn't want (`Showtime.wants()`), and automations see the level.
- **The pictures** are functions in `tricks/cheers.js`, `fails.js` and `own.js` that put shapes of `parts.js` together, with the little dart as their hero: `hero()` draws him as the player who threw, `dart()` everybody else, and `heroOf()` of `tricks/hero.js` knows what the [player wears](tricks.md#your-own-dart), what the evening does to it, and where a scene keeps eyes or a hat of its own. The editor of `tricks/dresser.js` shows the same drawings. What stands still is the punchline: a movement leads to it or swings around it, so whoever asks for less motion sees the same joke. `titles.js` has the titles, a joke of its own for each language and no translation; the translation bot leaves them alone.
- **An evening** goes on over the matches: `times` and `times_all` count a trick for its player and for everybody until six hours pass without a dart, for the gags that grow. Only four do, see `times_all` in `tricks/`.
- **First large, then out of the way.** `middleFor()` of `tricks/place.js` is the large size in the middle of the card, `placeFor()` the gap beside what `Show.kept()` names, such as the scores and the chalkboard, and `STICKER_CSS` flies from one to the other. `goesOn()` of `showtime.js` says whether somebody can throw already: then it begins in the gap, goes there at once, or ends where there is none.
- **A tap belongs to the game.** The layer of a sticker is `through` (`show/stage.js`): a tap anywhere on the card ends it and reaches what it was meant for.
- **They load with the first trick,** or with the editor of a dart, 33 KB. A page without either asks for nothing.
- **A new trick** needs a line in `TRICKS` with a case in `tests/test_tricks.py`, a picture, a title in five languages, its name in `Trick` of `docs/skins/homedarts-skin.d.ts`, and a line on the page of the documentation in English and German. `TRICKS=write` with the tests of `tests/test_tricks.py` and `tests/frontend/tricks.test.mjs` writes the list and the pictures of the documentation anew. A secret one stands nowhere but in the code.

### How the caller finds something to say

A [saying](scoreboard.md#more-than-numbers-sayings) is what the caller says besides the numbers. The board decides which one, for whom and when, once for all its screens ([decision](decisions/1097-the-board-decides-what-the-caller-says.md)); the scoreboard says it when nothing more important is to be said.

- **The words are data:** `custom_components/homedarts/sayings/<language>.json`, one saying a line, with its moment, how cheeky it is, its mood and what the crowd does. They are written in each language and not translated, so the translation bot leaves them alone, and an identifier belongs to one language. **It stays with its saying for good:** what somebody banned and what a voice pack recorded go by it. A saying that goes takes its number along.
- **`when`** is what has to be true besides the moment: a word of `_STATES` in `sayings.py`, such as `company`, or a word of `_VALUES` with a value, such as `times=3-` from the third time on. `times` counts for the player, `ever` for the evening; `had=twenty_six` asks for something that came to the player before, `all=3` for a moment that has now come to everybody of at least three, and `joke=twenty_six` for one that the evening already laughs about. `known` asks that everybody has finished a match here before, `played=1-` for a match of this evening that is over, `legs=1-1` for the first leg of the match that the player wins, `clear` for a loser who won no leg and lacked more than 100 points, and `sums` for a game that is played for points: a line that speaks of points or of a number needs it.
- **Every claim is true, or nobody believes any.** A line may say only what its moment and its `when` make sure of: "Last game" needs `played=1-`, "You again" needs `known`. `tests/claims.py` has in its own words what each moment and each word of `when` claims, and `tests/test_claims.py` plays random evenings and checks every saying in all languages against the diary of a referee who knows only the rules. A new moment or word needs its line in `tests/claims.py`, as the test fails without it.
- **`sayings.py` chooses,** without Home Assistant: `Scene` is a complete visit with the game around it, `occasions()` every moment that it is, and `Sayings` keeps the rules. Chance comes from the seed of the tricks, so a correction, an undo or a restart tells the same again, and the fact in the [journal](entities.md#what-the-last-visits-did) names one saying for each language, as each screen speaks its own. It is chosen once for a visit: `Teller.settle()` takes back what somebody no longer wants, and nothing comes in its place. Each scoreboard tells in `packs` of `homedarts/speaker` in which voice pack it speaks, and `Sayings.voices` has what each of them can say (`Repertoire`): only that is chosen, first what all of them have, and what nobody would hear is no saying and counts as none.
- **What is `sure` leaves nothing to chance,** such as `kill`, when somebody sends another player back to 0 in Gotcha: it comes before all the other moments of the visit, however often somebody wants to hear something, and also in words that somebody has heard. A moment of `OF_TWO` is about two players, `{name}` and `{other}`, and goes only as far as both of them want. Before a dart that can win the match, `Sayings.silent()` says whether nobody speaks: the `Tale` of the leg counts how often each player came to one.
- **`clock.py` knows the pace** of each player from the darts that the board reports as they land. `Teller.due()` says when somebody has taken so long that the caller asks, and the coordinator sets a timer for it. Whoever is slow is asked once in an evening, as the call counts for their pace as well.
- **`host.py` leads through the evening:** `opening()`, `between()` and `closing()` are when the host speaks, and each returns what is true then and of whom, such as `last` for the winner of the last match and the one who lost it. A line of a moment `host_…` asks for that in `when`, with `{name}` and `{other}` as those whom it is about. The board chooses first whom the host talks about, once for all languages, then the words. What is rare goes before what always fits, and what `RARE` gives 100 leaves nothing to chance. `{room}` is the area of the board, and its line asks for `room`; a number such as `{visit}` or `{legs}` is a text in `places` of the fact, and no more than 180, as a voice pack has the sounds of the scores.
- **The expert answers the host in dialogues,** which stand among the sayings as `…_duo_…`, with their `turns` in place of `say` ([decision](decisions/1177-an-expert-answers-the-host.md)). `with_expert()` in `host.py` puts one in the place of a line of the host now and then, only one that a voice of the home has in full (`Sayings.talks`), and the line stays beside it as `instead`. `experts.py` keeps who answers in the mark of the pack and what that voice still has to say: its sounds are `expert_<id>_<turn>`, those of the host `say_<id>_<turn>`, and `by` in the mark says who has spoken one. Where the host answers himself, the page (`playbackRate`) and a speaker (`mixing.py`) play his other half slower and deeper, both by `DEEP`. A new dialogue needs a line in the file of its language, and no name in it.
- **Within a leg he answers in one sentence** ([decision](decisions/1208-the-expert-answers-within-a-leg.md)), which stands in `sayings/answers/` as a dialogue of one turn, so that a voice records, lists and bans it like the others. `answers.py` adds one to a saying now and then, as `answer` beside `say`: by the moment of the line in each language (`ANSWERS`), or one of `answer_host`, which fits to anything the host says. Never two in a row, never before a dart that can win a leg nor in the visit that ends one (`Scene.decisive`), and none to a question or in a story. A dialogue with `"leg": true` is as true within a leg as after one, and takes the place of a saying there at the earliest four minutes after the last dialogue or line of the host (`REST`), but never where whoever is up can finish (`Scene.finishes`), nor in place of the praise for a great visit (`KEPT`). A call of the game that waits as the answer is due takes its place, on a screen (`remark()`) and on a speaker (`SpeakerTurns.said()`); a speaker that plays everything to its end gets no answer. `ANSWERS_AT` and `TALKS_AT` say how surely: play an evening before you change them.
- **`memory.py` knows the evenings before,** from the calendar, the profiles, the bests and the few lines in `Evening.nights` ([decision](decisions/1157-the-host-remembers-what-is-proven.md)). `Past.before()`, `after()` and `good_night()` return each `Memory` that is proven, with its word for `when`, such as `met` or `row`, the seats that it is about and what its line can say; `Past.choose()` takes one that nobody has switched off and that rests from no other evening. With several boards, `Past.elsewhere` has the others, and only what comes out the same with their matches is told; the switches for players and the forgetting go to every board. A new one needs its word in `WORTH`, whom it is about in `PEOPLE` where that isn't two players, a nice line in each language and its own check in `tests/claims.py`; `tests/test_random_memories.py` plays weeks at one or two boards and compares each claim with the diary of the referee. `{when}` is one of the 28 keys of `ago.py`, which has their words for each language; it stands at the beginning of a sentence or in it, never beside another word for the time. A voice has a calm sound for each, `when_friday`, and a lively one, `when_friday_warm`, for the lines that tease or cheer (`timeSound()` in `joints.js`). A fact with a `memory` brings the line without it as `instead`, which a card says in a voice that lacks a sound of the first.
- **`ceremony.py` ends an evening or a tournament:** `steps()` returns the prize giving, one step for each line with what is true at it, and `prizes()` who did most of what today. A new prize is a line in `LEAST` and a count in `_for_a_prize()` in `sayings.py`, which counts for guests and the bot as well, so that "the most of all" is true; its words ask for `prize=<name>`. `Teller._cues()` in `facts.py` has the times of everything that the host says once a match is over, worked out anew each time, so a player who is renamed or deleted meanwhile is called right. Whoever has gone home (`Share.gone`, until the next dart) gets no prize, and a place on the podium asks for `away=<place>`. The match that ends a tournament calls `Teller.crown()`, and so does `BoardGames.withdraw_player()` where somebody goes home and nothing is left to play: its board has the one ceremony, with what the other boards know of everybody. For a restart before it, the store of the games keeps what `Teller.ceremony_due()` says, and `ceremony_again()` takes it up.
- **A question of the host has its answer:** `champion` asks at the beginning who stops the winner of the evening before, `stopped` and `defended` answer it, and an answer is only told where the question was. A new thread through an evening takes the same three places: a fact that asks, one that answers, and the evening that remembers.
- **What only talks never stops a game.** Whatever the games ask of `facts.py`, `tricks.py`, `sayings.py` and `host.py` is a method with `@only_talks` from `guard.py`: where it fails, it gives nothing instead, the log hears of it once, and the visit is booked. `tests/test_guard.py` breaks every function of these modules, one after the other, and plays an evening with it that has to count as always, so a new method that the games ask needs the decorator, or that test fails.
- **`tension()` in `sayings.py`** is the one number for how tense a match is, from 0 to 4, and the attribute `tension` has it for lights and skins. From 3 on, few words in a tense mood are preferred, and with 4 before a dart for the match nothing is said.
- **How long a line may be** goes by its moment: up to 75 characters between two visits, about five seconds, and up to 125 for the host, who speaks while nobody throws. A test measures them.
- **How often is measured:** `test_an_evening_keeps_the_rules` lets the bot play evenings at every level. After a change of `PACE` or of what a moment is worth, look at the numbers in the documentation again.
- **On the scoreboard,** a call of the kind `saying` in `caller-queue.js` ends with the next dart. Any other call waits behind one that has begun, and gives one that hasn't a second (`SOON`); `speaker.js` keeps the same rule for a play (`said()`). What the host says before a match or a leg is an `opening`: it comes before *Game on!* and goes with the first throw. `sayings.js` has the words once the first saying comes, and `crowd-*.mp3` are the sounds of the crowd, made by the code of the skin [Big Show](https://github.com/Dennis-Otto/homedarts-big-show) (`tools/sounds`, MIT).
- **A new saying** needs a line in the file of its language and nothing else; `tests/test_sayings.py` checks that it can be said. Read it aloud: short, one joke, about the throwing and never about the player, for women and men alike, understood when it is only heard, with numbers in words, and with `{name}` only beside a pause. A swear word belongs to `unfiltered`.
- **Ragebait has files of its own,** `sayings/ragebait/<language>.json`, with the level `ragebait` and moments that nobody else hears, such as `any` for every visit ([decision](decisions/1198-ragebait-asks-first-and-costs-nothing-by-itself.md)). `role=court` makes a line part of a role, which never speaks twice in a row, and `chapter=job:3` the third step of the story `job`, which `follows()` keeps in order. A voice pack has a story only as a whole. What a line counts is in `when` as well, such as `dry=21-` for the darts since the last triple, and `tests/claims.py` checks each of these words with numbers of its own.

### How the report of an evening is written

The [report](scoreboard.md#the-evening-as-a-sports-report) is a page that somebody opens after the evening ([decision](decisions/1184-the-evening-as-a-sports-report.md)). Nothing in it is said during a game.

- **The evening keeps its course:** `Evening.course` in `evening.py` has a line for each match, with its sides, who won it and the legs, by the keys of the people, so that an undo, a new name and a guest who gets one all hold. A tournament ends with `Evening.crown()`, which gives every board the same podium, `cup`. `new_evening` keeps what was as `ended`, until the next dart.
- **`sports.py` writes it,** without Home Assistant: `night_of()` finds what is true of the evening and leaves out whoever doesn't want to be in it, and `written()` chooses one line for each section with a seed of the evening, so the same evening has the same report, and none has a line of the two before. The seed takes the beginning of the evening in UTC, as the store has it, or a restart would write another one.
- **The lines are data:** `custom_components/homedarts/sports/<language>.json`, each with its `part`, how cheeky it is, its mood and what must be true for it (`when`, with a `-` for what must not be). They are written in each language and not translated, with numbers in words. The first and the last section have no name and no number, so that a voice says them once for all evenings.
- **A new line** goes into the file of its language. `tests/test_sports.py` plays random evenings, lets a referee of its own check every claim, and fails for a line that no evening can say, that is too long, or that is about somebody who lost.
- **`broadcast.py` keeps those of the last five evenings of a board,** in every language in which somebody has read them, and forgets one with anybody in it who is deleted, renamed or no longer wants to be in it. Its name keeps it apart from `report.py`, the report of the week. The page is `broadcast/sheet.js`, behind `broadcast-button.js`.
- **`broadcast_sound.py` has it read:** each section is one take of [`voice_takes.py`](decisions/1133-a-sentence-with-a-name-is-one-take.md), so what a voice has said once costs nothing the second time, and the purse of the voice counts it. The takes of a report are marked as such (`report`), so that those with the name of somebody go once they want to be in none, and those of the first and the last section stay as long as their voice (`standing()`). `async_offer()` says what there is to hear and what it costs, for the button, and `async_make()` has it made, once for everybody who taps meanwhile. Only the expert has another voice, that of the second commentator, and without one his line is only read on the page. Nothing pays without the price that a page has shown, and where all that is missing costs more by now, no take is said.
- **`broadcast_mix.py` puts it together:** it only says when everything comes, as the graph of FFmpeg, which mixes the takes with the band and the crowd and writes one mp3 for the page, the speakers and the file to send. Between two sections, the band plays two hits on its beat and in the chord of that bar, so that the ear takes the seam for music. The band is `tools/sounds/news.mjs`, and a test compares its beat and its chords with those in the code. After a change, listen to a report: the tests know when a sound comes, and not how it sounds.
- **What somebody may do with the file** is `_rights()`: the strictest of what its voices allow on the day it was made, which stays with the file as `allows`, beside its title. A voice that is new to `FREE_VOICES` of `voice_package.py` can be sent, and any other engine only saves until somebody has read its terms. `broadcast/share.js` asks for everybody in it first.
- **On the page,** `broadcast/player.js` plays it on the speakers of the board or on the device, where the player begins with a drum roll within the tap, as a phone lets only such a one play on. The next dart ends it: both cards ask `follow()` of the page with every news, and `until_a_dart()` of `speakers.py` listens from the tap on, as reading or making the file takes a while.

### How a house rule holds

A [house rule](scoreboard.md#house-rules) is what somebody at the board wrote: when this happens, that has to be done ([decision 1156](decisions/1156-house-rules-of-a-board.md)). It isn't chosen by chance, as a saying is: it holds.

- **`house_rules.py` knows them,** without Home Assistant: `EVENTS` is what can happen, `came()` finds it in the facts of a visit and says whom it hit, and `HouseRules` keeps the rules of a board and says in `told()` which of them show, speak or wait. Nothing new is recognized for a rule, so the list gives no [surprise](tricks.md) away.
- **The ready ones are data:** `custom_components/homedarts/house_rules/<language>.json`, three for each event, with other words in `kids` where a child shouldn't hear the first ones. They are written in each language and not translated. They say what somebody does, never that somebody drinks, and nothing about a body or a person. The first ten on the page are `FIRST`.
- **A fact of the type `house_rule`** in the [journal](entities.md#what-the-last-visits-did) shows and says it, and a rule that is said takes the place of the saying. An undo, a correction and the removal of the rule take the fact back. The event of the board comes once the visit is booked, as it can't be taken back.
- **`rule_api.py` is the only way to a text,** for whoever may control the board. `clean_words()` leaves plain letters in one line, `are_a_rule()` says whether they are one, which counts a name as ten letters, and the scoreboard shows them as text alone.
- **`rule_voice.py` has the sounds.** The voice of the caller records the parts around the name when somebody keeps a rule, tries it or has all of them recorded after a change of the voice, and never while a game asks for them, but for an engine that costs nothing. One part comes after the other under one lock, and each counts before the engine hears of it. They lie with the [takes](decisions/1133-a-sentence-with-a-name-is-one-take.md), as a voice pack can be shared, and stay as long as a rule has them.
- **On the scoreboard,** `house-rules.js` has the sign (`HouseRuleSign`) and the voice (`HouseRuleVoice`). A call of the kind `rule` comes last in `caller-queue.js`, waits its turn behind the numbers and falls silent once the next visit is booked or the next dart can win the match, and on a speaker once the heart is to come from there. `sound/rules.js` is the page.
- **A new event** needs a line in `EVENTS` with a case in `came()` and `tests/test_house_rules.py`, three sentences in five languages, its sign in `EVENTS` of `sound/rules.js`, and its name, `rule_…`, in `sound/words.js`.

### How a match becomes a show

[The walk-on](scoreboard.md#before-a-match-everybody-walks-on) and [silence and victory](scoreboard.md#the-end-of-a-match-silence-and-victory) are staged by the page that speaks:

- **`direction.js` decides.** It gets a call and the state of the game, and says how the call is said: after a pause, in fewer words, whispered, with applause, or as the victory. `bedOf()` says whether the music under the game lies, breaks off or goes. How tense it is comes from `tension()` in `sayings.py`, once for all screens, in the [attribute](entities.md) of the same name; the page works out only whether the leg can end the match.
- **`victories.js` knows the evening.** It follows the match on the board and says how much of a victory there is: all of it for the first match that somebody wins tonight, a final or a comeback, and now and then for one that goes to its deciding leg, and less for whoever plays on and on. Its numbers come from simulated evenings of 20 matches between two, three and four players: each of the three lengths comes at least twice in every one of them. It also says which of the three pieces the band plays, by the number of the match, so that two screens at a board agree. All of it comes from the [attributes](entities.md) of the practice game. Whoever is behind counts only before the visit of the leader: at any other time, somebody may just not have thrown yet.
- **`desk.js` plays.** It gets the audio of the page and what brings a sound, and knows nothing of darts. A **cue sheet** says what sounds when: the parts of the voice with the rest after each, and the sounds, each so many milliseconds after the sheet or after a part of the voice, as nobody knows how long a word lasts before it is said. Before each word, whatever sounds behind it gets quiet, 320 milliseconds ahead: once the word is heard, its first syllable would be lost. How quiet is `BEHIND`, or the `behind` of a sound that covers words more than others do, as the band does; both are measured. All of it goes through a limiter, so that a drum, a band and a crowd at once don't distort on a tablet, and then through the volume of the caller, which what sounds already follows as well. The limiter of Web Audio makes everything louder by itself, and the desk takes that away again. A sound that `lasts` has faded out by then, and a bed has a ceiling that no news of the game renews. Two bands at once are nothing but noise: what goes round and round in the scene of a skin comes to `makeWay()`, unless the skin says that it is no music, and as long as any of it is heard, the desk has neither a bed nor a band. A leg that has once gone without its bed stays without, so that nothing begins in the middle of the tension; whoever walks on gets the march as soon as the tune of the skin for the one before is over.
- **`show/conductor.js` plays the [music of a skin](skins.md#music).** It is a second player on the same audio, as the desk only knows a sheet that ends, and music goes on all evening. Each part of it can be read on its own: `skins/music.js` reads what an author wrote and says what is wrong with it, `show/course.js` makes a level and cues out of the state of the game and knows neither a sound nor a clock, `show/score.js` finds a sound for a level, also from one file alone, `show/shelf.js` keeps what is decoded within the memory of the device, and the conductor decides when: every change waits for the next bar. A piece with `answers` also answers single darts; whether the drums roll, the conductor asks the state of the game each time it looks (`hopes()` in `course.js`), so a dart that is taken back leaves no roll behind. The desk tells it when the caller speaks (`room()`, `back()`), and what a speaker of the home says, it asks for itself (`speaks()` in `speaker.js`). The desk also hands over what it would have played itself as a cue, `march` and `band`. Whatever fails in there ends the music of that skin and nothing else (`guard()`).
- **The queue stays the master.** A victory is one call in `caller-queue.js`, over with its last word; the music plays on behind the calls that follow. What an undo or a correction takes back clears the desk, and so do a film with a sound and the end of the page. Whatever ends the caller ends the music in one place, `quiet()` of `card-caller.js`. Whether the calls have a show around them now is one question, `shows` of `card-caller.js`: whatever else is to decide it one day belongs there. Whatever speaks goes through `aloud()` of `card-caller.js`, which makes the room.
- **A walk-on belongs to what the host says before a match.** `walk_ons()` in `host.py` chooses who walks on and with which line, and the fact of the opening brings it in `walks`. In `card-caller.js`, `walkOn()` says it within the same call of the kind `opening`, so *Game on!* waits for it and the first dart ends all of it. For a speaker, `shared()` makes a call of its own of each, `walkCue()` has its cue sheet, and `SpeakerTurns` begins a play with it. The page tells the integration which seats it has a name for, `walkers`, and a bot waits only for those, see `lasts()` in `host.py`. The name is a take of its own, which the page asks for with `walk`, see `walk_on_of()` in `voice_takes.py`, and has the nickname in it. That one goes to the whole room, so it follows the level of whoever minds most (`seats_called` in `practice.py`), unlike the one on the scoreboard; `nick` in `walks` tells it to a page that speaks with the voice of the browser.
- **A birthday belongs to the same opening.** `birthdays.py` says who celebrates and what of it they have had, and the fact brings `wishes` beside `walks`. `birthday-voice.js` says them within the call of the opening, before the walk-ons, and has the band play `SONG` of `direction.js`; for a speaker, all of them are one call of the kind `wish` and a play of its own. The song isn't music of the desk (`isBand()`), as it plays while the conductor of a skin rests, see `rest()`. `SONG` in `host.py` has its length for the bot that waits, and a test compares both.
- **`tools/sounds/` makes the sounds:** strings, brass, drums and people out of sines and noise, without a recording of anybody. `node tools/sounds/make.mjs` makes `desk-*.mp3` anew, about two minutes with ffmpeg, which `FFMPEG` can take from a container, and writes down in `made.json` what they were made of. `tests/frontend/sounds.test.mjs` fails after a change of the code until that is done. The band has three pieces, each of them with an end after two hits, after a phrase and after all of it: `BANDS` in `direction.js` has the times, and a test looks whether a chord rings out there. No piece is louder than a recorded voice, `VOICE` in `make.mjs`. A loop has a quarter of a second of itself at both ends, as every browser reads the start of an mp3 a little differently: the desk plays the part in between round and round.
- **A player may have a voice of their own.** The profile keeps the folder of the pack, `caller`, and the state of the game has it as `own_caller` in the row of the player; `own_callers.py` lists what can be chosen. Which calls are theirs, `caller.js` says with `own` on the call (`inOwnVoice()`), as only the facts of the board know who threw what. `own-callers.js` holds the packs of whoever plays and gives the parts of such a call, or null where the host says it: a call is all in one voice or not at all. A sound that isn't here after `OWN_SOUND_WAIT` leaves the whole call to the host. For a speaker, the parts are files like any others, so the integration needs to know nothing about it.

### How a choice at the board reaches the scoreboard

The page [Sound & show](scoreboard.md#sound-and-show) changes no dashboard: that would need an administrator, and what was set there would be gone ([decision 1142](decisions/1142-a-choice-at-the-board-lies-over-the-dashboard.md)). What somebody chooses lies in layers over the settings of the card, and `layered()` in `moods.js` puts them together. The later one counts:

1. the settings of the card or of the automatic dashboard,
2. what holds on **all screens**, which `household.py` keeps with the board and tells in the attribute `household`,
3. what holds on **this screen** alone, which its browser keeps,
4. the mood of the evening, a function of what the first three say, so that it never switches on what is off.

- **`_layer()` of the scoreboard** builds the card anew when one of the layers changes, and leaves it alone in the preview of the editor. Only the volume of the caller holds from the next call on, without that.
- **`household.py` decides who may change what,** in `homedarts/set_household`: the mood is for everybody who may control the board, and so are the options, unless an administrator has taken `everybody` back. `EVERYBODY` is what holds until then. A mood ends by itself with the evening.
- **The page is a module of its own,** `homedarts-sound.js`, which its button loads. Like the skins, it gets the functions of the cards as an argument (`SOUND_TOOLS` in `sound-button.js`) and imports none of them. `pages.js` says what stands on which page and `words.js` what it is called; an option without a value in the settings of the card is left out.
- **A sample** is a layer as well: `_try()` lays a look over the others for ten seconds, with a game from `demo.js` where none is running, and `speed.js` counts the frames meanwhile. The card says and celebrates nothing of what it shows then.
- **The voice, the sayings and the speakers** are the fields of the editors (`FIELDS` in `sheet.js`), each with the board of the card. The page goes by what the caller of the card says of the speakers (`told` of `card-caller.js`), and draws itself anew when they change.
- **A new option** of that page needs a line in `OPTIONS` of `household.py`, in `HOUSE_OPTIONS` of `moods.js` and in `pages.js`; a test holds the first two to each other.
- **The settings of a skin** need no such line: `skin_` and its id hold those that somebody chose. Each lies over the layer below by itself, and what it can be, only the skin says, in `rowsOf()` of `skins/settings.js`.

### How a skin reaches the scoreboard

[Skins](skins.md) are looks that other people make. `docs/skins/homedarts-skin.d.ts` is what they can count on: a name in it keeps its meaning as long as the interface has the number 1 ([decision 1014](decisions/1014-skins-draw-from-a-state-of-their-own.md)). So whatever changes inside, that file stays true.

| File of `skins/` | What is in it |
| --- | --- |
| `state.js` | The state of a game that a scene gets, made of `gameView()` and the attributes in this one place |
| `change.js` | What led from one state to the next, from the [facts of the integration](entities.md#what-the-last-visits-did) |
| `html.js` | `ui.html`, which makes values safe, and the way in which what shows is brought up to date |
| `helpers.js`, `settings.js`, `colors.js` | What a skin gets as `ui`, its settings, and its seven colors |
| `registry.js` | The skins of the page: how they register, how their files load, and what is wrong with them |
| `look.js` | The look of one scoreboard: the scene in its middle, or the standard look in its place |
| `moment.js` | What a skin answers to a big moment, as something for the [stage of the card](#how-a-big-moment-reaches-the-scoreboard) |
| `pages.js` | The pages of a skin over the scoreboard, also in the place of the new game screen, with their buttons and the games that they start |
| `picture.js` | The element `homedarts-picture`, the picture of a game on the new game screen and on a page: the still one, and when the moving one takes its place |
| `fields.js` | *Look* and the settings of a skin in the editors |

- **A module of its own.** The files of `skins/` become `homedarts-skins.js`, which `looks.js` loads for the first card that has a look chosen, and for the editor. They import nothing of the cards, as that would bring a second copy of them: what they need is in `LOOK_TOOLS`, which `looks.js` hands over.
- **The card keeps everything but the middle.** `_draw()` leaves the game to the look, which draws at the end of `_update()`, once everything around it has its place. `standard()` and `empty()` of what it gets put the standard look or nothing there. A skin that fails, is missing or says `null` ends in `standard()`.
- **A new field, event or text** goes into `homedarts-skin.d.ts` with a comment that says what it means, and into `tests/fixtures/skin_api_1.json` and `docs/skins/homedarts-skins.txt`, which `SKIN_API=write node --test tests/frontend/skins-*.test.mjs` writes. A field that goes or changes its type fails `tests/frontend/skins-types.test.mjs`. A list marked `@open` can get longer.
- **A new game** gets its values in `VALUES` and `GAMES` of `state.js` and its type. The tests then hold its state against the types, its words against those of the card, and the example *Chalk* draws it.
- **A new surface for skins,** such as the new game screen, gets a state of its own, a name in `Scenes` and its place in `_draw()`: nothing else of the interface changes.
- **Six pictures of games move at once** (`MOST` in `picture.js`), as measured on 2026-12-27 with thirty of 320 pixels and 20 pictures a second. On a processor with half a core, 16 GIFs left 53 pictures a second for the rest of the page and 16 animated WebP 44, with gaps of 87 ms; with 8 it was 59. Each takes a sixth to a quarter of a core that is six times slower than that of a PC, and a GIF 11 to 25 MB of memory, a film 4 to 9 MB. The thirty had 24 MB as GIF, 3 MB as WebM and 2.2 MB as MP4.
- **To try a skin in real browsers,** open the card with the skin on a dashboard: the tests of the cards run in happy-dom, which has no layout.

## UI building blocks

The cards are made of shared building blocks in `styles.js` and `card-base.js`: a change to a block reaches every card, and `tests/frontend/building-blocks.test.mjs` fails where a card leaves one out. Use them instead of styling a part anew.

Nothing may move while a game goes on. A line that comes and goes, such as a route, a note or the details of a player, keeps its room while empty (`.route-line`, `.details-line`), and a narrow tile keeps two lines where a long one could wrap. A control that shows only at times takes the place of something, not a row of its own: the undo of the last visit is the tile beside the darts. The browser step *steady heights* checks it.

The [large details](scoreboard.md#large-details) go one step further: whoever draws a line of the scoreboard also says how wide it can become (`room` in `game-panels.js`), and the styles in `details.js` make its size of that. So a new line of a game needs its longest words there; `tests/frontend/details.test.mjs` fails where a game shows a line that is wider than its room.

| Block | Where | Rule |
| --- | --- | --- |
| Control | `BASE_CSS`, every `button` | Answers every pointer: a tint under a mouse, a slight press for a finger, a focus ring for a keyboard; a disabled one fades. |
| Motion | `BASE_CSS`, `--ad-fast`, `--ad-slow`, `--ad-ease` | States glide; what appears as a whole fades in from a little below (`appear` class, with `@starting-style`). |
| Colors | `--ad-text`, `--ad-secondary`, `--ad-line`, `--ad-accent`, `OWN_COLOURS_CSS` | Every rule of the shared styles and of the scoreboard names the colors of the text, the lines and the accent by these, never by those of the theme, which they come from. The scoreboard can be given seven colors of its own in place of the theme's, as `--ad-own-background`, `-text`, `-secondary`, `-line`, `-accent`, `-tile` and `-tile-text`: whatever lies on the background of the card then has the tile below it and the color of its text. The colors of the status stay. |
| Cue | `cueHtml("edit" \| "details" \| "expand" \| "undo", inline)` | A mark says what a tap does: a pencil edits, an arrow opens, an arrow down opens below, a curved arrow takes back. Static parts show none. |
| Tile | `.tappable` | A tile a tap does something with has a frame, which a pointer lights up, and a cue; a static tile is a tinted area without a frame. |
| Status | `.pill` | A glowing dot and its words, never the shape of a button. It keeps the width of the longest words it takes during a game. |
| Hint | `CardBase._initHints`, `.hint-bubble` | A `title` is the tooltip for a mouse, and a tap with a finger or a pen shows it in a bubble. Give information a `title` and nothing else. |
| Steady place | `CardBase._setHtml`, `_keepPlace`, `data-focus` | A control drawn anew keeps the focus and, after a tap, its place under the finger. Give each one that a render draws anew a `data-focus` key. |
| Parts that stay | `CardBase._setParts`, `setParts`, `data-part` | The parts of a surface that say so with a `data-part` and that a render doesn't change stay in the page, with what was drawn in them. Use it where a surface is large and a tap changes little of it, as on the new game screen: a browser gives whatever comes in its styles and its place anew. |
| Tag | `.bed` | A framed label such as a bed of a route, never filled like a button; the one that comes next is tinted and bold. |
| Link | `.link` | A control that looks like text, with a cue after it, for the details of what stands above it or for more below it. |
| Segmented control | `SEGMENTED_CSS`, in `BASE_CSS` | One of a few views at a time: the heatmap's mode, whose darts, the period, the pad's keys or board. |
| Balanced grid | `balancedCss(selector, min, gap, padding)`, class `balanced n4` | Tiles in rows as even as they can be; a shorter last row stands in the middle or its last tile fills it. |
| Pad | `PadCard`, `padHtml`, `PAD_CSS` | Correcting a dart of the visit on the live card and the scoreboard: keys or board, loupe, pinch and zoom. |
| Icons | `ICON_PATHS` | Lines in the colour of their text. |

In detail:

- **Control:** The second tap that confirms (`confirm` class) is red on every card.
- **Motion:** Parts drawn anew with every tap, such as the pad's keys, do not fade in, or they would flicker. `prefers-reduced-motion` turns motion off.
- **Cue:** What a tap edits shows a pencil at its top right, what a tap opens shows an arrow, what opens below it an arrow down that turns once open, what a tap takes back a curved arrow.
- **Hint:** The bubble lies over the card. A control shows none: a tap uses it.
- **Steady place:** Where a part above it grows or shrinks, the page or the part that scrolls it follows. The markup is swapped in with `replaceChildren`, never `innerHTML`, which scrolls Safari's page to the top.

## The board and its games

Three classes share a board. `AutodartsLocalCoordinator` in `local_coordinator.py` is the transport: it follows the Board Manager with its realtime events and reads, frees stuck takeouts, notices a hand the board sees all the time (`stuck_hand.py`), raises the repair issues of the board and runs its actions. The reads besides the state, with what keeps them going when one fails, are in `BoardReads` in `reads.py`, and which generation of the Board Manager a board has, from its version and whether it answers `/api/system`, is in `BoardGeneration` in `generation.py`. `BoardGames` in `games.py` is the engine of the games and knows nothing of Home Assistant: the training session, the practice game with the progress and the personal bests of the players, the tournament, the darts entered by hand and the bot. It follows the darts of a state of the board, books the visits, keeps what an undo needs, and stores and restores itself. Each step returns the board events it brings, in their order, and takes the time as a parameter. `AutodartsGamesCoordinator` in `games_coordinator.py` plays it in Home Assistant: it announces the events, saves the games with `BoardStore` in `storage.py`, and keeps the timers of the games, such as the end of an idle session, the next match of a tournament, the bot's darts and the players' aim models. Two coordinators extend it side by side: the local coordinator adds the Board Manager, and `AutodartsManualCoordinator` in `manual_coordinator.py` is a dartboard without Autodarts, with no client, realtime events or reads at all.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/board-games-dark.png">
  <img src="images/en/board-games-light.png" alt="The board and its games: the Board Manager sends realtime events and answers reads. AutodartsLocalCoordinator in local_coordinator.py follows the board, frees stuck takeouts, raises the repair issues of the board and hands each state of the board to the games coordinator it extends, AutodartsGamesCoordinator in games_coordinator.py, which the actions and entities of Home Assistant use, too. It plays BoardGames in games.py, which knows nothing of Home Assistant: the training, the practice game, the tournament, the bot and the darts entered by hand follow the darts, book the visits and return the board events. The games coordinator announces them to automations and cards, saves the games with BoardStore in storage.py and keeps the timers of the games. AutodartsManualCoordinator in manual_coordinator.py extends it as well, beside the local coordinator, for a dartboard without Autodarts: it has no client and no reads, and its board waits for darts entered by hand. Entities read the games through coordinator.games, and tests/test_games.py tests BoardGames without Home Assistant." width="560">
</picture>

Entities read the games through `coordinator.games`, such as `coordinator.games.practice`, and change them only through the actions of the coordinator, such as `async_start_game`, which save the change and announce it. A rule of the games belongs in `BoardGames` or in a class it holds, so that `tests/test_games.py` tests it without Home Assistant, in milliseconds instead of the seconds of a board set up in Home Assistant. Neither `games.py` nor a module it imports, directly or through another one, imports Home Assistant, which that test checks: the classes it holds take the time of a step as the parameter `now` instead of reading the clock, and keep it in UTC with `moments.py`. An action that `BoardGames` or a class it holds, such as the tournament, cannot take raises `ActionRefused` from `errors.py` with the key of its message, and the coordinator turns it into the `ServiceValidationError` with that message.

Code that needs the Board Manager asks for `AutodartsLocalCoordinator` by its type, and the type checker holds it to that: `runtime.local` is an `AutodartsGamesCoordinator`, the entities of the games take any coordinator of the games, and the entities of the Board Manager, such as its cameras, controls and readings, are an `AutodartsBoardEntity`, which the setup of each platform adds only after `isinstance(coordinator, AutodartsLocalCoordinator)`. No change of the transport can reach a dartboard without Autodarts, as [decision 0018](decisions/0018-a-dartboard-without-autodarts-beside-the-board.md) explains.

### The practice game and its modes

`PracticeGame` in `practice.py` is the frame of every match on the board: the players, their seats and teams, the bot, the bull-off, legs and sets, the tallies of the match, undo and the store. The game itself is its mode, from `modes.py`: `X01Mode`, `CricketMode` and `PartyMode` play a match, `DrillMode` plays a training game, and `GameMode` itself is no game. The frame hands every step that depends on the game to its mode: following the darts of a visit (`track`), booking it (`book`), the next turn (`turn_details`), the state the cards show (`snapshot`), what a leg, a match and its summary record (`book_leg`, `leg_entry`, `match_entry` and `summary_entry`) and the analysis of a visit (`booking`). Only the mode factory, `PracticeGame._mode`, knows the games. A mode keeps what only its game has, such as the numbers Random Cricket drew or the state of a party game, and the store keeps the layout it had before the modes, which `tests/test_modes.py` checks byte for byte against stores written before the modes, in `tests/fixtures/stores_before_modes.json`.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/game-modes-dark.png">
  <img src="images/en/game-modes-light.png" alt="The practice game and its modes: BoardGames hands the darts, the pulled darts and the actions to PracticeGame in practice.py, the match frame of every game: the players, their seats and teams, the bot, the bull-off, legs and sets, the tallies of the match, undo and the store. Its mode factory makes the mode of the game being played, from modes.py, which plays the game itself: it follows and books the darts of a visit, tells the player at the board what is next, shows the game and adds what the game counts to the records. A match of players taking turns is a MatchMode: X01Mode counts down from the start score with the In and Out modes and the round limit, CricketMode plays the Cricket games with cricket.py, and PartyMode the party games with their rules from party.py. DrillMode plays a training game from drills.py, and GameMode itself is no game." width="480">
</picture>

A new game is a new mode, or for a party or training game a new `PartyGame` in `party.py` or `Drill` in `drills.py`, which `PartyMode` and `DrillMode` play: a class in `modes.py` with the steps in which it differs from `GameMode`, and a line in the mode factory. A setting that a game is made with, such as the holes of Golf, belongs in `GAME_SETTINGS`, so that a change of it starts the game anew while it is played. A new game also gets its picture in `homedarts-pictures.js`, of the same few parts as the others: a square of 48 units, what to hit in red, what is won in green, what is lost dim. Until then, it shows a plain dartboard, and `tests/frontend/game-pictures.test.mjs` names it. [Decision 0021](decisions/0021-games-as-modes-of-the-practice-game.md) explains why.

What a visit does is told once, for the cards and everybody else: `facts.py` makes the [facts of `moments`](entities.md#what-the-last-visits-did) from the start of the visit and its darts, never from two states ([decision 1010](decisions/1010-the-integration-tells-what-happened.md)). A game says in `count` what it makes of the darts, in `effects` what they do besides scoring, such as a lost life, in `aimed` what each of them was to hit, and in `decisive` whether the next one can win the leg. `tests/test_facts.py` plays every game by chance and works its facts out a second way. It also keeps the states that the tests of the cards read (`tests/fixtures/moments.json`); after a change on purpose, `MOMENTS=write pytest tests/test_facts.py` writes them anew.

How well a player throws right now is worked out once, too: `form.py` makes the form of a player of every visit of X01, the Cricket and the party games, also in games without the bot, and the evening keeps it (`Share.form` in `evening.py`), so it is there from the first dart of the next match. `rival.py` is the bot that adapts: it takes the middle of the forms as its level, with its mood and its spells. A number that decides how it follows is a constant with its reason at the top of these two modules. `tests/duels.py` plays thousands of legs against it in seconds; after a change of such a number, look at the shares of the legs that `tests/test_rival.py` asks for, and at [how the bot plays](how-it-works.md#bot), which names them. `party_bot.py` is where the bot aims in a party game and whom it goes for, and what a visit there says of a player; `tests/party_duels.py` plays the legs of all nine games against it, and `tests/test_party_bot.py` asks for its shares, for legs that end and for a bot that picks on nobody. The last round of Killer, Round the World and Gotcha is in `OpenGame` of `party.py`; `tests/test_last_round.py` asks that beginners get there in time and that players from level 40 on hardly ever see it.

What a player or a look wants to know of the games before is in `evening.py`: the evening of a board, once for everybody ([decision 1040](decisions/1040-the-integration-remembers-the-evening.md)). It is a part of the practice game, so a correction, an undo and a restart treat it as they treat the score, and it is fed with the facts of a visit alone, once the visit is over; `with_visit` adds what the darts on the board have brought. A new big moment needs a line in it, in `EveningMoment` of `docs/skins/homedarts-skin.d.ts` and in the [entities](entities.md#the-evening-so-far). `darts.py` has the [darts of the players](tricks.md#your-own-dart) ([decision 1048](decisions/1048-the-name-decides-the-dart.md)): which one a name has, that two of a game never share a color without choosing it, and what there is to wear, which `tricks/hero.js` draws. The cards have no rule of their own: `dresser.js` asks with the command `homedarts/darts`, also for a game that has not started. `standing.py` says [how a game stands](how-it-works.md#how-a-game-stands), worked out from the state that the cards have: a new game needs a line in `WAYS`, and `tests/test_standing.py` then holds it to the same promises as every other game.

## Shared modules of the integration

The integration has building blocks of its own, which every module uses instead of a copy: a change to one reaches every game, statistic and entity.

| Module | What it holds | Use it for |
| --- | --- | --- |
| `board.py` | The rings of the board (`BULL_MM`, `OUTER_BULL_MM`, `TREBLE_MM` and `DOUBLE_MM` as their inner and outer edge, `RADIUS_MM`), the numbers in `SECTORS`, and `bed_name`, `top_bed`, `segment_at`, `aim_point`, `distance_mm` and `measured_mm` | Every name of a bed and every point on the board: the bot, the dart log, the aim map, the party games and the actions that enter a dart by its position. The cards draw the same board (`R` in `frontend/board.js`), and `tests/test_board.py` fails when the two differ or a module brings its own geometry. |
| `entity.py` | `AutodartsLocalEntity`, `AutodartsStoredEntity`, `camera_count` and `async_track_cameras` | An entity of a board; an entity of what Home Assistant keeps itself, such as a setting, a game, a session or a statistic, which stays available while the board is away; the entities of each camera, added as soon as the board reports the camera. |
| `scoring.py` | `score`, `fits`, `average`, `rate` and `bounded_count` | The points of a dart, the In and Out modes, averages and hit rates, and a count or setting read back from a stored file. |

## Requirements for changes

[CONTRIBUTING.md](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/CONTRIBUTING.md#requirements-for-changes) has the rules of every repository made from the blueprint: tests, the checks of `scripts/check.sh`, a sign-off and a signature on every commit. A change of this project needs the following as well:

- New functionality and bug fixes include automated tests. Use pytest for integration behavior and extend the [Docker end-to-end test](#docker-end-to-end-test) in `tests/e2e/` when a user-visible Home Assistant flow changes.
- Code passes Ruff (lint and format) and strict mypy with the rules configured in `pyproject.toml`, keeps the test coverage of every line and branch at 100 %, and remains compatible with the Home Assistant version used by the tests.
- The JavaScript of the cards and of their tests passes ESLint with the rules of `eslint.config.mjs`. Dashboard card changes need Node tests in `tests/frontend/` and, for visible changes, the [browser test](#demo-instance-and-browser-test) in `tests/e2e/browser.py`.
- Blueprint changes need tests in `tests/test_blueprints.py`, which run the blueprints through Home Assistant's automation engine, and `python scripts/ship_blueprints.py`, which copies them into the integration, whose release package carries them, and records the fingerprint of the new version; `tests/test_shipped_blueprints.py` fails until it has run. Each start of Home Assistant brings the blueprints of the installed release into the configuration and updates those nobody changed ([decision 0023](decisions/0023-blueprints-ship-with-the-integration.md)). The import buttons and the `source_url` of every blueprint point to `main`, so whoever imports or re-imports a blueprint between two releases gets the one on `main`, while HACS installs the latest release of the integration. A blueprint on `main` therefore keeps working with the latest release: a change that needs events, attributes or actions of an unreleased version is merged together with its release, or the blueprint's description names the version it needs. New inputs get defaults that keep existing automations working as before.
- Tests keep working under the weekly [mutation tests](#mutation-tests), which run them several times in one process and in processes forked from it, against changed code in a copy of the repository: a test leaves its parameters unchanged, and one that reads the code as text or asks Git is marked `@pytest.mark.mutation_unsafe`.
- User-facing text belongs in `strings.json` and every translation, card texts in every file of `frontend/text/`; see [Translations](#translations).
- Update the README and `docs/` when behavior, setup, or supported versions change. The documentation is English, with a German translation next to each page (`docs/games.de.md` next to `docs/games.md`); update both, and follow [the pages of the website](#pages-of-the-website). Regenerate screenshots with `bash tests/e2e/screenshots.sh` when a visible card or dialog changes.
- Local Board Manager communication must not log, store, or expose the board API key.
- Do not include real credentials, board IDs, API keys, private network addresses, or logs containing personal data. Use reserved documentation addresses such as `192.0.2.10` and clearly synthetic values in tests and documentation.

## Tests

Python 3.14 and Node.js 24, on Linux as in the CI; on macOS, in the development container of `.devcontainer/`, since `requirements-test.txt` is compiled for Linux. Before opening a pull request, run the checks of the CI, then the [end-to-end](#docker-end-to-end-test) and the [browser test](#demo-instance-and-browser-test), which need Docker with Compose:

```sh
python3.14 -m venv .venv
.venv/bin/pip install --require-hashes -r requirements-test.txt
npm ci
. .venv/bin/activate && bash scripts/check.sh
BOARD_MANAGER=2 bash tests/e2e/run.sh
bash tests/e2e/browser.sh
```

On Windows these commands fail, because Home Assistant doesn't run there; [On Windows](#on-windows) says what works instead. Without Python 3.14, [the checks in Docker](#the-checks-in-docker) need one command.

The development container in `.devcontainer/` sets up Python 3.14, Node.js 24 and Docker in one step, ShellCheck for the step *Shell scripts* as well, for VS Code and GitHub Codespaces, and `bash scripts/check.sh` runs in it. Optional pre-commit hooks run Ruff and basic file checks before each commit: `pip install pre-commit && pre-commit install`.

`scripts/check.sh` runs what the CI runs: the text checks, the version of every file, ShellCheck, Ruff, strict mypy and pytest, failing below 100 % line and branch coverage; then `scripts/check-project.sh` checks that both licenses carry the text of the AGPL and that LICENSE-MIT keeps the MIT terms of the earlier releases, lints the JavaScript with ESLint's recommended rules (`eslint.config.mjs`) and runs `npm test`, the tests of the cards with fuzzing by fast-check and those of the [translation bot](#translation-bot), failing below 100 % lines, branches and functions. `git config core.hooksPath .githooks` runs it before every push. The [repository blueprint](https://github.com/Dennis-Otto/repo-blueprint) keeps `scripts/check.sh` and the workflows the same in every repository; what only this integration needs belongs in `scripts/check-project.sh`, `e2e.yml` and `translations.yml`.

Ruff lints the Python with the rule sets that `pyproject.toml` selects: `E`, `F`, `W` and `I` (pycodestyle, Pyflakes and the order of the imports), `B` (likely bugs, such as a closure over a loop variable), `ASYNC` (blocking calls and busy waits in async code), `DTZ` (a date or time without a time zone), `LOG` (how the code calls `logging`), `PT` (the style of pytest), and `UP`, `SIM`, `C4`, `PIE` and `RUF` (shorter, more current code and the rules of Ruff itself). `E501`, `PT018` and `RUF001` stay off, each with its reason there. `ruff check --fix .` makes the fixes that Ruff can make, as the fix bot does in a pull request. A line that has to stay as it is gets a `# noqa` with the rule, and a comment beside it with the reason.

The test suite covers:

- config flows, discovery and the migration of config entries;
- realtime and poll reconciliation, both Board Manager generations and failure recovery;
- the training rules and every platform;
- whole evenings with random numbers, `tests/test_random_evenings.py`: `tests/evenings.py` sends what a board sends for every dart and makes the mistakes that people make, such as a dart corrected by hand, a missed takeout or a restart in the middle, and `tests/referee.py` counts along by the rules of [the games](games.md), not by the code. After every dart, the entities have to say what the referee says. The same evenings run every time; `EVENINGS=100 pytest tests/test_random_evenings.py --timeout=900` plays a hundred of each kind, to hunt for faults after a change of the games. `CLAIMS=100 pytest tests/test_claims.py --timeout=900` does the same for what the caller claims, `WEEKS=100 pytest tests/test_random_weeks.py --timeout=900` for the weekly report, over the turn of weeks, of the year and of the clocks, `BULLS=100 pytest tests/test_random_bull_offs.py --timeout=900` for the bull-off, `MEMORIES=100 pytest tests/test_random_memories.py --timeout=900` for what the host tells of earlier evenings, and `CUPS=100 pytest tests/test_random_tournaments.py --timeout=900` for tournaments on several boards, in which people come and go. `MERGES=30 pytest tests/test_random_merges.py --timeout=900` compares two boards that become one with a board that saw every dart;
- repairs, diagnostics and the dashboard card registration;
- every blueprint, run by Home Assistant's automation engine, also on the real board events of a practice match, with checks that every event type and attribute a blueprint reads exists and that every import link opens the right file;
- every dashboard card, card form and the dashboard strategy with its editor, rendered in a [happy-dom](https://github.com/capricorn86/happy-dom) browser DOM against a simulated Home Assistant: every game, every option, every language, controls with their confirmation, the caller, and [hostile text](#hostile-text-in-the-cards) in every view of the demo recording and of its fixtures, which never turns into markup. The clock of these tests stands still at `TODAY` of `tests/frontend/dom.mjs`, so that a test reads the same dates on every day; a test that lets time pass mocks the clock with its timers;
- the documentation: every relative link, heading anchor and image of the Markdown files resolves, the repository's own absolute links in the README, the blueprints, the issue forms and the files of the integration lead to existing files and headings, every image has a description and exists in both languages, and the card picker links to existing sections (`tests/test_docs_links.py`).

A test gets a Home Assistant only when it asks for one, with the fixture `hass` or with one that needs it, such as `board`: starting it takes longer than most tests of the rules, the texts and the scripts. A fixture of `tests/conftest.py` that every test gets never asks for `hass`, or each test starts one again. Without it, a test keeps the time zone of the harness, the blocked network and the checks at its end for what it left behind.

Several processes share the tests. pytest-xdist gives each of them one test after the other, while Node runs the files of `tests/frontend/` next to each other and the tests of a file one after the other. So a Python test that takes long becomes several with `@pytest.mark.parametrize`, and card tests that take long go into several files that share a module, such as `hostile-*.test.mjs` with `hostile.mjs` and `old-browsers*.test.mjs` with `old-browsers.mjs`. A test that needs half of its limit on an idle computer runs into it on a busy one, and a higher limit only hides that.

Tests that freeze the clock with the `freezer` fixture start at the same moment in every run: noon on a Wednesday in the time zone of the test harness, `QUIET_MOMENT` in `tests/conftest.py`, unless a test names its own with `@pytest.mark.freeze_time`. The clock is frozen before every other fixture of the test, so `hass` and the integration of a board start at that moment too. A test that moves the clock on, such as by an hour to the next read of the board PC, so never crosses a midnight or the time of the weekly report by chance. The frozen clock used to start at the real time, and a test that ran in the last hour of a week heard the weekly report. The tests of a board's connection and of its Board Manager, such as `tests/test_connection.py`, freeze the clock in the whole file: the setup plans the next read of the board two seconds ahead, and on a machine that stalled for so long, that read came in the middle of a test and brought back the board of the setup.

A failed assertion about an element of a card names the element by its tag, such as `<div class="tile" data-tile="misses"></div>`. Node writes both values of a failed assertion out in full, and an element links to its page and so to every card on it: the text tripled with each level, to 60 million characters at the seventh of 1,000, and such a failure took all the memory of the machine instead of saying anything. `tests/frontend/dom.mjs` replaces the elements for every test that imports it.

The card logic is also fuzzed with [fast-check](https://fast-check.dev/): thousands of random and hostile inputs per run check that escaping, bed geometry, the heatmap and the history parser never break.

### The checks in Docker

Docker runs `scripts/check.sh` without Python 3.14 on the machine, in a copy of the working tree that holds every change not committed yet. Run it in the folder of the repository, in Bash or in Git Bash on Windows:

```sh
docker run --rm \
  -v "$(git rev-parse --show-toplevel):/src:ro" \
  -v "$(git rev-parse --path-format=absolute --git-common-dir):/git:ro" \
  python:3.14 bash -c '
    git config --global --add safe.directory "*"
    mkdir /work && tar -C /src --exclude=./.venv --exclude=./.venv-docs --exclude=./node_modules -cf - . | tar -C /work -xf -
    cd /work
    if [ -f .git ]; then echo "gitdir: /git/worktrees/$(basename "$(sed -n "s/^gitdir: //p" .git)")" > .git; fi
    python -m venv .venv && .venv/bin/pip install -q --require-hashes -r requirements-test.txt
    . .venv/bin/activate && bash scripts/check.sh'
```

- **What it checks:** what `scripts/check.sh` checks in the CI, from the text files to pytest with every line and branch covered. The image has no Node.js, ShellCheck or MkDocs, so the script says that it leaves the tests of the cards, the shell scripts and the website to the CI; `npm ci && npm test` runs the tests of the cards on the machine itself, also on Windows.
- **What it changes:** nothing. Both folders are read-only in the container, so a check that fails names its fix, which you make in the checkout, or the fix bot makes in the pull request.
- **How long it takes:** about three minutes, a minute of it for the packages, and pytest runs on up to eight of the cores that Docker has.
- **Why the paths come from git:** in Git Bash they are paths of Windows, such as `F:/IdeaProjects/…`, which Docker Desktop takes as they are. Git Bash turns `$PWD`, `/f/IdeaProjects/…` there, and the `/src` behind it into paths of its own folder, and the container then finds no `/src`.
- **Why the line with `gitdir:`:** in a worktree of git, `.git` is a file that names the worktree's folder in the main checkout by a path of the machine, which the container doesn't have. The line points it to the same folder below `/git`, the main checkout's `.git`, so the tests that read the history of git pass in a worktree too. In a clone, `.git` is a folder and the line does nothing.

### On Windows

Home Assistant runs on Linux and macOS, not on Windows, and so do the tests of the integration: `homeassistant/runner.py` imports `fcntl`, a module of Python for Unix alone, and pytest-homeassistant imports that runner as pytest starts. The setup of [the tests](#tests) stops even earlier there: `requirements-test.txt` comes from pip-compile on Linux and pins no `winrt-runtime`, which bleak needs on Windows alone, and `pip install --require-hashes` refuses every package without its pin and hash. An install with `--no-deps` or without the hashes doesn't help, since pytest still can't start. What works on Windows:

- **Docker:** [the checks in Docker](#the-checks-in-docker), in Git Bash with Docker Desktop, in a clone and in a worktree alike.
- **WSL 2:** a clone in the Linux file system of the distribution, such as `~/homedarts-for-autodarts`, with Python 3.14 and Node.js 24 installed there, takes the commands of [the tests](#tests) as they are, and the end-to-end and browser tests with Docker. Stay out of `/mnt/c/` and the other drives of Windows there: git and the tests are slow on them, and a worktree that Git for Windows made names its main checkout by a path of Windows, which git on Linux can't follow.
- **The dev container:** in VS Code with Docker Desktop, *Dev Containers: Clone Repository in Container Volume* clones the repository into a volume of Linux and sets up Python, Node.js and Docker, and `bash scripts/check.sh` runs the checks there, as in GitHub Codespaces, and leaves ShellCheck to the CI.
- **Windows itself:** the tests of the cards with Node.js 24, `npm ci && npm test`, and the website with the tools of `.venv-docs`, as [CONTRIBUTING.md](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/CONTRIBUTING.md#website) sets them up.

### Home Assistant's warnings about the integration

Home Assistant warns in the logs of its own modules, not in that of the integration, when the integration uses what a coming release removes or blocks the event loop, and asks the user to report it: *Detected that custom integration 'homedarts' accesses … This will stop working in Home Assistant 2027.10* from its frame helper, *Detected blocking call to open … inside the event loop by custom integration 'homedarts'* from its loop protection, and *The deprecated function … was called from homedarts* for a deprecated constant, function or class. Each of them names the integration in the same words, `custom integration 'homedarts'`, *the author of the 'homedarts' custom integration*, or the issue tracker of the manifest after *create a bug report at*, and so does every other warning that asks to report a problem of the integration, such as an entity with a state class that its device class doesn't allow. The warning of the loader at every start, *We found a custom integration homedarts which has not been tested*, names it without quotes and is no report.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/ha-reports-dark.png">
  <img src="images/en/ha-reports-light.png" alt="Home Assistant's warnings about the integration: Home Assistant warns in the logs of its own modules when the integration uses what a coming release removes or blocks the event loop - a deprecated call, a deprecated constant or function, a blocking call - and asks to report it to the integration. pytest checks the log of every test once it is torn down, the end-to-end scenario checks the system log and the log file in its phase logs, on every pull request that changes them and every night against the beta of Home Assistant. A warning that names the integration fails the test or the scenario with the message of Home Assistant, unless it is a known report whose release has not come yet. A failed nightly run against the beta becomes an issue of the workflow Bot health, before the release reaches the users." width="560">
</picture>

Such a warning fails every test, also one marked `expected_errors`, whatever its logger: `pytest_runtest_teardown` in `tests/conftest.py` checks the log of each test once every fixture is torn down, and the failure quotes Home Assistant, with the phase and the logger:

```text
AssertionError: The log of the test shows problems:
  call: homeassistant.helpers.frame: Detected that custom integration 'homedarts' accesses `DeviceEntry.config_entries`, which is deprecated because a device belongs to a single config entry; use `DeviceEntry.config_entry_id` instead at custom_components/homedarts/services.py, line 401: … This will stop working in Home Assistant 2027.10.0, please create a bug report at https://github.com/Dennis-Otto/homedarts-for-autodarts/issues
```

The end-to-end scenario fails in its phase `logs` on the same warnings, at every level of the system log and in the log file, which keeps them all where the system log keeps the last 50. Home Assistant turns on its loop protection only in a real start, so only the scenario sees a blocking call. The words of a report are in `tests/e2e/ha_reports.py`, which both use; `tests/test_log_guard.py` makes each kind of report with Home Assistant itself and checks that it fails a test and the scenario, so a beta that changes the words fails there first. Every night the end-to-end tests run against the beta of Home Assistant too, and the next release's warnings fail that run, which the **Bot health** workflow reports as an issue, before the release reaches the users.

Fix what a warning names. When the integration can't follow it yet, such as when Home Assistant offers no replacement before the release that stops the old way, add it to `KNOWN` in `tests/e2e/ha_reports.py`: a part of its message, the reason, and the release of Home Assistant from which it fails the tests again, such as `Known(text="accesses hass.data directly", reason="…", until="2027.1")`. The beta reaches that release first.

### Timers of the cards

A card on a dashboard runs timers: the countdown to the next match of a tournament, the time the result or the summary of a match shows, and idle mode; the training card follows the board events through Home Assistant's history stream. Only leaving the page stops them, in `disconnectedCallback`. Home Assistant can still hand a card new states after it left the page, so a card starts a timer or a stream only while it is on the page (`isConnected`). When it comes back, `connectedCallback` updates it, and that starts them again.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/card-timers-dark.png">
  <img src="images/en/card-timers-light.png" alt="The timers of a card and the page: Home Assistant hands a card new states. A card on the page starts what it needs, such as the countdown of a tournament, the time a summary shows, idle mode and the history stream; a card that left the page starts nothing. Leaving the page stops every timer and the stream, and a card that comes back is updated and starts them again. In npm test, the cards of a test leave the page when it ends; a timer that still runs then fails the test with its name and what the timer calls, and stops." width="560">
</picture>

`npm test` holds every card to that:

- `tests/frontend/dom.mjs` follows the real timers that the cards and the tests set. When a test ends, its mocked timers end and its cards leave the page, so the next test starts with no card and no timer of it. A timer that still runs then would keep the file running for ever. Instead, the timer stops and the test fails with its name and what the timer calls:

    ```text
    ✖ a scoreboard of a waiting tournament counts down with real timers
      Error: The test "a scoreboard of a waiting tournament counts down with real timers" left 1 timer running after its cards left the page:
      setInterval(() => this._update(), 1000)
    ```

    Cards that a file puts on the page outside its tests leave after its last test, and the file fails the same way with its name.

- A test that never ends fails after 60 seconds with its name (`--test-timeout=60000` in `package.json`), and the other files still run.

Mocked timers (`context.mock.timers`) end with their test and do not count. To check that a card starts no timer, a test compares `timers()` of `dom.mjs` before and after, as *a scoreboard that left the page starts no countdown and no timer of the tournament* in `tests/frontend/tournament.test.mjs` does.

The cards of a test leave the page with it because a card that stayed made `npm test` fail at random on a slow machine (#106). The countdown of a waiting tournament redrew a card of an earlier test every second, also while a later test mocked `setTimeout`. The card then cleared its idle timer with the mock, which clears nothing, so the real timer ran on after the cards had left the page. `dom.mjs` ends the mocks before the cards leave, so they clear their real timers with the real `clearTimeout`.

### Hostile text in the cards

The cards build their markup from template strings and escape every text that goes into it. Text reaches them from places a user does not fully control: names from the online bridge, voice commands and the Board Manager, friendly names and the names of other boards. A single text that slipped through would run script in Home Assistant with the user's login. `tests/frontend/hostile.mjs`, which the files `hostile-*.test.mjs` next to it share so that several processes do the work, shows that none does. It takes the states of real games, those of the recording of the [live demo](#live-demo-of-the-website), and fixtures of what the recording does not show: a team match, a party game with lives, a round robin on two boards, groups before their knockout, Golf, a bull-off, a training game, the score view of the keypad, the panels of idle mode, the history of a training session, the aim map, the board PC with a camera problem, players linked to persons with their pictures and darts entered by hand. Then it makes their texts hostile:

- every text of every state that a card reads, the names of the board, the answers of Home Assistant and the card's options, at once, instead of the texts and after them, with a payload that leaves every place where a card writes text: the text, an attribute in either quotes or none, a list of options, a text field, a style and a title;
- every address alone, such as the picture of a person, as a `javascript:` link;
- every text that names something, such as a player, a group, a board or a device, at once, while the ids, times, numbers and beds that choose the view stay, so that the card shows the view of the game;
- the name of each player wherever the player appears, as the online bridge, a voice command or the Board Manager may name a player;
- any few texts of any view, which fast-check picks.

Every card shows them in each view of the recording and of the fixtures, with the options that show the most of it, and as a user explores it: every control once, and what a tap opens, such as the new game screen and the menu and dialogs of a profile. The test then looks at everything the card shows, in every shadow root, for an element that runs or loads something, an event handler, a `javascript:` address or a marker of the payloads. The automatic dashboard and the editors get hostile names too: the strategy hands them only to cards that keep them text, and the editors to the form of Home Assistant as data.

A new card or option joins the test with its entry in `CARDS`, and a view that the recording does not reach with a fixture beside `TEAM_MATCH`. The first test fails when a fixture no longer shows what it is for, when the scoreboard lacks a view of a game of the recording, and when the options for one player no longer show the darts and doubles of that player. The test picks that player from the recording, so a new recording with other players keeps these views. A view that is neither in the recording nor in a fixture is not covered; the start of a tournament, for one, sends its choices to Home Assistant as data and shows no new text.

### Browsers of the cards

The cards are made for the browsers that [the scoreboard page](scoreboard.md#browsers) names: Safari 16.4, Chrome, Edge and the Android System WebView 111, and Firefox 121, or newer. The browser test runs only the current browsers of the Playwright image, so `tests/frontend/browser-floor.test.mjs` holds that floor: its table gives each web feature that the cards use, or must not use without a fallback, the first version of each browser that has it, from MDN's browser compatibility data. The test fails when the cards use a feature that is newer than the floor and has no fallback, when a fallback that the table promises is missing, such as the plain colour of the theme for every custom property made of `color-mix()` or a plain column template before `subgrid`, and when a page of the documentation names another floor. A new feature of the web joins the table with its versions; a raised floor changes `FLOOR` and the pages together.

## Docker end-to-end test

The [end-to-end test](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/tests/e2e/README.md) starts a real Home Assistant container with this integration and a simulated Board Manager. It runs onboarding, setup, all controls, realtime darts, persistence, diagnostics and removal. The simulated Board Manager also injects faults on request (`POST /control/fault`): dropped or refused sockets, failing or slow reads, malformed frames, a restart and the takeout Board Manager 2.0.2 sometimes never finishes; the test checks that visits and entities come through them and that the integration frees the takeout:

```sh
BOARD_MANAGER=1 bash tests/e2e/run.sh
BOARD_MANAGER=2 bash tests/e2e/run.sh   # includes discovery by mDNS
BOARD_MANAGER=2.1 bash tests/e2e/run.sh # the same, with the answers of Board Manager 2.1
bash tests/e2e/scenarios.sh             # all three at once, as in CI
```

In the middle of a visit, with a dart on the board, the scenario restarts Home Assistant: the leg, the training, the weekly report, the training calendar and every entity have to come back as they were, the dart may not count twice, and the visit has to go on.

The log shows the seconds of every phase, such as `Scenario phase: resilience (46.3 s)`. A phase that hangs fails after its budget of time with the line that it waits at, as a step of the browser test does (see [When a step hangs](#when-a-step-hangs)).

### Recorded Board Manager answers

The unit tests and the end-to-end test each talk to a double of the Board Manager: `tests/local_helpers.py` registers its answers with the HTTP mock of Home Assistant's tests, and `tests/e2e/board_mock.py` serves them in a container of its own. Both answer like the recordings in [`tests/fixtures/board_manager/`](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/tests/fixtures/board_manager/README.md): one folder per Board Manager version, 1.0.7, 2.0.0, 2.0.2 and 2.1.0, with one file per route the integration reads, the frames of the socket while darts are thrown and taken out, and `capture.json`, which says where the recording comes from. The double of the end-to-end test puts the board ID and keys of the test and the state of the board it simulates over its recording; that of the unit tests answers exactly as recorded, unless a test gives answers of its own.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/board-recordings-dark.png">
  <img src="images/en/board-recordings-light.png" alt="Recorded Board Manager answers: scripts/capture_board.py records what a real board answers and replaces its ID, its keys and the addresses of its network by placeholders. The recordings of Board Manager 1.0.7, 2.0.0, 2.0.2 and 2.1.0 in tests/fixtures/board_manager are what the double of the unit tests and that of the Docker end-to-end test answer. tests/test_board_contract.py checks that both answer every route in the shape of its recording, that the integration reads every recording and that none keeps a secret, and fails when a double drifts." width="480">
</picture>

`tests/test_board_contract.py` holds both doubles to the recordings. It fails when the double of the end-to-end test answers a route, or sends a frame, with other keys or types than its recording, when the double of the unit tests answers anything else than its recording, when the integration rejects a recording or ignores one of its frames, and when a recording keeps a secret. It also records the double of the end-to-end test of every generation of the Board Manager with the capture script and compares the result with the recording.

A test that sends darts through `async_receive` and then moves the clock gives the double of the unit tests the same state with `reads_say` of `tests/local_helpers.py`, as a real board answers a read with what its last notification said. Moving the clock past the next poll makes that poll due, and Home Assistant runs it as a background task, which `hass.async_block_till_done()` doesn't wait for: a double that still answered with an empty board would take the darts off the board whenever that task happens to end before the test looks, and the test would fail once in a while. A read that was asked before a notification and answered after it is a different case, which the integration handles itself: it keeps the newer notification, as `tests/test_multi_board.py` shows.

A real board makes a recording with `python scripts/capture_board.py <address of the board PC>`. The script reads every route, records the socket for a minute (`--seconds`, or `--frames` for a number of frames) and on Board Manager 2.1 its second socket as well, of whose 30 frames a second it keeps the first of each kind, each that says something new and one every ten seconds, replaces the board ID, the API key, the TLS key and certificate, the serial numbers of the cameras, the name and address of the board PC and every private IPv4 address by [documented placeholders](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/tests/fixtures/board_manager/README.md#placeholders), such as `board-1` and `private-board-api-key`, in whatever spelling the board writes their keys, and writes the folder of the version the board reports. It writes nothing that still holds one of them. The recordings of today are built from the shapes the integration was developed against (`"captured": null`); a capture of a real board replaces them, and a [board compatibility report](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/new?template=board_compatibility.yml) asks for one. A new folder needs no change of the tests: every test of the contract takes it up. A new folder makes `tests/test_consistency.py` fail until the table of supported devices lists it, and a folder of a newer version also until each sentence such as "tested up to 2.1.0" names it.

## Demo instance and browser test

`tests/e2e/demo.sh` starts Home Assistant with a simulated board, a finished training session, twelve weeks of practice of three made-up players, a week of sessions and matches in the training calendar, four weeks of long-term statistics for the graphs, players linked to persons with pictures, highlight photos, an automation from the weekly report blueprint and a dashboard with all cards at <http://127.0.0.1:18124/homedarts-demo/board>. Login is not needed from the local network.

`tests/e2e/browser.sh` checks the cards in Chromium, in WebKit for Safari and in Firefox, against the demo:

- the cards are registered on every load;
- a dashboard without a darts card: it loads only the small module, less than 20 KB, and never `homedarts-card.js`, while the pickers offer every card; the first card on the page then loads the module once;
- the live visit, highlights and controls with confirmation;
- the practice game, match and training games;
- the training heatmap with dart positions, history and sessions, and the status card;
- the scoreboard and its caller, the end of a match with its music, silence and victory, the players card with badges and trends, the leaderboard, the doubles card, and the download of the players export;
- the generated dashboard, the forms of all seven cards, the strategy editor and the light theme;
- the new game screen, scoreboard, keypad and tournament on an 800 × 480 tablet, without sideways scrolling and with targets of at least 44 px, and idle mode on a device that asks for reduced motion;
- touch screens driven by taps: an iPhone with the safe areas of its status bar and home indicator, a small Android phone, an iPhone on its side and a 24 inch touch monitor, with a theme of see-through cards. Every game of the new game screen is tapped, a match is started, played and ended there, and four players with long names play X01 and Cricket. On the board of the keypad two fingers zoom in and a finger aims with the loupe and enters a treble 20 where it lets go; the board to correct a dart opens zoomed in on a small screen, and a tap corrects it. The scoreboard has to stay one screen high above the home indicator, the start bar has to cover what scrolls beneath it, and the board may neither cover a key nor draw beyond its box;
- Safari on an iPhone, in WebKit, signed in as a phone that opened Home Assistant before, with the tokens of the frontend in its storage, so that its first load shows the dashboard without the login page: the automatic dashboard has to open although `homedarts-card.js` comes six seconds late, after Home Assistant stopped waiting for the element of the strategy, and the page has to load the module once. Then every game of the new game screen has to stay under the finger that taps it;
- Firefox on a desktop, whose Gecko differs from Chromium and WebKit in the focus in a shadow root, in layout, in pointer events and in the order of its timers: the checks of the Chromium steps for a visit on the scoreboard, the new game screen, a new session on the training card with a dart on its heatmap, and the form of the live card. Each page starts signed in, because a page that signs in first leaves for the login page, and Firefox reports the imports this cancels as a console error of the card;
- every view of both dashboards and the scoreboard's own screens, with the scoreboard during a game, the keypad's board and the board of a correction, on nine sizes, from a small phone to a 27 inch touch monitor, both ways round and in German, and on the phones the scoreboard during a game in English, Spanish, French and Dutch too: no card wider than the screen, no text cut off, lying on other text, running over the edge of its tile or smaller than 11 px, no row of buttons running over its edge, no control smaller than 40 px on a touch screen, and no full-height scoreboard below the screen;
- steady heights: X01 with routes, setups, a bust and the game shot, a match of legs and sets, Cricket, Tactics, Killer and 121 checkout, dart by dart on four sizes in German. From the start of a game to its last dart, no card and no part of the scoreboard may change its height, on the live card beside the scoreboard, the full-height scoreboard and the live card with its game;
- accessibility: every card meets WCAG 2.1 at levels A and AA, checked by [axe-core](https://github.com/dequelabs/axe-core) on a laptop and an iPhone in the dark and the light theme (see [Accessibility check](#accessibility-check));
- a browser in Dutch, French and Spanish, which gets the cards and the entity texts of Home Assistant in its language.

While working on a screen, `BROWSER_STEPS` runs only the steps it names, comma-separated: the whole name of a step runs that step alone, such as `BROWSER_STEPS="training card"` without the *training card editor*, and the beginning of names every step it begins, such as `BROWSER_STEPS="touch,every screen size,correcting"`; a name that begins no step fails. `BROWSER_SCREENS` runs only some of the sizes, such as `BROWSER_SCREENS=iPhone`, and fails on a name that is no size. With `BROWSER_SCREENSHOTS=1` the size check keeps a full-page screenshot of every view and size in `tests/e2e/artifacts/screens/`, to look at by eye.

After each step the log shows its seconds, such as `Browser step: steady heights (74.2 s)`, and `browser-steps-table.md` among the artifacts lists every step with its seconds; in CI the summary of the job shows that table.

### The browser test in shards

The steps take almost six minutes in a row. Each belongs to one of four groups of about the same seconds (`steps()` in `tests/e2e/browser.py`), and `BROWSER_SHARD=k/n` runs the k-th of n parts of the groups in their order: `1/1`, the default, every group, `1/2` the groups 1 and 2, `2/4` the group 2. `BROWSER_WORKERS=W` splits the shard of the machine once more: worker w runs the shard `(k - 1) * W + w` of `n * W` on a demo instance of its own, side by side, so `1/2` runs the same groups 1 and 2 with one worker, one after the other, and with two, the shards `1/4` and `2/4` at once. Each worker has its browser, a Compose project of its own (`homedarts_browser_1`, …), the next port from 18125 on and a folder of its own among the artifacts (`shard-3-of-4`). Each line of a worker in the log begins with its shard, such as `[3/4]`. `browser.sh` refuses more shards than groups before it starts anything, such as `BROWSER_SHARD=2/4` with `BROWSER_WORKERS=2`.

```sh
BROWSER_WORKERS=4 bash tests/e2e/browser.sh                   # every step, four shards at once
BROWSER_SHARD=2/4 bash tests/e2e/browser.sh                   # one shard: the steady heights
BROWSER_SHARD=1/2 BROWSER_WORKERS=2 bash tests/e2e/browser.sh # the first runner in CI: groups 1 and 2
```

Every step starts from the board between games, whatever the step before it left: `Board.between_games()` in `browser.py` stops a tournament, turns off the keypad, the game and the teams, sets one player, one leg and one set without the bot, starts the detection, clears the board and waits until Home Assistant shows all of it. It does that through a page of its own that shows no card. A card that showed a game opens its new game screen by itself eight seconds after the game ends, so a game left running would open that screen in the middle of the next step. Only the training card and the live card read the demo as `demo.py` left it, its session and the visit on the board; they come first in group 1, and nothing is reset before them. So every shard, and every step on its own, passes as the whole run does.

`tests/test_e2e_shards.py` checks the groups without a browser: every step has one, every number of shards from one to four runs every step once and in its order, the steps that read the demo as it started come first, the dartboard without Autodarts comes last, and the steps launch Chromium, WebKit and Firefox, with Firefox in a job of one worker. It also runs `browser.sh` with a stand-in for `docker`, which shows the shard, project and artifacts of every worker, and that a failed worker fails the run and keeps its logs alone.

Firefox has one step, *Firefox on a desktop*, in group 3, whose runner has no second browser. The image of Playwright already contains Firefox, so the step needs no job, no host and no image of its own, and it adds about 15 seconds to its shard.

The seconds of its steps make a group slower or faster. When a step grows, `browser-steps-table.md` of its shard shows it, and moving a step to another group in `steps()` balances the shards again.

### How the browser test waits

The browser test waits for what it checks, never for a fixed time, which would be too short on a slow runner and too long everywhere else. `tests/e2e/pages.py` holds its waits:

- `show()` opens a view on several pages at once: with a load of the page the first time, and then within the app, as its links do. That keeps the frontend and its websocket and takes a tenth of a second instead of a load of the whole app. An address with a query or a fragment, such as `?edit=1` for edit mode, loads the page, and so does every view after one: the app reads them only when it starts and keeps what they set in the views it opens within. It waits until the cards of the view have replaced those of the view before and have drawn.
- `expect_state()` waits until every page shows the states that a move at the board sets, such as `num_throws` 2 after the second dart of a visit, or `local_status` `takeout_in_progress` while the darts are pulled. A state that the frontend doesn't know yet, as while it still connects, counts as not there yet, and the wait goes on.
- `settle()` waits until a page has come to rest: its cards have drawn, no request of the frontend on Home Assistant's websocket waits for its answer, no frame came for 100 ms, no animation of a card is running, and the browser has drawn two frames since. A script that every page runs before Home Assistant's own follows the websocket for it. The pages of a step wait at the same time, each in a script of its own, so that a dozen of them take as long as the slowest; only when one doesn't settle does the test ask them one after the other, to name it.
- `run_until()` lets the time of a timer of a card pass in a moment instead of waiting it out.
    - The pages of *tournament* and *tablet screen* run Playwright's clock, which the step installs before the page loads (`page.clock.install()`), and `run_until()` runs that clock forward a second at a time, with every timer that falls due on the way, until what the timer leads to shows: the table with the next match after the eight seconds of the summary of a match, and idle mode once the scoreboard of the idle view has been quiet for ten seconds.
    - A target that has not shown in the time that the step gives it on the clock of the page fails the step with what the card showed instead, so a summary that does not end or an idle mode that does not start still fails it, and the two steps take a few seconds instead of half a minute.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/browser-waits-dark.png">
  <img src="images/en/browser-waits-light.png" alt="How the browser test waits: all screens of a step are open at once. After a move at the board, such as a dart, the test waits until every page shows the state the move sets, such as two darts in the visit. After a view it opens, it waits until the cards of the view before have left every page and the new ones have drawn. When a move starts a timer of a card, such as the summary of a match or the time before idle mode, it runs the clock of the page forward a second at a time until what the timer leads to shows. Then it waits until every page has settled: its cards drawn, no request on the websocket waiting for its answer, no frame for 100 ms, no animation of a card running, and two frames drawn. It then checks every page, the layout, the heights or the accessibility, and goes on with the next move or view. A page that does not get there in time fails the step with what it waited for and what it shows." width="560">
</picture>

The steps that look at many screens open them side by side and play every game once for all of them: *every screen size* its nine screens, and then the phones in four more languages; *steady heights* its four screens with three views each; *accessibility* its four screens and themes, where axe-core scans all of them at the same time; and *a dartboard without Autodarts* its nine screens. A wait that runs out names the page with its screen size and language, what it waited for and what the page showed instead, such as the request that got no answer or the state of each entity.

`tests/test_e2e_waits.py` fails when the browser test waits a fixed time with `page.wait_for_timeout`, except for the two waits it lists with their reasons, each called once: a finger that rests on the loupe for 120 ms before it lets go, and the six seconds for which the Safari step holds back `homedarts-card.js`. No script that drives a browser may call `time.sleep`: Playwright's sync API handles the events of the browser, such as a request that a route holds back, only inside its own calls, so a sleep stops all of them. `tests/test_e2e_waits.py` also fails when a step runs the clock of a page that it installs only after the page has loaded, or never, because the timers of the cards would then run on the real clock.

#### When a step hangs

A wait that never ends would run until the time limit of its job, and GitHub cancels a job at its limit: then no step after it runs, so the job keeps no screenshots and no logs, and nothing explains it. So every step has a budget of time, and `tests/e2e/watchdog.py` fails a step that runs longer:

- **The budgets.** A step of the browser test may take about three times its longest run in CI, and at least two minutes: `budget` of its `Step` in `steps()` of `tests/e2e/browser.py`, 390 s for the *steady heights* and 150 s for *every screen size*. A section of the screenshot tool may take about twice its longest run (`BUDGETS` in `tests/e2e/screenshots.py`, 570 s for *more games*), and a phase of the scenario three times (`phase()` in `tests/e2e/scenario.py`, 150 s for the *resilience*).
- **The stack of the step.** When the budget runs out, the log shows `Watchdog: steady heights took longer than 390 s. It waits here:` and the stack of the step, down to the line that it waits at, and the step fails with that message. A step that waits in a call of Playwright gets the call cancelled, so that the screenshots of its open pages still come; a phase of the scenario shows every coroutine that waits for the next one. A hang that no exception reaches, such as one in C code, ends two minutes later: faulthandler prints the stack of every thread and ends the process.
- **The time limit of the step.** Each step of `e2e.yml`, `visual.yml` and `twice.yml` that runs a test script has a time limit of its own, three minutes or more before that of its job, such as 12 minutes for the browser test in a job of 15. A step that runs out of time fails, and the steps after it keep the artifact and explain the failure.
    - **How a step stops:** The step runs its script with `exec`, so that the script itself gets the SIGINT with which GitHub stops the step: `run.sh`, `browser.sh` and `screenshots.sh` then first end their browser or the scenario that still runs, so that no container outlives the step, and print the state of their containers, what each of them uses of the CPU and the memory, and the end of the log of Home Assistant. `browser.py` notes the step that runs in `browser-steps-table.md` before it starts, so `browser.sh` names that step too.
    - **The screenshot bot:** The screenshot bot of the blueprint gives the step that renders a shard 21 minutes as well, `timeout_minutes` of `.github/screenshots.toml`, and runs `scripts/screenshots.sh` with `exec`. GitHub's SIGINT at that limit reaches only this script, not the screenshot tool that it runs, so the script gives each group three minutes less than its step, 18 minutes, and stops `tests/e2e/screenshots.sh` with SIGINT itself, with the same diagnostics and two minutes for them instead of the runner's ten seconds: the group fails before its step runs out of time. The bot then keeps the folder `tests/e2e/artifacts/` of the shard (`failure_folder`) as the artifact `failed-render-<shard>-attempt-<attempt>`, for seven days.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/step-budgets-dark.png">
  <img src="images/en/step-budgets-light.png" alt="When a step of the end-to-end tests hangs: every step of the browser test, section of the screenshot tool and phase of the scenario has a budget of time, about three times its longest run in CI. A step that ends within it goes on to the next. One that takes longer gets its stack printed by the watchdog, down to the line that it waits at, and fails with its name; a hang that no exception reaches ends two minutes later, when faulthandler prints the stack of every thread and ends the process. A run that outlasts the time limit of its step in the workflow, three minutes or more before that of the job, gets SIGINT from GitHub, and the script prints the state of its containers. Either way the step fails while the job still runs, so the artifact keeps the screenshots and the logs, the PR coach explains the failure and the flaky-test bot names the step." width="560">
</picture>

The step *the watchdog*, in group 3, checks in every run that a wait in a page that never ends and one of the step itself each fail within seconds, and that the page still answers afterwards: it runs on the Playwright of the run, whose sync API the watchdog relies on. The drill *a hung step* shows what a hang leaves behind; it runs only when `BROWSER_STEPS` names it by its whole name, and fails after 20 s:

```sh
BROWSER_STEPS="a hung step" bash tests/e2e/browser.sh
```

A step that only grew slower gets a larger budget. `tests/test_e2e_watchdog.py` checks the watchdog without a browser, also with a small model of Playwright's sync API, and `tests/test_e2e_workflow.py` that every step of the workflows that runs a test script ends three minutes or more before its job, and that every budget, with the two minutes for the screenshots, ends before its step.

### Accessibility check

The browser step *accessibility* runs [axe-core](https://github.com/dequelabs/axe-core) over every card of every view of both dashboards, the idle screen, a practice match on the live card and the scoreboard's own screens: the new game screen, the keypad and its board to tap, the board of a correction and Cricket. It does so on a laptop (1280 × 800) and an iPhone (393 × 852) with touch, each in the dark and the light theme, against the rules of WCAG 2.1 at levels A and AA, such as the contrast of text, names of controls and roles, and keyboard access to what scrolls.

- A serious or critical violation fails the step, with the screen, the view, the card, the rule, the element and what is wrong. Moderate and minor ones are listed in the log.
- `tests/e2e/accessibility-baseline.toml` lists the violations that are accepted for now, each with its reason: an entry names the rule, the card and a `target` that is part of the selector axe-core gives the element. The step names an entry that no longer occurs, so that it goes. The list is empty: every card passes.
- The step keeps every violation and every view it checked in `accessibility.json`, with the other artifacts of the browser test.

axe-core comes from `package.json`, pinned in `package-lock.json`, so run `npm ci` before `browser.sh`, as the CI does; `BROWSER_STEPS=accessibility` runs the check alone. Fix a violation in the card rather than accepting it: muted words take `--ad-muted-text` of the [building blocks](#ui-building-blocks), which keeps the contrast in both themes and on the tint of a tile, every control has words or an `aria-label`, and what scrolls can be reached with the keyboard.

When a step fails, the browser test saves a screenshot of every open page, and
the scripts save the Home Assistant log, in `tests/e2e/artifacts/` or in the
folder named by `E2E_ARTIFACTS`. The Safari step also saves its Playwright trace,
`…-trace.zip`, which `playwright show-trace` or <https://trace.playwright.dev>
opens, and its timeline, `…-timeline.txt`, which the log shows as well: when each
page opened, when each request of the integration's files was sent and done, and
the text the page showed, such as *Timeout waiting for strategy element*. They
tell a bug of the cards from one of the test. CI keeps them as a workflow
artifact for 14 days.

## Screenshots

`tests/e2e/screenshots.sh` regenerates every image in `docs/images/en` and `docs/images/de` from the demo, including the animated WebP images, and compresses the PNG images with pngquant. The pictures in `docs/images/skins` are the beginnings of the films in the repositories of the skins, and somebody makes them by hand after a new film. `tests/e2e/screenshots.py` has one function per image or animation, so a single image can be regenerated by calling its function against a running demo. Every image shows the simulated board and synthetic players, so no personal data can appear; the secret address of the online bridge is masked. The tool never opens the network search, which would list real boards. The diagrams in `docs/images` come from `scripts/render_diagrams.sh` instead (see [Diagrams](#diagrams)).

When a capture fails, the tool saves every open page in `tests/e2e/artifacts/`. Keep your own debug screenshots there as well: Git ignores that folder and PNG files directly in `tests/e2e/`.

Every step of a section takes its page with `alone()` of `tests/e2e/pages.py`, which first closes the pages of the steps before. A page left open goes on drawing behind the next one: a board keeps its beds blinking and its halo pulsing, at 60 frames a second, and the browser shares its processors and its compositor with all of them. The section *people* once had sixteen pages open behind its heatmap, seven of them boards, and the heatmap drew fewer than two frames in 30 seconds, so its screenshot timed out. A step that fails keeps its page open, and its screenshot still comes. `tests/test_screenshot_groups.py` fails on a step that gets a page that nothing closes, such as `players_card(context.new_page())`.

### The same images in every run

Two runs of the tool render the same images, byte for byte. So an image that changed always shows a card or a screen that changed, and the [screenshot bot](#screenshot-bot) and the [visual check](#visual-check) can tell:

- **A frozen clock.** The demo of the screenshots stands at Tuesday, 29 September 2026, 20:30 (`DEMO_TIME` in `screenshots.sh`), whenever it runs. `tests/e2e/frozen/sitecustomize.py` sets this clock for Home Assistant and every script in its container, through `compose.frozen.yaml`, which `demo.sh` adds when `DEMO_TIME` is set.
    - The clock moves only when the demo moves it: every move at the simulated board, a dart, a takeout or a new status, takes two seconds, in `demo.py` as in `screenshots.py`, written into the file `.demo_clock` in the configuration of the demo. So every time Home Assistant records comes out the same in every run, to the millisecond, while the history of the board, the length of a session and the training time of the weekly report look like a real evening; the weekly report gets the minute it waits for in the same way.
    - The browser shows the time of the demo too: Playwright's clock stands still at it, except in the pages of the game animations, where the result of a tournament match has to show for its time; their frames show no time.
    - The page of the statistics graphs asks for reduced motion, so that Home Assistant draws their lines at once instead of as an animation, which the standing clock would stop.
- **One source of changes.** The frozen demo doesn't poll the board: every change comes over the board socket, in the order the board sends it, never first from a poll whose moment depends on the run.
- **Fixed random numbers.** The darts of the bot, and every other random number without a seed of its own, start from the same seed.
- **Still pictures.** Before every screenshot and every frame of an animation, the tool waits for pictures and icons that are still loading, lets transitions and fade-ins jump to their end and stops endless animations, such as the blinking beds, at the same moment. It goes on until a card has stopped changing and two looks a tenth of a second apart find nothing moving.
    - Before that, a page that opens or changes its size waits until it has what Home Assistant sends it: every card drawn, its fonts loaded and no request of the frontend waiting for its answer on the websocket, with `loaded()` of the browser test's `pages.py`, instead of a fixed time that is too short on a slow runner.
    - Chromium draws every picture whole and animates on its main thread (`STEADY_CHROMIUM` in `screenshots.py`).
    - The tool leaves out `--run-all-compositor-stages-before-draw`, which others use for pictures that come out the same. With it, Chromium waits without a limit for every part of a frame, and a single one that doesn't come stops the pictures of the page for good, while its scripts go on: in the visual check, `device.png` ran into its 30 seconds, and so did the picture of the failure (#1035). A view transition, such as those of the dialogs of Home Assistant, stopped 22 of 26 pictures of a test page that way, and none of 598 without the option.
    - The toolbar of a dashboard casts no shadow on what scrolls beneath it, a card taller than the screen is taken from the top of the page, and the dialog of the board's events opens once the recorder has written the last event it shows (`RECORDED`), not after a fixed time.
- **Colours in a fixed order.** Home Assistant gives every state it draws in a history or an activity list a colour of its own, the next of its palette, in the order it draws them first, for as long as the page lives; the events entity of the board has a new state with every event.
    - The timeline of a history draws only the state that lasts longest in each pixel, so which states it colours first depends on its width at the moment its data arrives, and the history and the activity of the dialog arrive in either order.
    - So before the dialog opens, the tool draws every event of the last 24 hours once, newest first, in an activity list of its own out of sight (`COLOUR_EVENTS` in `screenshots.py`): the dialog finds every event coloured, and the newest ones always get the first colours of the palette, however many events came before.
- **Every text of the settings.** Home Assistant loads the texts of its settings, such as the names of their tabs, apart from its other texts.
    - **What went wrong:** It merges every load into the texts it holds, but shows only what its newest load put together, and it counts on its timers without delay to run in the order they were asked for. They need not: Chrome holds back a timer asked for deep inside other timers, and Playwright's standing clock one asked for during a tick. A later load that overtakes the settings' then leaves a page of the settings without the names of its tabs and the heads of its columns for as long as the page lives; two renders of the screenshot bot failed that way.
    - **The settings:** So the pages of the settings wait until their texts are merged and then have Home Assistant update its texts once more (`SETTINGS_TEXTS` in `screenshots.py`).
    - **The setup of HomeDarts:** The texts of the setup of HomeDarts come the same way: a load that overtook them showed the menu of the setup with an arrow and no words in each entry, and the section `manual` waited in vain for its entry. So the setup, in `setup-menu.png` and `setup-manual.png`, answers the question of Home Assistant whether to set up HomeDarts, waits for its menu, has the texts updated once more (`SETUP_TEXTS`) and only then waits for the entry; when the entry still doesn't come, the error says what the dialog and each entry of its menu show instead (`setup_menu`).
- **A search field with its text.** A search field of Home Assistant keeps the text that it first shows. One that shows before the texts of Home Assistant have come says *Search* for good, in German as well, and whether it does is a race between two requests. So a page of the settings opens within the app once it has its texts (`settings_page` in `screenshots.py`).
- **A field with its focus.** The dialog that adds a dashboard gives its search the focus as it opens, before or after the tool took the focus away: 7 of 32 renders of `setup.webp` showed the search with the focus. So the picture shows it with the focus in every run (`field` of `tap_to` in `screenshots.py`).
- **Dark or light, known to Home Assistant.** Home Assistant asks for its themes and its configuration at once, and notes whether its colours are dark only when the themes come second. When they came first, the page was dark, but the dialog of the dashboards in `setup.webp` showed the light version of its pictures, in 2 of 32 renders. So every page has Home Assistant apply its theme once more when it didn't note it (`KNOWN_COLOURS` in `screenshots.py`).
- **The pointer out of the picture.** Playwright leaves the pointer where it clicked. A button that comes to lie under it, such as *Submit* in the next step of a dialog, takes its hover colour only when Chrome looks again, at a moment of its own, and pngquant then chooses other colours for the whole picture, up to the flights of a dart in a logo. So the pointer leaves before every picture and every frame (`settle`).
- **Nothing scrolled by a click.** Playwright scrolls to what it clicks, not always to the same place. The heatmap of `heatmap-modes.webp` then ended a fraction of a pixel below the window in most runs, but not in all, and the last row of its picture wasn't its own. So its window holds the whole card.
- **A font of its own for the website.** The container of the browser has none of the fonts that the playground for skins names, and Chromium rounds the height of a font of the system by the scale of the screen, which it learns a moment after its start: a label in `playground.png` stood a pixel higher in some runs. So the tool gives the page the Roboto of Home Assistant, the font that it asks for first (`roboto` in `screenshots.py`).
- **States, not times.** A picture waits for what it shows, not for some time that is enough on a quiet machine. The dialog of Assist gives its field the focus seconds later on a busy runner, in some runs not at all, and the label of the field moves up with that; so the tool gives it the focus until it keeps it. The form of the online bridge's options gets its editor last, which moves the box under the click: a click that misses saves the options instead of showing the address, the board starts anew, and the heatmap after it loses the darts of the current visit.
- **Fixed addresses.** The online bridge shows `homeassistant.local` as the address of Home Assistant (`internal_url` in `demo.configuration.yaml`), not the address Docker happens to give the container.
- **The subject, whole.** What a picture is of has to be wholly in sight: the tool scrolls it there, lets the window grow where it is too tall, and gives the window its size back afterwards (`whole` in `screenshots.py`). A picture of a page names what it has to show (`page_shot`). If the page still hides a part of it, below its edge or behind a bar, the run ends with the name of the picture, instead of saving a picture of something else.
- **The dialog alone.** Every picture of a dialog shows the dialog without the page behind it, with clear round corners (`dialog_shot` in `screenshots.py`): the setup in `setup-menu.png`, `setup-local.png` and `setup-manual.png`, the editors of the live card and of the generated dashboard in `card-editor.png` and `strategy-editor.png`, the events of the board in `board-events.png` and the options of the online bridge in `online-bridge.png`.
    - **Why:** The page behind a dialog changes with what has nothing to do with the dialog: the page of the integration behind the options of the online bridge counts the entities of the integration, so a pull request that added two of them changed `online-bridge.png`, and pngquant then chose other colours for the whole picture. Three digits became 2 % of its pixels.
    - **Whole pixels:** A dialog in the middle of the window stands at a fraction of a pixel when its height has one, as the form of the board's address does, and a screenshot of it would take a strip of the page above and below it as well. So the tool takes the whole pixels around the dialog and cuts the picture to the pixels within its box.
    - **Checked:** `tests/test_screenshot_groups.py` fails on a step that opens a dialog and takes a picture of the whole page, also when a helper such as `open_card_form` or the edit mode of the generated dashboard opens it.
- **A fixed version.** The page of the integration shows its version, which every release changes. In the frozen demo, `sitecustomize.py` lets Home Assistant read only the major version from the manifest: the page shows *Version 1* for every 1.x release. So a release changes no image that shows the page, and the visual check doesn't report such an image on every pull request after it. Everything else on the page is as Home Assistant draws it; outside the frozen demo, it shows the full version.
- **Pinned compression.** pngquant 2.18.0 of Ubuntu 24.04 compresses every PNG image right after it is taken. `tests/e2e/pngquant.sh` installs it in the pinned Playwright image from Launchpad, where every published package keeps its address, and checks both packages against their SHA-256. The animations come from the pinned Pillow.

To find out what differs between two runs, `KEEP_RAW=1` keeps every image and every frame of an animation as taken, before compression, in `tests/e2e/artifacts/raw/`, one folder per language; `tests/e2e/compare.py` compares two folders of images.

The workflow *Same images* (`twice.yml`) holds the tool to this. Every week, on demand and after a change of the tool reaches `main`, it renders the images that have come out differently before twice, each time from a fresh demo (the sections `flapped`, `manual` and `setup`), and `compare.py --twice` fails on the first pixel that differs. It has no threshold, not even that of the [visual check](#visual-check): the same code draws the same pixels. A failed weekly run opens an issue of the bot-health bot that names the images, and the artifact holds both images with their differences. Between runs, the same comparison holds any group:

```sh
export LANGUAGES=en SCREENSHOT_GROUP=3/4
IMAGES=tests/e2e/artifacts/twice/first bash tests/e2e/screenshots.sh
IMAGES=tests/e2e/artifacts/twice/second bash tests/e2e/screenshots.sh
python3 tests/e2e/compare.py tests/e2e/artifacts/twice/first tests/e2e/artifacts/twice/second /tmp/twice --languages en --twice
```

Without `DEMO_TIME`, as in `demo.sh` for a preview or in `browser.sh`, the demo runs on the real clock.

### Groups side by side

The tool renders its images in four fixed groups (`GROUPS` in `screenshots.py`), and every group starts from a fresh demo: the cards with the first games; more games with the bracket of a tournament, and the quick start; the players with the matches they play themselves, and the dartboard without Autodarts; the corrections of a dart and a match against the bot, the formats, the big tournaments and the calendar. The sections of a group run in their order, and a later one sees what an earlier one played: the darts of the bot in the formats go on from its first match in the corrections. A group never sees what another one played, so it renders the same images on its own as after the others, and the groups can render side by side, each on a runner of its own:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/screenshot-groups-dark.png">
  <img src="images/en/screenshot-groups-light.png" alt="How the visual check and the screenshot bot render the images in groups: Each language renders in four groups at once, each group on a runner of its own. For a pull request, each job of a group of the visual check first looks for an earlier run of the visual check, on a branch of this repository, that rendered the same files; it takes the images of that run in under a minute. Otherwise, and in every run of the screenshot bot, each group renders from a fresh demo. The cards and the first games make group 1, more games with the quick start group 2, the players with their own matches and the dartboard without Autodarts group 3, the corrections of a dart, the formats, the big tournaments and the calendar group 4. The visual check puts the four groups of each language together, compares them with the images that main renders and writes the comparison into one comment on the pull request. The screenshot bot renders each group of each language as a shard, beside the recording of the live demo, and once every shard rendered, it keeps one pull request with every picture that changed." width="560">
</picture>

`screenshots.sh` and `visual.sh` render every group in turn, each from a fresh demo, and `SCREENSHOT_GROUP=2/4` renders the second group alone. `IMAGES` names the folder below the repository root that the images go to, `docs/images` unless given. `SCREENSHOT_SECTIONS=flapped,manual,setup` renders these sections instead of those of the group, as [*Same images*](#the-same-images-in-every-run) does. The [visual check](#visual-check) renders each group of each language in a job of its own, eight jobs side by side of seven to eight minutes each, where two jobs took twenty minutes before. A job per language then puts its groups together and compares them with the committed images (`tests/e2e/collect.sh`), as `visual.sh` does on one machine; it fails when a group left no images or two groups rendered the same image. The [screenshot bot](#screenshot-bot) renders the same groups as shards of its own, side by side as well.

Each job of a group, of the visual check and of the screenshot bot, lists the seconds of its sections in its summary, and the log shows them as `Screenshot section: people (220.6 s)`. The job of the visual check that puts the groups of a language together lists every group with its seconds as well, and marks one that took more than one and a half times as long as the shortest (`tests/e2e/group_times.py`): every run of the language waits for its slowest group. On a runner of GitHub, in the visual check of 1 November 2026 (the seconds of a section vary by about a tenth from run to run):

| Group | Sections | Seconds of the sections | The job |
| --- | --- | ---: | ---: |
| 1 | cards, live, practice, games | 335 | 8 min |
| 2 | more games, setup | 313 | 8 min |
| 3 | people, manual | 260 | 7 min |
| 4 | corrections, formats, tournaments, calendar | 293 | 7 min |

Each job also pulls Home Assistant and starts its demo, about two and a half minutes. The two big tournaments of 32 players stop right after their pictures: played on to their champions, about 70 matches that no image showed, they kept their group busy for 14 minutes, and every run of a language waited for it. `tests/test_tournament_formats.py` plays both to their champion instead, with many random results, in under two seconds. A match that only leads up to a picture plays as fast as Home Assistant takes its darts (`quick_visit`), and the weekly report waits a moment for its time, not the rest of a minute. The players play a knockout of five themselves, which no image shows, so they no longer have to follow *more games*, and the two render in groups of their own. In that run the longest job took 8.3 minutes, where it took 9.6 to 10.9 with three groups, and all render jobs of the run, in both languages, 58.9 minutes, where they took 55.7 to 59.4: the seconds that the matches and the weekly report save pay for the start of the fourth demo. `SECONDS` in `screenshots.py` keeps the seconds of each section.

When a group grows clearly longer than the others, a section moves to another group, as long as the sections that depend on each other stay together, in their order: the cards before the games, whose legs would end the graphs of the week; the first match of the bot before the formats, which play the bot again; the calendar and its weekly report, which starts a new week, last in their group or only before the dartboard without Autodarts, whose second board would be the first of the cards without one and which comes last in its group; the quick start, which removes the board of the demo and sets it up again as new, last in its group. A move changes the images whose data came from the sections before it once, and the screenshot bot brings them to `docs/images` after the merge. `tests/test_screenshot_groups.py` checks that every section belongs to one group, that these orders hold, that by `SECONDS` no group takes more than one and a half times as long as the shortest, that the longest group plus its start stays within nine minutes, that the watchdog gives every section at least twice its seconds, and that the scripts, the visual check and the shards of the screenshot bot render as many groups as `GROUPS` has.

### Images rendered once

The images of a group depend on nothing but the files that the render reads, and the same files render the same images, byte for byte ([the same images in every run](#the-same-images-in-every-run)). So before a job of the [visual check](#visual-check) renders its group, it looks for an earlier run that already rendered the same files, and takes the images of that run instead, in under a minute. The job's summary and an annotation say `Reused from run …`, with a link to the run.

- **The key.** `tests/e2e/render_key.py` computes a SHA-256 over the Git objects of every file that the render reads: the integration in `custom_components/homedarts` with its cards and its manifest, the blueprints in `blueprints/automation/homedarts`, which the demo shows, the screenshot tool and the demo in `tests/e2e`, with the compose files that pin Home Assistant and Playwright by digest, and the [recorded answers](#recorded-board-manager-answers) of the simulated Board Manager, without the files that no render reads, which the paths of the visual check and of the screenshot bot skip, such as the browser test or the license of the integration. Of the version in the manifest, the key knows the major version alone, which is all that the demo shows, so a release keeps the key. The language and the group belong to the key too. A job keeps its images as the artifact `rendered-<language>-<group>-<key>`, for seven days, also when it took them from an earlier run, so that the next runs find them.
- **The lookup.** The job asks GitHub's API for an artifact of that name that hasn't expired. It takes the images of the newest one only when a run of the visual check of this repository kept it, for a branch of this repository. It never takes those of a pull request from a fork: such a pull request runs the visual check with the workflows of its own branch, and could keep any images under the key of `main`. When the lookup or the download fails, the job renders the group as before.
- **When it helps.** *Update branches* brings every pull request that waits for auto-merge up to date with `main`, and every update used to render all groups of both languages anew, even when `main` changed nothing that the images are rendered from. So the visual check can start for every file of the key, also when a pull request changes only the Python of the integration or a blueprint: a full render costs its time only when those files really changed.
- **The images of `main`.** The job that compares takes the images that `main` renders the same way, by the keys of the commit of `main` that GitHub merged the pull request into (`render_key.py main`). `main` takes only pull requests that are up to date with it, so the visual check of the last one that changed a file of the key rendered what `main` renders now.
- **Fresh renders.** A run of the visual check on demand renders anew, and so does every run of the [screenshot bot](#screenshot-bot), which keeps no images under a key. They catch what changed outside the repository, such as the icons of Home Assistant's other integrations from `brands.home-assistant.io`.

```sh
python3 tests/e2e/render_key.py key en 2   # the key of the second group in English
```

`tests/test_render_key.py` checks the key, the lookup and the steps of the visual check; `tests/test_consistency.py` checks that the key knows every file that the demo mounts and every path that starts a render, that every file of the key starts the visual check and the screenshot bot, except the manifest, whose version only a release changes, and that the key skips what both skip; `scripts/check-project.sh` fails when a line or a branch of `render_key.py` runs in no test. When the step of the visual check that renders the images gets a new setting, `FORMAT` in `render_key.py` goes up by one, so that no job takes images of the old render.

### Screenshot bot

The **Screenshots** workflow of the blueprint (`.github/workflows/screenshot-bot.yml`) keeps the images current, with this project's `scripts/screenshots.sh`, which renders them in place. After a change of the integration with its cards (`custom_components/homedarts/`), of the blueprints that the demo shows (`blueprints/automation/homedarts/`), of the screenshot tool (`tests/e2e/`, except the browser test and the end-to-end test), of the [recorded answers](#recorded-board-manager-answers) of its simulated Board Manager or of the games of the [live demo](#live-demo-of-the-website) reaches `main`, after every release, every Thursday and on demand, it renders every image of both languages anew and compares them pixel by pixel with the committed ones. `.github/screenshots-paths.txt` lists those files, as the paths of a workflow, and `tests/test_consistency.py` keeps the list in step with the visual check and the [key of the images](#images-rendered-once).

`.github/screenshots.toml` names what the bot renders and reaches:

- **Shards**, which render side by side, each on a runner of its own, all of them the same commit of `main`, with the name in `SCREENSHOTS_SHARD`: `en-1` to `en-4` and `de-1` to `de-4`, each one of the four [groups](#groups-side-by-side) in one language from a fresh demo, about eight minutes, and `timeline`, the recording of the [live demo](#live-demo-of-the-website). A group renders into `tests/e2e/artifacts/rendered-<language>-<group>`, as in the visual check, and its images then go over those of its language in `docs/images`. `tests/test_screenshot_groups.py` keeps the shards in step with `GROUPS` and the languages of the visual check.
- **Files besides pictures:** `docs/demo/timeline.json`, which the shard `timeline` records. Two recordings of the same code are the same, byte for byte, so the bot brings one only when the games changed.
- **Hosts**, which the jobs that render may reach besides those of their own steps (GitHub, uv and the Python packages): Home Assistant from GitHub's registry, Playwright from Microsoft's, pngquant from Launchpad and the icons of Home Assistant's other integrations, as in the jobs *render* of the visual check. Harden-Runner blocks every other host, and `tests/test_workflow_network.py` checks that the list names what the images need.
- **Waiting, time limit and failures:** `skip_wait` leaves `launchpad.net` out of the wait for the hosts before the script runs, as the jobs of the visual check do ([network of the jobs](#network-of-the-jobs)); the jobs still allow it, and `tests/e2e/pngquant.sh` asks for it with retries of its own. `timeout_minutes`, 21, is the time limit of the step that renders a shard, as the step of the visual check that renders a group has it, and each group ends three minutes before it ([when a step hangs](#when-a-step-hangs)). `failure_folder = "tests/e2e/artifacts"`: a shard that failed keeps that folder as an artifact for seven days, with the pages that a failed capture saved, the seconds of the sections and the images of the group so far; the pull request never takes it. `tests/test_screenshot_groups.py` checks that the bot takes these settings.

An image whose pixels stayed the same keeps its file. Once every shard rendered, the job *collect* puts them together, and when any picture or the recording changed, the bot opens one pull request, *docs: update the screenshots*, or updates the one still open, as the release app, and it merges itself once every check passes. The description lists every changed image with the share of its pixels that changed. The bot takes every shard or none: when one fails, the pull request stays as it is, and a rerun of the failed jobs renders only that shard. When `main` changed a picture of the pull request while it rendered, the bot renders `main` anew rather than open one that conflicts. The rendering runs without any secret; only the last job, which writes the pull request, uses the key of the release app in the environment `release`, and it runs nothing of the script ([how the blueprint's bot works](https://dennis-otto.github.io/repo-blueprint/features/website.html), decision 0120 of the blueprint).

A shard renders and replaces only the images of its group, and deletes none: no shard knows what the others render. An image that no group renders any more goes with the pull request that drops it, which the [visual check](#visual-check) asks for in its comment. A release starts the bot as well, once its Release workflow passed; the push of the release itself starts no render, as `.github/screenshots-paths.txt` leaves the manifest out, so a release renders once. A change of the manifest without a release waits for Thursday. A release writes its version into `custom_components/homedarts/manifest.json`, and the demo shows only the major version of it ([a fixed version](#the-same-images-in-every-run)): a release of the same major version renders every image as it was, and a new major version, such as 2.0.0, renders them within the hour rather than on Thursday, so that the visual check of later pull requests doesn't report an image that shows the version as changed for days.

The same render runs locally, with Docker; the recording needs the packages of the tests, from `PYTHON` or from a Python that uv makes for `.python-version`. Afterwards, `restore` gives every image that looks the same its committed file back, as the bot does, with Pillow ([decision 0029](decisions/0029-the-images-render-with-the-screenshot-bot-of-the-blueprint.md)):

```sh
SCREENSHOTS_SHARD=en-2 bash scripts/screenshots.sh   # the second group in English
SCREENSHOTS_SHARD=timeline bash scripts/screenshots.sh   # the recording of the live demo
bash scripts/screenshots.sh   # every shard in turn
python3 .github/blueprint.py screenshots restore
```

### Visual check

The **Visual check** workflow (`.github/workflows/visual.yml`) renders the images the same way for every pull request that changes the integration with its cards, the blueprints that the demo shows, the screenshot tool or the recorded answers of its simulated Board Manager, and compares them with those that `main` renders. The manifest alone doesn't start it: release-please writes the version into it in its pull request, which comes anew after every merge to `main`, and the screenshot bot renders a new major version after the release. A group whose files an earlier run already rendered takes those images, such as after *Update branches* brought the pull request up to date with `main` ([images rendered once](#images-rendered-once)). It only reports, because an intended change reaches `docs/images` through the screenshot bot after the merge, with one exception: the screenshot bot deletes no image, so when no group renders an image any more, the comment asks the pull request to delete it, and to take it off the pages that show it.

What it lists is what the pull request changes, and what one sees of it ([decision 0989](decisions/0989-the-visual-check-shows-what-a-pull-request-changes.md)):

- **Compared with `main`, not with `docs/images`.** The committed images fall behind `main` with every merge that changes a card, until the pull request of the screenshot bot merges, hours later in a busy night. Compared with them, every pull request in between listed the changes of the ones before it. So the job takes [the images that `main` renders](#images-rendered-once) from the run that kept them. When no run kept those of a group, such as after a cancelled run or a week without one, it compares the group with the committed images, and the summary and the comment say so.
- **Only what one sees.** An image whose pixels differ only in the shades at the edges of letters, or in the palette that pngquant chose, is no change. The threshold is that of the screenshot bot of the blueprint ([decision 0169 of the blueprint](https://github.com/Dennis-Otto/repo-blueprint/blob/main/docs/decisions/0169-what-nobody-sees-is-no-change-and-frames-point-at-what-changed.md)), which keeps the committed file of such an image; a button that moves by two pixels, another word or another colour is above it. The report names these images apart, under `unseen`, and the summary counts them.

Where the result shows:

- the summary of the job *compare* of each language lists every image that looks different, with the share of its pixels that changed and, of an animation, the frame with the most changes (*changed, most in frame 18 of 25*);
- the artifacts `visual-en` and `visual-de` keep every changed image before and after and, when the image kept its size and frames, two pictures of the frame with the most changes.
    - The **comparison** (`<name>.comparison.png`) shows the place of the change before and after in one picture, of that same frame, in the image's own colours and at its size, with a red frame around each change on both sides, so that one look on a phone tells what changed, also when the change of an animation is in a later frame than the first, which a phone shows of it.
    - The **difference** (`<name>.difference.png`) shows the new image in its own colours behind a light veil of its average colour, with every changed pixel in red and a red frame around each place of change, so that a change of a single pixel still shows when a phone or the pager shows the picture scaled down.
    - `report.json` names both, and the comparison with its frame, as `comparison`, `frame` and `frames`, the names of the report of the blueprint's screenshot bot, so that the pager shows the comparison alone, and says as `visible` of each image whether one sees its change, which the pager asks before it sends a picture. They are the pictures that the screenshot tool of the blueprint draws, so that the changes of every repository made from it look alike;
- the **Visual check comment** workflow (`visual-comment.yml`) writes the list into one comment on the pull request, with the frame of an animation and a link to the artifact that holds the comparison of each image, and updates it after every run. A comment of GitHub can't show a picture of an artifact, so the pager shows it on the phone.

An image that can't be rendered fails the check, and the other language still gets its report: the summary of its job *compare*, its artifact and the comment, which lists its images and names the language that could not be rendered. The comment workflow starts when a check ends (`workflow_run`), so that it may comment on pull requests from forks as well, but it never checks out or runs their code: it reads only the reports of the check, takes nothing from them but image names and numbers it checks, and writes the comment itself. The check runs only when its files change, so it is no required check.

An update of the Home Assistant that the demo runs, in `tests/e2e/compose.yaml`, comes in a pull request of its own, which Renovate merges only once the visual check has passed as well: GitHub's auto-merge would wait for the required checks alone, and Home Assistant 2026.12, which drew the menu of the setup anew, merged so while the visual check failed.

The same comparison runs locally, with the committed images; it leaves the new images in `docs/images` and the report in `tests/e2e/artifacts/visual/`. Every group of a language takes about as long as on a runner of GitHub, seven to eight minutes, and one group alone renders only its own images:

```sh
LANGUAGES=en bash tests/e2e/visual.sh
SCREENSHOT_GROUP=2/4 LANGUAGES=en bash tests/e2e/visual.sh   # the second group alone
git checkout -- docs/images   # back to the committed images
```

`scripts/creator_media.py` turns eight of the animations into the MP4 and GIF files of the [creator kit](creator-kit.md#videos-and-animations) in `docs/media/`, for Reddit, Discord, forums and video editors, which don't all show animated WebP. Run it after the screenshots whenever one of those animations changes; it needs Pillow and ffmpeg. A test fails when a video or a GIF no longer has the length of its animation; it reads the length of a video from its MP4 header itself, so it runs on every machine and in the CI without ffmpeg.

Keep animations short, below about 20 seconds and 1 MB; only the way through the setup, `setup.webp`, takes its real time, under a minute and at most 1.5 MB, as `tests/test_setup_animation.py` checks. Give every image a descriptive `alt` text in both languages. The README uses absolute `raw.githubusercontent.com` addresses and plain `<img>` tags, because HACS shows it outside GitHub; the pages in `docs/` use relative paths and may use `<picture>` for light and dark variants.

## Pages of the website

Every page of the website starts with front matter that describes it in one sentence of 50 to 160 characters, written for that page in its language. Search engines show it under the title of the page, and so do the previews of a shared link:

```markdown
---
description: "X01, Cricket, party and training games in Home Assistant: matches, sets, teams and tournaments, against the bot or each other, with every rule explained."
---

# Games and rules
```

`tests/test_docs_links.py` fails for a page without a description, with a description that another page has, or with the words of the template of a decision. A page that moves keeps its file for the old links on GitHub, with front matter such as `moved: installation.md` instead: on the website it leads to that page at once, in the language of the website, and stays out of search engines, the sitemap and the search of the website (`scripts/mkdocs_hooks.py`).

After its title, a page starts with the line back to the overview on GitHub and the link to the other language, such as `[← Documentation](README.md) · [Deutsch](games.de.md)`. The website leaves that line out, because its menu and its switch of the language do the same. The changelog of the website, `docs/changelog.md`, is the line `--8<-- "CHANGELOG.md"`: the hooks include the file with its links written from the root, so that `docs/games.md` there leads to the page of the website, and its pencil edits `CHANGELOG.md`. `README.md`, which HACS shows too, and its German translation `docs/README.de.md` link to the pages of the website, such as `https://dennis-otto.github.io/homedarts-for-autodarts/games.html` and `https://dennis-otto.github.io/homedarts-for-autodarts/de/games.html`, and not to the Markdown on GitHub, which has no search, no dark mode and no switch of the language. Only their link to the changelog stays on GitHub until the website has published its page. `tests/test_docs_links.py` names the address on the website for every link of the two that still leads to a page on GitHub.

## Live demo of the website

The [live demo](https://dennis-otto.github.io/homedarts-for-autodarts/demo/index.html) plays the cards on the website, without Home Assistant: a 501 against the bot, a Cricket game and a tournament, in the five languages of the cards, on a desktop and a phone. Nobody records it by hand, and nothing in it is made up.

- `scripts/record_demo.py` lets the integration play the games in the Home Assistant of the tests, at a simulated board, on a clock that moves only with the games (`tests/demo_timeline.py` describes them). After every move it keeps the states of the entities that changed and the answers to the positions command of the training card, in `docs/demo/timeline.json`, one line per step. Two recordings of the same code are the same, byte for byte. `tests/test_demo_timeline.py` plays the games in every run of the tests, so a change that breaks them fails there.
- `docs/demo/index.html` and `docs/demo/demo.js` are the page. A small stand-in for Home Assistant hands the cards the states of each step, as Home Assistant would, with every date and time in them moved to the moment of the replay, so a countdown counts and "since" reads today. A button of a card, or a tap on an entity, only shows a note that this is a recording; nothing leaves the page. The website takes the cards from the integration as they are (`on_post_build` in `scripts/mkdocs_hooks.py`), so the demo always shows the cards of its version.
- The [screenshot bot](#screenshot-bot) records the games anew with the images, in its shard *timeline*, and its pull request brings the new recording to `main`. So the demo follows the integration and the cards as the images do.
- `tests/frontend/demo.test.mjs` tests the page with the cards in happy-dom, and the job *live demo* of the [end-to-end tests](#when-the-end-to-end-tests-run) plays it in Chromium (`bash tests/e2e/live_demo.sh`): in every language, on a desktop and a phone, every step, without an error in the console and without a page wider than the screen.

To record anew and see the result, with the packages of the tests and of the website installed:

```sh
python scripts/record_demo.py
mkdocs serve
```

Then open <http://127.0.0.1:8000/demo/index.html>; `?lang=de` at its end opens it in German.

### Playground for skins

The [playground](https://dennis-otto.github.io/homedarts-for-autodarts/playground/index.html) in `docs/playground/` is where people make a [skin](skins.md) of the scoreboard: they change its code, and the real card plays recorded games with it.

- `tests/test_playground.py` plays the games with the engine, by chance and with one seed for each, and `docs/playground/games.json` keeps what the two sensors of a game say after each move. After a change on purpose, write it anew: `PLAYGROUND=write pytest tests/test_playground.py`.
- The skin runs on a stage (`stage.html`), in a frame that shares nothing with the page around it (`screen.js`), and both only send each other messages (`wire.js`). So a skin can neither read the page nor stop it, and a loop without an end costs nobody the code (`loops.js`). `mkdocs serve` lets no other origin load its files, so its stage belongs to the page.
- `repo.js` brings a skin from GitHub by the address of the page ([decision 1023](decisions/1023-a-link-shows-the-skin-of-somebody-else.md)). `trust.js` reads what comes from the stage by its shape, as a skin can speak in its name: everything new that the stage tells goes through it. `draft.js` keeps what somebody changed in such a skin.
- `check.js` is *Check my skin*. The page and `check-skin.mjs`, the command for authors, run the same parts on the same stage. The pictures of the two example skins, `docs/skins/*.webp`, are its `501-tv.png` in Roboto, the font of Home Assistant, at half the width: make them anew when the scoreboard looks different.
- `tests/frontend/playground-*.test.mjs` and `check-skin.test.mjs` test all of it in happy-dom, the command in an installed Chrome, and the job *live demo* opens the page in Chromium, WebKit and Firefox. The picture of the documentation comes from the section *playground* of the [screenshot tool](#screenshot-bot).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/live-demo-dark.png">
  <img src="images/en/live-demo-light.png" alt="How the live demo of the website plays the cards: scripts/record_demo.py lets the integration play a 501 against the bot, a Cricket game and a tournament in the Home Assistant of the tests, at a simulated board on a clock that moves only with the games. After every move it keeps the states that changed and the positions of the darts in docs/demo/timeline.json. The screenshot bot records it anew with the images, and its pull request brings it to main. The website builds from main and puts the cards of the integration next to the page of the demo. In the browser, demo.js replays the steps and hands the states to the cards as Home Assistant would, at the time of the replay; a button of a card only says that this is a recording. The live demo job of the end-to-end tests plays it in every language on a desktop and a phone." width="480">
</picture>

## Diagrams

The diagrams are written in Mermaid, one source per language in `docs/diagrams/`, such as `connection.en.mmd` and `connection.de.mmd`, and rendered as PNG images for light and dark themes, `docs/images/en/connection-light.png` and `connection-dark.png`, because the GitHub app and HACS do not render Mermaid. A page shows both in a `<picture>`, the dark one for a dark theme. A diagram runs from top to bottom (`flowchart TB`), so that it keeps its size on a phone, and has an `accTitle` and an `accDescr` for screen readers, which the `alt` of its picture repeats as `title: description`; `tests/test_diagrams.py` checks all of it. After changing a diagram, render it with Docker, or every diagram without a name:

```sh
bash scripts/render_diagrams.sh connection
bash scripts/render_diagrams.sh
```

The script draws with mermaid-cli 11.12.0, which drew every picture, so that a diagram drawn anew looks like the others. The versions after it draw differently: 11.17.1 dropped the option `--width`, the width of the page that it draws on, which the script sets to 900 pixels, and 12 lays the diagrams out with ELK, in the look *neo* and with narrower labels. So Renovate leaves this image alone, by a rule in `.github/renovate.json5`, and `tests/test_diagrams.py` checks that the script names this version and passes only options that it knows. A newer mermaid-cli comes in a pull request of its own that draws every diagram anew. Draw only the diagrams that you changed: mermaid-cli 11.12.0 draws a rounded shape, such as the start of `connection`, with random points, so its edge differs by a few pixels on every run, while a diagram without one comes out the same, byte for byte.

## Continuous integration

Every pull request, and every push to `main`, runs:

- pytest on every core with a coverage gate, Ruff, strict mypy and the Node tests, with the coverage report in the job summary;
- the Docker end-to-end test against every Board Manager and the browser test, side by
  side, and both again against Home Assistant 2026.8.0, the oldest supported release, when
  a pull request changes what they use; a push to `main` doesn't repeat them for the files
  that its pull request tested (see
  [When the end-to-end tests run](#when-the-end-to-end-tests-run));
- the [visual check](#visual-check) of the documentation images, when a pull request changes the integration, its blueprints or the screenshot tool;
- HACS validation and hassfest;
- for a pull request only, the [release type](releases.md#which-type-a-pull-request-takes): a title of the types `feat`, `fix` or `perf`, or one with `!`, makes a release, so the pull request has to change the package that HACS installs;
- actionlint, CodeQL for Python, the card JavaScript and the workflows, and dependency review;
- Gitleaks and an SPDX SBOM.

A new commit to a pull request cancels the older, still running checks of that
pull request; runs on `main` are never canceled. Every night the end-to-end tests
run in full, also against the current Home Assistant beta, as an early warning
before the next release, which fails on each warning of the beta about the
integration ([Home Assistant's warnings about the integration](#home-assistants-warnings-about-the-integration)). Pull requests replay the same derandomized Hypothesis examples on
every run; every night the **Property tests** workflow runs the property and
state-machine tests with a new random seed. Its summary names the seed, and
running the workflow with that seed replays a failure. OpenSSF Scorecard evaluates
the repository weekly and on every push to `main`.

Pull request titles follow Conventional Commits. The **Pull request title**
workflow checks the title and sets its label; the title decides the next version
(see the [release guide](releases.md)). The **Release type** workflow, whose check
*release type* `main` requires, fails a title that makes a release when the pull
request changes nothing under `custom_components/` or `blueprints/` and not
`hacs.json`: a pull request of workflows, tests, the screenshot tool or pictures is a
`ci:`, `test:` or `docs:` without a fragment of the changelog
([which type a pull request takes](releases.md#which-type-a-pull-request-takes)).

Dependencies are pinned:

- Actions by commit hash, and container images by digest, including the base image of the dev container in `.devcontainer/Dockerfile`; its Features are locked by digest in `.devcontainer/devcontainer-lock.json`.
- Python tools with hashes, in `requirements-test.txt` (compiled from `requirements-test.in` with `pip-compile --generate-hashes`) and `tests/e2e/requirements-browser.txt`. The browser tests run on the Python 3.12 of the Playwright image, so their file is compiled in `tests/e2e/` with `uv pip compile --generate-hashes --python-version=3.12.3`: Renovate installs pip-tools once per run, for the Python of the first lock file it compiles, and would build a second pip-compile file for the wrong Python. Renovate updates a lock file by running the command in its header again and reads an option with a value only as `--option=value`; after `--python-version 3.12.3` with a space it logs a warning in its own run and never updates the file. uv copies the command into the header as it was typed (pip-compile writes `--option=value` itself), so write every option of `uv pip compile` with `=`; `tests/test_consistency.py` fails when a header doesn't.
- Assist's packages in `requirements-test.in` (hassil, home-assistant-intents and gazetteer-matcher) at the versions of the conversation manifest of the Home Assistant that pytest-homeassistant pins, so `tests/test_voice_blueprints.py` talks to Assist as that Home Assistant does. Renovate leaves them alone.
    - When the test plugin brings a new Home Assistant, that test fails until `python scripts/pin_assist.py` pins them again and compiles `requirements-test.txt` with the command in its header, through `python3 .github/blueprint.py locks --compile --fix`, which keeps every other pin.
    - In the pull request of Renovate for a new test base, the fix bot runs the script: it is the `autofix` of the step of the tests in `.github/checks.project.toml`, which runs in the job of the CI where the `requirements-test.txt` of the pull request is installed, and the bot commits both files onto the branch. That pull request turns green by itself when only these pins had to move, and stays red only when the new Home Assistant breaks something else.
- Node tools by `package-lock.json`.

Home Assistant pins its own dependencies exactly, so the test environment can carry a
version with a known advisory that no update here can raise, such as the Pillow 12.3.0
of Home Assistant 2026.10. `osv-scanner.toml`, which OSV-Scanner and
the OpenSSF Scorecard read, accepts such a version with every advisory as a
`[[PackageOverrides]]` entry, with its reason and an `effectiveUntil` date, after which
OSV-Scanner reports it again and someone looks again. `python3 .github/blueprint.py
advisories --fix` (from blueprint 1.0.8 on) writes a rule of Renovate for each into
`.github/renovate-accepted.json5`, so that Renovate tries no fix that the lock file can't
take. A single advisory goes into `[[IgnoredVulns]]` with a reason that starts with the
pinned version, and into `allow-ghsas` of the dependency review. A consistency test fails
as soon as the test base moves past an accepted version, so an exception leaves with the
update that fixes it. OSV-Scanner reads the `osv-scanner.toml` beside each lock file, so the
tools of the browser tests accept a single advisory that no update can fix yet in
`tests/e2e/osv-scanner.toml`, as `[[IgnoredVulns]]` with a reason that starts with the
pinned version, such as Pillow 13.0.0 until its fix of ImageMath is released; the same test
fails once `tests/e2e/requirements-browser.txt` pins another version. The integration itself
ships no Python dependencies.

A Node tool can ask for a package in a range that its fix is outside of, such as ESLint
with minimatch 10, whose advisory GHSA-g3hv-75wg-m249 is fixed only in minimatch 11. Such a
package gets the fixed version as an `overrides` entry of `package.json`, which Renovate
keeps current. The checks of `eslint.config.mjs` show that the tool still works with it, and a
consistency test fails as soon as every tool takes that version, so the override leaves
with the update that makes it needless.

Renovate keeps the Python and Node tools, the Actions, the new commits of the HACS
and hassfest actions, which follow a branch instead of releases, and the images
current, also the Playwright and Mermaid images that the scripts under `tests/e2e/`
and `scripts/` start, and the digest of the dev container's image. Only the digest of
the mermaid-cli of `scripts/render_diagrams.sh` moves: a newer version would draw the
diagrams in another look ([Diagrams](#diagrams)). It waits seven days
after a release before it proposes a new version; security updates come at once.
Playwright comes at once as well, its Python package together with its image: Microsoft's
registry gives the image no date, so Renovate can't hold it a week, and the browsers of
the image fit only the package of the same release.
Dependabot keeps the dev container's Features. The pngquant packages of
`tests/e2e/pngquant.sh` are updated by hand. Two checks deliberately run moving
images: HACS validation and hassfest always apply the rules that HACS and Home
Assistant use for new submissions today, and the nightly beta run uses the beta tag.

`main` only takes pull requests that are up to date with it, and auto-merge doesn't
update a branch by itself. So after every change of `main`, the branch bot
(`update-branches.yml`) brings each pull request that waits for auto-merge up to date,
as the release app, so that its checks run again and it merges once they pass.

### When the end-to-end tests run

The end-to-end tests take about five minutes with their jobs side by side, longer
than most other checks, and most pull requests change nothing they test. So the **Docker E2E** workflow
(`e2e.yml`) first asks the API which files a pull request changes, in the job
*changes*, without a checkout and without an action of a third party. It runs the
test jobs only when one of the files is something the tests run or mount:

| Path | Why the tests use it |
| --- | --- |
| `custom_components/` | the integration, mounted into Home Assistant |
| `blueprints/` | the blueprints, which the scenario and the demo use |
| `tests/e2e/` | the scenario, the demo, the browser test and the simulated Board Manager |
| `tests/fixtures/board_manager/` | the [recorded answers](#recorded-board-manager-answers) that the simulated Board Manager answers like |
| `package.json`, `package-lock.json` | axe-core of the accessibility check |
| `.github/workflows/e2e.yml` | the workflow itself |

The job *live demo* decides on its own, so a pull request that changes only the
[live demo of the website](#live-demo-of-the-website), such as one of the screenshot
bot with a new recording, starts that one job and none of Home Assistant:

| Path | Why the live demo uses it |
| --- | --- |
| `custom_components/homedarts/frontend/` | the cards that it plays |
| `docs/demo/`, `docs/branding/`, `scripts/mkdocs_hooks.py` | the page, its recording and what the website gives it |
| `docs/playground/`, `docs/skins/` | the [playground for skins](#playground-for-skins), which it opens too, and the skins to begin with |
| `tests/e2e/live_demo.py`, `tests/e2e/live_demo.sh`, `tests/e2e/diagnose.sh`, `tests/e2e/requirements-browser.txt` | its browser test, and how it pulls the image of the browser |
| `.github/workflows/e2e.yml` | the workflow itself |

A renamed file counts by its old name too. When the API fails, or a pull request
changes more files than the API lists (3000), the tests run.

A push to `main` repeats no test that just passed. `main` takes only a pull request that
is up to date with it, so the commit of the merge has the same tree of files, byte for
byte, as the head that the pull request tested. *changes* compares the two trees and
reads the check `e2e` of that head: once it passed, the push runs no test, neither those
that passed there nor those that the pull request skipped, because it changes nothing that
they use. A change from outside the table that still breaks a test shows in the night.
Every other push, such as one without a pull request, and
one for which the API doesn't answer, tests everything, and so do every night and every
manual run. Every night they
also run against the beta of
Home Assistant, and fail on each of its warnings that the integration uses what its
next release stops ([Home Assistant's warnings about the integration](#home-assistants-warnings-about-the-integration)).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/e2e-gate-dark.png">
  <img src="images/en/e2e-gate-light.png" alt="When the end-to-end tests run: a push to main runs no test when the check e2e passed for the very same files in its pull request; every other push, the nightly run and a manual run always run the test jobs. For a pull request, the job changes asks the API for its files; when the tests use one of them, or the files are unknown, the test jobs run, otherwise they are skipped in seconds. The required check e2e passes when every test job passed or none had to run, and fails when a job failed or was cancelled." width="560">
</picture>

`main` requires one check of the end-to-end tests, `e2e`, from the job *gate*. A
matrix that a condition skips reports none of its job names, and a skipped job counts
as passed, so the gate runs whatever became of the jobs and decides itself: it passes
when every test job passed, or when *changes* found nothing for them to test, and fails
when a test job failed, ran out of its time or was skipped although it had to run. Only
a run that a newer push cancelled ends without it: GitHub lists `e2e` as cancelled then,
which is no pass, and the run of the new commit starts at once. A pull request that
changes only the documentation or other workflows gets `e2e` about a minute after
the push. As the check doesn't carry the names of the test jobs, a new oldest
Home Assistant changes no required check. When a test job fails and the flaky-test
bot runs it again, the gate runs again with it.

The test jobs run side by side. The job *scenario* runs `tests/e2e/scenarios.sh`: the
scenario on Board Manager 1, 2 and 2.1 and on Home Assistant 2026.8.0, all four at once
on one runner. A scenario mostly waits for the timers of the integration, such as those
of a lost connection, so four take little longer than one, while a runner for each
spent most of its minutes on its images. Each line of its log begins with its setup, such
as `[Board Manager 2.1]`, and the last lines name the setups that failed, each with the
command that runs it alone. Four *browser* jobs run the browser test, two for the current
and two for the oldest supported Home Assistant. Each browser job pulls the images of
Home Assistant and Playwright at once. The first runs two workers, `BROWSER_SHARD=1/2`
with `BROWSER_WORKERS=2`, the cards, games and forms beside the steady heights; the
second runs `BROWSER_SHARD=2/2`, the [groups](#the-browser-test-in-shards) 3 and 4 one
after the other. No other browser runs beside Safari: twice, its WebKit failed to load
the scripts of Home Assistant itself while a second browser beside it opened the nine
screens of *every screen size* at once on the four cores of a runner.
`tests/test_e2e_shards.py` fails when the job with Safari runs a second worker. A step
that fails fails only its job, and the flaky-test bot runs only that job and the gate
again. The job names the shard and the step that failed in an annotation and in its
summary, with the command that runs the step alone, such as
`BROWSER_STEPS='steady heights' bash tests/e2e/browser.sh`. The nightly beta job runs
the scenario and then every group of steps, one after another on one demo instance, for
the same reason.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/e2e-shards-dark.png">
  <img src="images/en/e2e-shards-light.png" alt="The end-to-end tests side by side: once the job changes finds something to test, five test jobs start at the same time. One runs the scenario on four setups at once, for Board Manager 1, 2 and 2.1 and for Home Assistant 2026.8.0. Four run the browser test, two for the current and two for the oldest supported Home Assistant. The first runner of a version runs two workers, each on a demo instance of its own: the cards, games and forms beside the steady heights. The second runs the tablet, every screen size, Firefox, the dartboard without Autodarts, the touch screens, Safari and accessibility one after another, so that Safari's WebKit shares its CPU with no other browser. The required check e2e waits for all of them." width="640">
</picture>

`tests/test_consistency.py` fails when a compose file mounts, or the browser test
reads, a file of the repository that is missing from the table above, and when the
oldest Home Assistant of `e2e.yml`, `OLDEST_HOME_ASSISTANT` of the scenario and the
browser jobs, differs from that of `hacs.json`.
`tests/test_e2e_workflow.py` runs the steps of *changes* and of the gate in bash,
with a stand-in for `gh`.

### When a check of this project fails

A check that fails explains itself, also to a contributor from a fork: the [PR coach](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/CONTRIBUTING.md#when-a-check-fails) of the blueprint says what it found, why that matters and how to fix it, with the commands to run. It takes the checks of the blueprint from `.github/checks.toml`, and those of this project alone from `.github/checks.project.toml`. When a job of the end-to-end tests, of the visual check or of the release type fails, its last step, *Explain the failure*, writes the explanation into the summary of the job and as its annotation. After the checks, the coach shows it in its one comment on the pull request; the comment follows the visual check and the release type as well, because the answer `test_workflows` of `.copier-answers.yml` names them.

| Check | What its explanation names | How it is fixed |
| --- | --- | --- |
| *e2e*, which `main` requires | the test job that had to run and didn't pass | by the job that failed |
| *release type*, which `main` requires | the types that fit the files of a pull request whose title makes a release without a change of the package | by a person, with a new title, which runs the check again |
| *scenario* | the setup that failed, and `tests/e2e/run.sh` with its Board Manager and Home Assistant | by a person |
| *browser (…)* | `tests/e2e/browser.sh` with the `BROWSER_SHARD` of the job, and `BROWSER_STEPS` for one step | by a person |
| *live demo* | `tests/e2e/live_demo.sh`, and `scripts/record_demo.py` for a recording that no longer fits | by a person |
| *e2e (Home Assistant beta)*, at night | the scenario and the browser test with the beta image | by a person |
| *render (…)* and *compare (…)* of the visual check | `tests/e2e/visual.sh` for the group and the language | by a person; an image that only looks different is no failure, the screenshot bot renders it after the merge |
| the step *Checks of this project* of `scripts/check.sh` | the license, ESLint and the tests of the cards and of the translation bot with Node | by the fix bot, as far as a command can |
| the step *Tests, with every line and branch covered* of `scripts/check.sh` | the test that failed and the lines without a test, and `scripts/pin_assist.py` for Assist's packages after a new Home Assistant | Assist's packages by the fix bot, the rest by a person |

What a command can fix, the fix bot fixes. When the check *check (home-assistant)* fails, it runs the commands of `autofix` of every step of `scripts/check.sh`; the step *Checks of this project* names ESLint's fixes of the cards, `python scripts/sync_translations.py` and `python scripts/ship_blueprints.py`, and the step of the tests names `python scripts/pin_assist.py`, which pins Assist's packages as a new Home Assistant of the test plugin does and compiles `requirements-test.txt` again, so the pull request of Renovate for a new test base fixes itself ([continuous integration](#continuous-integration)). The sync of the translations copies `strings.json` to `translations/en.json`, puts the texts of every other language in the order of `strings.json`, without those that it no longer has, and copies the texts `picker_*` of the cards to the table of `homedarts-strategy.js`; a text that a language misses stays for a person: write it in the language, or ask in the pull request for a maintainer or a native speaker to add it before the merge ([translations](#translations)). After the checks, the bot commits the files that changed onto the branch of the pull request, or suggests them at their lines on a pull request from a fork, and `python3 .github/blueprint.py fix run` makes the same fixes on your machine.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/check-coach-dark.png">
  <img src="images/en/check-coach-light.png" alt="How a check of this project explains and fixes itself: A job of the end-to-end tests or of the visual check fails. Its last step, Explain the failure, takes what failed, why it matters and how to fix it from .github/checks.project.toml, and writes it into the summary of the job and as its annotation. After the checks, the PR coach shows it in its one comment on the pull request, also on one from a fork. When the CI fails, the fix bot runs the commands that fix what a command can fix, ESLint, the sync of the translations and the shipped blueprints, and commits their fixes onto the branch of the pull request, or suggests them at their lines on a fork. A person fixes the rest with the commands of the explanation, and the checks run again." width="560">
</picture>

A new job of the end-to-end tests or of the visual check comes with its explanation in `.github/checks.project.toml` and its step *Explain the failure*. `tests/test_pr_coach.py` fails for a job without them, for an explanation without `autofix`, which names the commands of the fix bot or the reason why no command can fix the check, and for a required check without an explanation.

### Network of the jobs

Every job begins with [Harden-Runner](https://github.com/step-security/harden-runner).
In the project's own workflows, the end-to-end tests, the visual check and its comment,
the release type, the translation bot and *Same images*, it blocks every host that the steps of the
job don't need (`egress-policy: block`), so that a compromised action, package or test
can't send a token or data anywhere else. A job that starts no container also runs
without sudo and Docker, so that no step can lift the block. Harden-Runner allows
GitHub's own services of Actions itself, such as the storage of artifacts and caches.

| Jobs | Hosts | What for |
| --- | --- | --- |
| translation bot | `api.github.com`, `github.com` | It may write issues, so it reaches GitHub alone. |
| comment of the visual check | `api.github.com` | It reads the reports of the check and writes the comment, nothing else. |
| *changes* of the end-to-end tests | `api.github.com` | the files of the pull request |
| *release type* | `api.github.com`, `github.com` | the title and the files of the pull request, and a checkout of `scripts/release_type.py` and of `.github/` for the explanations of the [PR coach](#when-a-check-of-this-project-fails) |
| *scenario* | `github.com`, `ghcr.io`, `pkg-containers.githubusercontent.com` | the code and the Home Assistant image |
| *browser* and the nightly beta | the same, `mcr.microsoft.com`, `*.data.mcr.microsoft.com`, `registry.npmjs.org`, `pypi.org`, `files.pythonhosted.org` | the Playwright image, axe-core and the Python packages of the browser test |
| *render* of the visual check | as *browser* without npm, and `launchpad.net`, `launchpadlibrarian.net`, `brands.home-assistant.io`, `api.github.com` | pngquant, the icons of Home Assistant's other integrations, which the images show, and the [images of an earlier run](#images-rendered-once) with the same key |
| *render twice* of [*Same images*](#the-same-images-in-every-run) | as *render* without `api.github.com` | It looks for no earlier run: the point is to render anew. |
| *compare* | `api.github.com`, `github.com`, `pypi.org`, `files.pythonhosted.org` | Pillow for the comparison, and the [images of `main`](#images-rendered-once) |
| *live demo* of the end-to-end tests | `github.com`, `mcr.microsoft.com`, `*.data.mcr.microsoft.com`, `pypi.org`, `files.pythonhosted.org` | the Playwright image and the Python packages of the browser test |
| the gate *e2e* | `github.com` | It reads the results of the other jobs, and after a failure it checks out `.github/` for the explanations of the [PR coach](#when-a-check-of-this-project-fails). |

The screenshot bot of the blueprint (`screenshot-bot.yml`) keeps to the rules of the blueprint: its jobs *render* block every host but those of their own steps and those that `.github/screenshots.toml` names, the registries of Home Assistant and Playwright, Launchpad and `brands.home-assistant.io`, and its job with the release app reaches GitHub alone, without sudo and Docker ([screenshot bot](#screenshot-bot)).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/job-network-dark.png">
  <img src="images/en/job-network-light.png" alt="Which hosts the jobs reach: Harden-Runner, the first step of every job of the project's own workflows, lets a job reach only the hosts it lists. The bots that may write, the translation bot, the pull request of the screenshot bot and the comment of the visual check, reach GitHub alone and run without sudo and Docker. The end-to-end tests and the images reach the code, the images of Home Assistant and Playwright and their packages. The Home Assistant they start has no Radio Browser and calls nothing on the internet, apart from the icons that the images show. Every other host is blocked, and the log of the job's last step names it." width="640">
</picture>

The Home Assistant of the tests calls nothing on the internet itself. Its onboarding
sets up Radio Browser, which looks up radio stations on the internet as soon as it
starts, before a test could remove it. So `tests/e2e/offline/radio_browser` takes its
place as a custom integration in the container, and its config flow turns the offer
down; the scenario checks that no entry of Radio Browser exists. A second stand-in,
`tests/e2e/offline/stand_in_voice`, is an engine that speaks: every sentence is a tone
between two silences, so the browser test records a voice pack and measures the pauses
and the loudness of a call. It has the names of Piper's voices with moods, and takes a
speaker as Piper does. A third one, `tests/e2e/offline/elevenlabs`, takes the place of
Home Assistant's integration for ElevenLabs. Its client is the real one, which Home Assistant
installs, so a change of it fails the browser test, but what it sends never leaves the
container. It has a small library and invents three voices, each of them a tone. A fourth one,
`tests/e2e/offline/stand_in_speaker`, is a media player that fetches a sound and writes down when it
got it and how long it is, so the test sees what comes from a speaker. Only the demo of the
images loads the icons of the built-in integrations that the integrations page shows,
through Home Assistant's own proxy from its CDN.

Without sudo and Docker, Harden-Runner removes Docker with `apt-get` in the background
while the first steps of the job run. A job that ends before `apt-get` does, such as
*changes* of the end-to-end tests after ten seconds, leaves it behind, and the runner
then hangs in *Cleaning up orphan processes* until the timeout of the job
([#463](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/463)).
So the last step of each of these jobs, before the explanation of the PR coach after a
failure, is *Wait until Harden-Runner has removed Docker*, which runs after a failure
too: it waits until neither `apt-get` nor `dpkg` runs, for two minutes at most, which
costs a job that runs longer nothing.

GitHub is trying out a DNS resolver and an outbound proxy of its own on some of its
runners, so far those in the Azure region `westus2`. There, a drop-in of
`systemd-resolved`, `90-egress-proxy.conf`, empties the list of its DNS servers, and
`/etc/resolv.conf` names `127.0.0.100`, so the lookups of a job pass Harden-Runner by. It
never learns the addresses that they return and drops the connections to them: a step
fails within milliseconds on a host that its job allows, with `Couldn't connect to server`
or `connection refused`, and the runner, whose own hosts are dropped the same way, hangs
after *Complete job* until GitHub cancels the job at its timeout. At least 33 of the 46
jobs that [#463](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/463) lists went this way, every one of them
in `westus2`. Harden-Runner takes the experiment away itself since v2.22.3, when one
request for its feature flags answers within 3 seconds
([its issue](https://github.com/step-security/harden-runner/issues/708)), and since
v2.22.4 also when that request fails. On v2.22.3, the job *changes* of the E2E, which has
no sudo, still hung so when StepSecurity's API answered with `429 Too Many Requests`
([#586](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/586)). So `tests/test_workflow_network.py` keeps every job of these
workflows at v2.22.4 or a later release. Every job with sudo also does it itself in its
next step, *Let Harden-Runner see the DNS lookups*, and does nothing on any other runner;
a job without sudo can't, and relies on Harden-Runner alone. Once GitHub has ended the
experiment, or the jobs have run a month on v2.22.4 without such a hang, this step goes
again.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/harden-runner-dns-dark.png">
  <img src="images/en/harden-runner-dns-light.png" alt="Why Harden-Runner has to see the DNS lookups of a job: A step or the runner looks up a host. When Harden-Runner answers, it notes the address of an allowed host and the connection passes. On a runner with GitHub's DNS experiment, so far in the region westus2, another resolver answers. Harden-Runner never sees the address and drops the connection, so the step fails and the runner hangs until the timeout of the job. Harden-Runner since v2.22.4, also when its feature flags don't come, and the step after it in every job with sudo take the experiment away." width="560">
</picture>

Harden-Runner goes on without its agent when it can't download it, as in GitHub's outage
of 8 November 2026, which answered the download with `504`, or when the agent doesn't
start: its step still passes, and a job that blocks would reach every host, with its
token and the code of a pull request. So every job, right after Harden-Runner and the
step that lets it see the lookups, runs *Make sure that Harden-Runner blocks*: it waits
up to half a minute for the status of the agent, and goes on only when the agent is
there, says `Initialized` and runs as the service `agent`. Otherwise it stops the job
with the annotation *Harden-Runner doesn't block*, which names the reason. The steps
that run after a failure, such as the explanation of the PR coach and the artifacts of
a failed run, don't run then either, since they would run without the block; only the
wait for the removal of Docker does, which needs no host. Such a stop is no problem of
the change: the flaky-test bot runs the failed jobs of the end-to-end tests and the
visual check once more by itself, and every other job runs again from the tab Actions.
The step is the one of the jobs of the blueprint's workflows
([its decision 0134](https://github.com/Dennis-Otto/repo-blueprint/blob/main/docs/decisions/0134-a-job-stops-when-harden-runner-doesnt-block.md)),
and `tests/test_workflow_network.py` makes sure that every job here runs the same copy
of its script.

Harden-Runner lets through only the addresses of the lookups that it saw. One that the
runner asked for past it, before its firewall stood or while the experiment was still on,
stays in the cache of `systemd-resolved` for up to a minute, and a step that gets it fails
on a host that its job allows ([#488](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/488)).
So every job, before any step that could need a host, runs *Wait until Harden-Runner lets
the hosts through*: it asks each host of the job with `curl --head` every 3 seconds, for
two minutes at most. Its `HOSTS` are those of `allowed-endpoints`, and
`tests/test_workflow_network.py` keeps them equal; a wildcard names no host to ask. Only
`launchpad.net` is left out: it often doesn't answer a try within its 3 seconds for minutes,
while Harden-Runner lets it through and logs no drop, and only the container of the images
needs it, for pngquant, about two minutes into the job, after that minute. After two minutes the step warns and goes
on, because a host that doesn't answer may be one that this run doesn't need, and a step
that does need it fails with its own message. It sends only the question, no token. A job
that hangs at its end can't be helped from inside, so the timeout of the job and the
flaky-test bot stay the last resort, and the time limits stay as they are: the wait
takes a moment when nothing is wrong. The jobs of the blueprint's workflows wait the same way, and the render jobs of its screenshot bot leave `launchpad.net` out as well, by `skip_wait` of `.github/screenshots.toml`.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/job-behind-harden-runner-dark.png">
  <img src="images/en/job-behind-harden-runner-light.png" alt="The steps of a job behind Harden-Runner: Harden-Runner blocks every host that the job doesn't list. A job that starts containers keeps sudo, and takes GitHub's DNS experiment away. Every job then makes sure that the agent of Harden-Runner blocks, and stops when it doesn't, so that it can run again. It asks its hosts every 3 seconds, for two minutes at most, until Harden-Runner lets them through, and runs its steps. A job without sudo and Docker ends only after Harden-Runner has removed Docker, also after a failure." width="560">
</picture>

A host that a job doesn't list fails its step with an error such as a failed DNS lookup
or a refused connection. The host itself appears as `domain not allowed: <host>` in the
log of the job's last step, *Post Block every host that the job doesn't need*, and on
the page of StepSecurity's insights that Harden-Runner links in its first step. A new host goes into `allowed-endpoints` of the job together with the step
that needs it, with a comment that says why, and into `tests/test_workflow_network.py`.
That test fails for a job of these workflows that it doesn't know, a host that a job
doesn't need, a job back in audit mode, a job without containers that keeps sudo, a job
without sudo and Docker that doesn't wait for their removal, a job with sudo that doesn't
let Harden-Runner see its lookups, a job that doesn't stop when Harden-Runner doesn't block
or whose steps after a failure run without the block, a job that doesn't wait for its
hosts or waits for others than it allows, a release of Harden-Runner before v2.22.4, and
a job that may write and reaches more than GitHub. Harden-Runner filters the addresses of
the runner and of Docker's default network; the containers of the Compose networks get
their addresses from its DNS, which resolves only the hosts of the job. The
workflows that the blueprint keeps follow its own rules.

### Mutation tests

Tests can run a line without checking what it does. Every week the **Mutation**
workflow (`mutation.yml`, which the blueprint keeps) finds such lines:
[mutmut](https://github.com/boxed/mutmut) changes the code in thousands of small ways,
the mutants, such as `<=` for `<` or another number, and runs against each mutant the
tests that call the function it changed. A test that fails kills the mutant; a mutant
that every test lets through survives and points to a line that the tests run but
don't check. The summary of the run shows the score, the share of the mutants that a
test killed, and the surviving mutants; a low score fails nothing. The workflow also
runs on demand from the Actions tab.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/mutation-tests-dark.png">
  <img src="images/en/mutation-tests-light.png" alt="How the mutation tests run: every week and on demand, mutmut copies the repository to mutants/ and changes the game rules in thousands of small ways. It runs every test once and records which functions each test calls; the tests marked mutation_unsafe are skipped, because they read the code as text or ask Git. The tests of the mutants must then pass without any mutant. Each mutant runs the tests that call its function, in a process forked from the first run, and every test starts with the caches of the integration empty. A mutant that makes a test fail is killed; one that every test lets through survives." width="560">
</picture>

`[tool.mutmut]` in `pyproject.toml` decides what changes. `only_mutate` lists eight
modules of the game rules: the board, the checkouts, the scores of the darts, the doubles, the
positions, Cricket, the bot and the party games. Most tests check them directly, and
the run reaches their about 4,800 mutants in two parts, in under three hours. The X01
practice game, the training games and the tournaments would more than double them. The
[Mutation run of 13 October 2026](https://github.com/Dennis-Otto/homedarts-for-autodarts/actions/runs/38461492820)
had 2,804 mutants and took 1 h 51 min: it killed 2,503, let 294 survive and stopped 7
at the time limit, a score of 89 %. Most of the survivors are in the party games, the
bot and the positions.

Before the first mutant, mutmut runs every test once to record the functions that it
calls, and the tests of the mutants once more without any mutant. Both runs share the
four cores of a runner (`pytest_add_cli_args_stats_run` and
`pytest_add_cli_args_clean_run`), since one process took longer than the 25 minutes that
a pull request has for the first one. All tests run: a selection of those that import the
modules would leave out tests that reach them another way.

Four rules keep the tests right under mutmut, and `tests/test_mutation.py` checks
each of them:

- **The copy.** mutmut runs the tests in its copy of the repository, `mutants/`, with
  the changed code, the files and folders of `also_copy` and without Git. A test that
  reads the code as text, such as the check that every message is raised, or asks
  Git fails there whatever the mutant. It gets `@pytest.mark.mutation_unsafe`, and
  `tests/conftest.py` skips it whenever mutmut has set `MUTANT_UNDER_TEST`.
  `also_copy` lists every file and folder at the top of the repository that Git
  tracks, apart from the integration, and the files and folders that coming
  blueprint updates add, because mutmut skips a path that doesn't exist. When a new
  one is missing, a test fails and names the entries to add.
- **The caches.** mutmut first runs every test once to record the functions that it
  calls, then runs the tests of each mutant in a process forked from that first run.
  A result that a functools cache kept there comes from the code without the mutant
  and hides it, and a test that finds its result in the cache isn't recorded. So the
  fixture `fresh_caches` empties the caches of the integration, such as those of
  `checkout.py`, before every test; it costs no time that shows.
- **The decorators.** mutmut leaves a decorated function unchanged, apart from
  static and class methods. So a functools cache wraps its function instead of
  decorating it, `checkout = lru_cache(maxsize=8192)(_uncached_checkout)`, and a test
  fails when a module of `only_mutate` decorates a function with anything other than
  those, `property` or `abstractmethod`. The properties stay unchanged.
- **The parameters.** mutmut runs every test several times in its first process, to
  record the functions that it calls and then without any mutant, and forks the
  process of each mutant from it, so a parameter that one run changed reaches every
  later run, as it does when an IDE runs a failed test again. A test that changes its
  `parametrize` values fails at once; change a copy instead (`setup = dict(setup)`).

To run them yourself on Linux or macOS (mutmut forks, so on Windows in WSL or Docker):

```sh
.venv/bin/pip install --require-hashes --no-deps -r .github/mutation-requirements.txt
.venv/bin/mutmut run "custom_components.homedarts.checkout*"
.venv/bin/mutmut results
.venv/bin/mutmut show <name of a mutant>
```

Under mutmut the property tests draw the same examples as in CI, so a mutant is
killed or survives the same way on every machine, and stop at the first example that
fails: a killed mutant needs no smaller one, and looking for it could take longer than
the time limit of the mutant, which would then count as no result. Every test gets ten
times its time limit: each call of a changed function passes a trampoline of mutmut,
which makes the slowest tests several times slower, and mutmut stops a mutant that
hangs by a limit of its own. mutmut keeps its copy and its results in `mutants/`;
delete the folder when you are done.

The code that brings the games back after a restart has property tests of its own:
each party game, the bull-off, the dart positions and the double rates play random
darts, are stored as JSON at a random point and restored, into a new game and into
one that has played other darts, and then play on with the same darts as the
original, with the same state, details and results. Tests with stored values that
are wrong, too old or cut short check that a field the restore cannot trust keeps
what the game held, which after a restart is its default.

## Issue assistant

The [issue assistant](https://github.com/Dennis-Otto/issue-assistant), a GitHub Action of its own, looks after the issues; the maintainer still reads every issue and has the last word.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/issue-lifecycle-dark.png">
  <img src="images/en/issue-lifecycle-light.png" alt="Life of an issue: the form sets the kind, the area and needs-triage; an AI engine posts a first analysis. Missing information marks it needs-info: an answer hands it to the maintainer, after 15 days a reminder follows, after 30 days it closes and an answer reopens it. A sure duplicate gets a notice and closes after 3 days unless someone comments or reacts with a thumbs down. A merged fix marks it fixed-in-next-release; the release closes it with a link, and a comment that it's still broken reopens it." width="640">
</picture>

- **New issues** get the area label from the *Area* field of the bug report and a first analysis by an AI that only reads: a summary, the likely cause with links to the code and the documentation, what to try, the information still missing, and related issues and discussions, in the reporter's language. It chooses the kind, areas and topics from `.github/labels.toml`, with its reason on each label, and may correct the kind while an issue has `needs-triage`.
- **Questions** of the assistant, or a comment of the maintainer that asks the reporter something, mark an issue `needs-info`. An answer, by a comment or an edit, ends the wait, and the assistant follows up on its own questions. After 15 days the reporter gets a reminder, after 30 days the issue closes as not planned, and an answer reopens it.
- **A sure duplicate** of an older, open issue gets a notice and closes, linked to the original, 3 days later unless someone comments or the reporter or maintainer reacts with 👎; a less sure candidate becomes a suggestion in GitHub's panel (`has:suggestions`).
- **A fix** names its issue in the pull request with `Fixes #123`. When the pull request is merged, the issue gets `fixed-in-next-release` and a comment, and stays open: users only get the fix with a release. The first published release that contains it closes the issue as completed, with a link to the release; drafts and pre-releases don't count. The label also works by hand, for a fix without a pull request. If the reporter writes within 30 days that the problem persists, the AI reads the comment and the issue reopens. *Auto-close issues with merged linked pull requests* is off in the repository settings, so that GitHub doesn't close the issue at the merge.
- **Labels** are code: the Labels workflow creates and updates them from `.github/labels.toml` when it changes on `main`.

The four workflows `issue-assistant.yml`, `issue-lifecycle.yml`, `labels.yml` and `findings.yml` are copies of the action's templates, pinned to a release; Renovate proposes new releases, and its routine updates merge on their own. The AI's secret `CLAUDE_CODE_OAUTH_TOKEN` belongs to the environment `issue-assistant`, which only `main` may use. The action's [README](https://github.com/Dennis-Otto/issue-assistant#security) describes the security design: the AI runs with read-only tools and token on the egress-firewall runner, and only checked code writes to GitHub.

What is set here:

| File | Contents |
| --- | --- |
| `.github/issue-assistant/project.md` | What the AI reads about the project before every task: where code, documentation and changelog are, and what matters in a bug report |
| `.github/issue-assistant/config.toml` | The engine (Claude), the hosts links may lead to, the *Area* field of the bug report, and the files that tell reporters which AI reads their issue (`SUPPORT.md` and `docs/troubleshooting.de.md`) |
| `.github/labels.toml` | Every label: the kinds, with `ask = false` for feature requests and tester feedback, the areas with the options of the *Area* field, and the lifecycle labels |
| `.github/findings.toml` | The findings of code scanning that the repository accepts, each with its reason: Scorecard's *Code-Review*, *Branch-Protection* and *Maintained*, which one maintainer of a young repository can't change |

The **Findings** workflow dismisses the accepted findings of code scanning (CodeQL and OpenSSF Scorecard) with their reason and fails while any other finding is open. It names an open finding only by the number and link of its alert, which only maintainers can open, so nothing about a possible vulnerability reaches a public log or issue. A finding is fixed, or accepted in `.github/findings.toml` through a pull request.

The job *issue-assistant* of the **Lint** workflow runs the action's `check`: it fails when a workflow differs from the template of its release, a label or an option of the *Area* field doesn't fit, or the notice to reporters doesn't name the engine. The repository variable `ISSUE_ASSISTANT_AI` set to `off` switches the AI off; labels and the lifecycle keep working.

*Actions → Issue assistant → Run workflow* analyzes an issue again, or runs a follow-up, the check of the maintainer's comment or the check of a comment after the release. The run starts as a dry run: its summary shows the comment and labels it would post. To try a change of `project.md` or the action's prompts locally, see the action's [README](https://github.com/Dennis-Otto/issue-assistant#try-a-prompt-locally).

## Texts of the cards

The texts of the cards are one module per language in `custom_components/homedarts/frontend/text/`, `export default` followed by JSON, so that a translator edits one small file and every tool reads it alike: the consistency tests, the browser test and the [translation bot](#translation-bot) drop the lines of comments and read the rest as JSON. `texts.js` imports each file and puts them together in `TEXT`; `tests/test_consistency.py` checks the files, their imports and their keys ([decision 0019](decisions/0019-card-texts-per-language.md)). The small module of every page imports none of them, so it has a copy of the texts `picker_*` for the pickers: `python scripts/sync_translations.py` writes it, and `tests/test_sync_translations.py` fails when the two differ.

## One file for the browser

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/card-files-dark.png">
  <img src="images/en/card-files-light.png" alt="How a browser gets the cards and their texts: at every start, the integration joins the files of the cards and the texts of each language into one, homedarts-card.js, and digests them. Version and digest name a folder such as /homedarts/2.8.2-0123abcd/, from which every page loads homedarts-strategy.js, and the first card on a page homedarts-card.js, with every card and every text in it. The browser keeps both files of the folder for a month. A release, or a text changed in one language, gives a new folder for both, so no browser mixes files of two versions." width="560">
</picture>

In the repository the cards are many files, but a browser gets them as one. Home Assistant answers a browser six requests at a time, so a page that asked for each file would show its first card later, by half a second from outside the home. So the integration joins the files when it starts (`card_bundle.py`, [decision 0977](decisions/0977-the-cards-are-many-files-and-one-download.md)): each file once, after those it takes something from, without its imports, its exports and the lines that are comments, which would be a fifth of the download, and otherwise line by line as it is in the repository. So a line that begins with `//` or `/*` has to be a comment, of the code or of the styles, which `tests/frontend/card-comments.test.mjs` checks with a parser. It serves the result as `/homedarts/<version>-<digest>/homedarts-card.js`, compressed, and hands the small module beside it to every page (`card.py`), which imports the card module from the same folder. A change of any file, also of one text, moves both to new addresses, so no browser keeps an old text or half a card of another version. There is still no build step: change a file, start Home Assistant anew and load the page. In the developer tools of the browser, a line such as `// scoreboard-card.js` in the card module names the file that begins there. The [live demo](#live-demo-of-the-website) plays the files as they are, one by one. The folder of a version that has gone and the addresses without a version serve today's files, which browsers ask for again on every load.

## How a page gets the cards

Home Assistant loads the module of an integration on every page and on every start of its app, for every user. So the only one it gets is `homedarts-strategy.js`, less than 20 KB ([decision 0028](decisions/0028-the-cards-load-on-first-use.md)): a stand-in for each card and for the strategy, and the entries of the card picker and of the "Add dashboard" dialog.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/card-loading-dark.png">
  <img src="images/en/card-loading-light.png" alt="How a page gets the cards: every page loads homedarts-strategy.js, with a stand-in for each card and for the strategy and the entries of the pickers. A page where nothing asks for a card ends there, with less than 20 KB. The settings, the state or the place on the page of a card, its form, its stub in the card picker or the automatic dashboard import homedarts-card.js with its texts; a failed load is tried again with the next update of Home Assistant. Then each stand-in becomes its card, as the same element, and gets what it kept. Every further element of its type is a card at once." width="560">
</picture>

A stand-in keeps the settings, the state and whatever else Home Assistant sets on it, and answers `getCardSize` and `getGridOptions` with what its card answers for the default settings; `tests/frontend/strategy-loader.test.mjs` compares them. When the module is there, the element takes the prototype of its card and the constructors of the card run on it, through a base class that returns the element instead of making one. So Home Assistant keeps its reference to the element, and nothing about the card is different from then on. Only the browser goes on calling `connectedCallback` and `disconnectedCallback` of the stand-in, which it read when the element was defined; they hand on to the card. Settings that `setConfig` of the card refuses make the stand-in ask Home Assistant to build it anew with `ll-rebuild`, which shows the error on the dashboard as for any card.

`homedarts-card.js` still registers everything when it is alone on a page, as in the demo of the website. Next to the stand-ins, it leaves what is there and only adds the editor of the strategy.

## Translations

The integration speaks English, German, Dutch, French, Spanish and Polish. Its texts live in two places:

- `custom_components/homedarts/strings.json` with the English source, copied unchanged to `translations/en.json`, and one file per language in `translations/` with the same keys in the same order;
- the texts of the dashboard cards, one file per language in `custom_components/homedarts/frontend/text/`: `en.js` with the English source and one file per language with the same keys in the same order. Each file is `export default` followed by JSON, one text per line such as `"visit": "Current visit",`, with a comma after every text but the last; comments stand on lines of their own. `texts.js` imports every file, and `TEXT` puts them together.

`tests/test_consistency.py` keeps every language complete. It fails when a translation file or a file of card texts misses a key, has one too many, loses a placeholder such as `{name}`, uses the wrong form of address, or when a translation file has no file of card texts or the other way round. It names the line of a slip in a file of card texts, such as a comma after the last text. It also fails for a card text that no card reads, by its key or by a family of keys such as `party_${game}`, because the translation bot would still ask volunteers to translate it. So a pull request that adds a text adds it to every language, and one that removes a text, or the last code that shows it, removes it everywhere. If you do not speak a language, ask in the pull request; a maintainer or a native speaker adds the missing texts before the merge. The texts `picker_*` have a copy in `homedarts-strategy.js`, the small module of every page, which `python3 scripts/sync_translations.py` writes.

When an English text changes, change its translations in the same pull request. If you can't, the [translation bot](#translation-bot) opens an issue for each language with outdated or missing texts and asks native speakers for them. A translation that stays right after an English change is marked with a line such as `Translations-checked: de fr status_ready` in the description of the pull request: the languages first, then the keys, or no keys for every text of the languages.

A new language needs its translation file, its file of card texts with its import and its entry in `TEXT` of `texts.js`, its code in `LANGUAGES` of `const.py`, its words for the calendar in `journal.py`, its month names and date format for the highlight gallery in `media_source.py`, its decimal mark for the weekly report in `DECIMAL_MARKS` of `calls.py`, the default sentences of the three voice blueprints with their examples in `tests/test_voice_blueprints.py` and the guide, the answers of *Ask Assist about your darts* in its `answers`, and a line in the documentation's [language section](README.md#languages). `tests/test_consistency.py` and `tests/test_voice_blueprints.py` fail until each of these lists, except the line of the documentation, names the languages of the translation files, so a new language can't stay English in one place unnoticed. The card picks a language by Home Assistant's language code, so `es` also serves `es-419`. The settings of the blueprints stay English because Home Assistant does not translate blueprints. What the callers and the weekly report say comes from the integration instead: the board events carry it in `call`, `title` and `summary`, rendered by `calls.py` from the `caller_*`, `report_*`, `voice_*` and `voice_pack_*` messages, so a translation of these messages is what they say. English words that an engine of the language reads wrong, such as "Game shot" in German, get a spelling for it in `spelling.py`, while the screen keeps the word: compare the phonemes with `espeak-ng -v de --ipa -q "Gehm schott"` and with those of the English word (`-v en-gb`), as Piper speaks by the rules of espeak-ng, and choose a spelling that reads right in a voice of a cloud, too. A changed spelling is recorded anew in the voice packs of the users by itself. What one voice alone says badly, such as the "40" of *ljspeech*, stands in `VOICES` of the same file, by the whole call as the engine gets it. Add only what you have measured, as a single take tells nothing: have the voice say the call at least twelve times in each spelling, and let a recognizer listen that knows nothing but the numbers from 0 to 180. A recognizer that knows every word stumbles over many a short number that everybody understands, so its mistakes alone are no reason. Compare the length as well: a voice that babbles on takes two seconds for a word of half a second. The sentences of the voice blueprints come in every language, and so do the answers of *Ask Assist about your darts*, which a blueprint has to bring itself: they follow the style below, which `tests/test_voice_blueprints.py` checks for French and Spanish. The translation bot reads only the translation files and the files of card texts, so it doesn't see the sentences and answers of the voice blueprints: a change to their English text changes the other languages in the same pull request, or asks native speakers for them in an issue with the label `translations`.

Piper swallows the first sound of a short word at the start of a sentence: people hear "wir" instead of "vier". So a few of its voices say a number up to twenty, a ten or a single word behind another word, such as "Also, vier", and `short_calls.py` keeps what comes after the pause. A word has silent moments of its own, though, such as the one before the t of "achtzehn", behind which only "zehn" is left. So Piper says the call alone as well, and only a pause with at least 70 percent of that length behind it counts. Without one, the call is said as it is. Names of players are always said as they are. A voice stands in `_BEHIND` of that file only once it was measured: have it say every short call at least twelve times in both ways, and let a recognizer listen that knows every word, as one that knows only the numbers hears "vier" in "wir" as well. The voice comes in where many calls get better, and a call that gets worse stays as it is, in `_AS_IT_IS`. Voices of the same language differ: what helps *pim* makes other calls of *ronnie* worse.

Style of the languages:

- Speak to the user as Home Assistant does in that language: informally in German ("du"), Dutch ("je") and Spanish ("tú"), formally in French ("vous"). French puts a no-break space (`\u00a0`) before `:`, `;`, `?` and `!`; Spanish opens questions with `¿`. The tests check both.
- Keep the darts terms players use in that language, and the English ones where they do: leg, set, bull, 180, game shot, double out. Game names such as Around the Clock, Bob's 27 or Shanghai stay English.
- Use one term for one thing throughout. The glossaries: German "Aufnahme" for a visit, "Übungsspiel", "Doppelquote"; Dutch "beurt", "uitgooi", "dubbel", "oefenspel", "bullen"; French "volée", "manche" for a leg, "finish", "partie"; Spanish "tirada", "cierre", "doble", "partida".
- In Polish, use *kolejka* for a visit, *zamknięcie* for a checkout and *fura* for a bust. Use *partia* for a leg in spoken calls and *leg* in statistics. A set is always *set*.
- The `say_*` texts are spoken by the caller; write them as a caller would say them.
- `practice_entity` and `tournament_entity` of the card texts say how the names of the practice and tournament entities read, for example `Practice {name}` or `{name} de la partie`, so the automatic dashboard can show them without the section they sit in. Keep them in line with the entity names of the translation file.

### Translations of the documentation

The documentation is English with a complete German translation. Each German page sits next to its English page, with the English name and `.de`, such as `docs/games.de.md` next to `docs/games.md`, and links to German pages by those names. A pull request that changes a page changes both languages. Keep the terms of the [glossary](glossary.md) ([German](glossary.de.md)), for example "Übungsspiel", "Aufnahme" for a visit and "Doppelquote". Dutch, French and Spanish have the pages that decide whether someone tries the integration, `index`, `getting-started`, `installation` and `faq`, such as `docs/faq.nl.md`, and their websites show every other page in English, with a note that leads to this section, which `extra.untranslated` of the language in `mkdocs.yml` words ([decision 0027](decisions/0027-the-start-pages-in-dutch-french-and-spanish.md)). A pull request that changes one of these four pages changes them in every language where it can, in the terms of the glossaries above; where it can't, it says so, keeps the English words in the translated page, and an issue with the label `translations` asks native speakers. A native speaker can improve them at any time: the pencil of each page of the website opens its file on GitHub. `tests/test_website_translations.py` holds these pages to what a player sees: the buttons and terms of the translation files, the menus of Home Assistant, which it lists from the translations of Home Assistant's frontend, and the style above. It also fails when `getting-started` or `faq` lacks a section or a link of its English page: add it to the translated page as well, in English if you can't translate it, and say so in the pull request. A link from such a page goes to its own page in that language, such as `installation.nl.md`, and to the English page for a section that only English has, such as `installation.md#reconfigure`. `tests/test_docs_links.py` checks that every link, heading anchor and image resolves, and that every count of blueprints, dashboard cards and `homedarts.*` actions matches the blueprint files, the card picker and `services.yaml`.

## Translation bot

The **Translations** workflow (`.github/workflows/translations.yml`) runs `scripts/translations.mjs` after every push to `main` that changes a translation file, a file of the card texts or the bot, every Monday, and on *Run workflow*. For each language with texts to fix, it keeps one issue open, such as *Translation: French needs 4 updates · Français : 4 textes à mettre à jour*, written in that language and in English and labeled `translations`, `help wanted` and `good first issue`, so native speakers find it. It closes the issue with thanks once the language is up to date, and opens a new one when texts fall behind again.

- **Missing:** a text of `translations/en.json` (which equals `strings.json`) or of `frontend/text/en.js` that the language lacks. The consistency tests already fail on one; the bot reports it in case one slips through.
- **Outdated:** the English text changed after the language's text last did. The bot reads the first-parent history of `main`, where each merged pull request is one commit, and needs no file to keep: for each text, it takes the newest commit that changed the text in that language, or checked it, and compares the English text of that commit with today's. A change of case alone doesn't count, because each language writes its own, and neither does an English change that was taken back.

A translation that stays right after an English change is checked by a line in the description of the pull request, which becomes the message of its commit on `main`; the issue tells translators the same:

```text
Translations-checked: de fr config.step.user.title status_ready
```

Languages come first, then keys, separated by spaces or commas; without keys, the line checks every text of the languages. GitHub wraps the description at 72 characters when it squashes it into the commit, so the bot reads a line of keys alone whose first key didn't fit on the line before as part of it.

Each issue lists the keys with a link to their line, the English text now and when the language last changed, and the translation, followed by the steps for someone who doesn't program: edit the file on GitHub, open a pull request titled like `fix(i18n): update the French texts`, and find their GitHub name in the changelog. The bot reads a file of card texts as the tests do, as JSON without its lines of comments. Before the texts moved there, `TEXT` of the card module held every language; for those commits, the bot evaluates its object literal alone, without the rest of the module, so the history of a text goes on across the move. It finds its issues by a hidden marker among the open issues of `github-actions[bot]`, and its job may only read the repository and write issues.

`node scripts/translations.mjs` prints the issues it would write, without GitHub. Its tests in `tests/frontend/translation-bot.test.mjs` build temporary git repositories, with merges and checks, and answer as GitHub would; `npm test` covers every line, branch and function of the bot as it does for the cards.

## Blueprints in the release package

The Marketplace installs the package of a release, which holds only the folder of the integration, so the blueprints travel in `custom_components/homedarts/blueprints/`, a copy of `blueprints/` ([decision 0023](decisions/0023-blueprints-ship-with-the-integration.md)). `custom_components/homedarts/blueprint_versions.json` keeps a fingerprint of every version of each blueprint that main has had, by which the integration recognises a blueprint nobody changed and updates it, see `shipped_blueprints.py` and the [updates of the blueprints](automations.md#updates-of-the-blueprints). After a change of a blueprint:

```sh
python scripts/ship_blueprints.py
```

It copies the blueprints and adds the fingerprint of each new version; `--history` adds those of every version in Git as well. `tests/test_shipped_blueprints.py` fails, naming the command, until the copy and the fingerprints are there. A fingerprint never leaves the file, so that installations of any earlier version are recognised.

## Releases

See the [release guide](releases.md).

## Conventions

- Commits follow [Conventional Commits](https://www.conventionalcommits.org/), for example `feat:`, `fix:` and `docs:`.
- Python follows Ruff and strict mypy (`pyproject.toml`), JavaScript the recommended rules of ESLint (`eslint.config.mjs`); `scripts/check.sh` fails on either.
- User-facing text goes into `strings.json` and every translation, card texts into every file of `frontend/text/`; `strings.json` equals `translations/en.json`, and the consistency tests fail until every language has the text, and for a text that no card reads any more ([translations](#translations)). When an English text changes, change its translations in the same pull request, or the [translation bot](#translation-bot) asks native speakers for them.
- New behavior needs tests, and new user-facing features need documentation in English and German.
- A part of a card is built of the [UI building blocks](#ui-building-blocks): what a tap does shows before the tap.
