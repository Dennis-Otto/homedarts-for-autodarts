---
description: "Why films and other big moments play on one stage that the card owns, why a film is a file with a name, and why the card ends every moment."
---

# The card ends every big moment

- Status: accepted
- Date: 2026-12-23

## Context

A bowling alley plays a film at every strike, and players want the same for a 180, a game shot or the match: films of their own, and with [skins](1014-skins-draw-from-a-state-of-their-own.md) whole scenes in 3D with sound. A scoreboard hangs on a wall for hours, on tablets with little memory, and somebody throws the next dart whenever they like.

A trial with films, 3D scenes and sounds, in three browsers and through an evening of a hundred moments, showed what goes wrong: a film that hangs covers the scores, a browser takes the oldest WebGL context away with the sixteenth one, Chrome on Android plays only a few films at once, no browser plays a sound before a tap, and iPhones film in a format that most other devices can't play.

## Options

1. **An automation with a media player,** as people build it today. It works without this project, but it covers the dashboard, comes a second late, and needs a script for each film.
2. **The moment decides how long it stays,** as a skin or a film sees fit. Simple, but one fault covers the scoreboard until somebody reloads the page.
3. **One stage that the card owns,** where everything plays: films of the user, moments of a skin, the glow and the confetti.

## Decision

Option 3.

- **The card ends a moment:** the next dart, a tap, Escape, a correction, an undo, a hidden page, or the clock after 20 seconds. What the moment brought goes with it: its picture, its sounds and its WebGL contexts. The game is drawn below it first, so no dart waits.
- **One at a time.** Without a dart, a greater moment takes the place of a smaller one. The order is fixed and the same for everybody.
- **First the film of the user, then the skin, then the standard celebration.** Whoever puts a film there has chosen it.
- **A film is a file, and its name says its moment,** such as `180.mp4`, as with the voice packs. There is nothing to configure, and a file in the folder is a yes. The scoreboard itself adds and deletes them through Home Assistant's own upload, because most people never see the media folder.
- **A film plays through a signed address** of Home Assistant's media, which holds for a day: a film element can't log in. Up to 64 MB are in memory before they are needed.
- **All sounds go through one place,** which the tap on the sound button unlocks, once for a board, and quieter while the caller speaks.
- **What a device can't do, it gets lighter:** without films on mobile data, with a data saver, with less motion, or where a scene fell below twelve pictures a second.
- **Three kinds of moments, not twenty switches:** big ones, small surprises and what goes wrong. A rule only takes away, and what has no rule shows. So a moment of a later release reaches everybody, and somebody who wants no fail has no new one either.
- **Nobody is surprised.** Without a film, everything looks as before, and a page loads nothing more. The heartbeat before the last dart, the replay and the second screen are off until somebody wants them.

## Consequences

- The option `celebrations` became `moments` with three levels. `celebrations: false` keeps its meaning for good.
- A third module, `homedarts-show.js`, loads only where there is something to show.
- A moment never knows whether it was seen or heard to its end, so nothing in the game may depend on one.
- The replay of a highlight is a moment like any other, the smallest of all, and the only one that waits for the game: a clip is recorded seconds after its visit, when the next player may aim already. The integration tells every scoreboard that asked, as a highlight belongs to no board; the player in it says whether it belongs here.
