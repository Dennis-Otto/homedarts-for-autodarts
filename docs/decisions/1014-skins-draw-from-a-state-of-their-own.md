---
description: "Why a skin of the scoreboard draws from a state of its own, in a sealed scene, and the card keeps the game, its files and its words."
---

# Skins draw the scoreboard from a state of their own

- Status: accepted
- Date: 2026-12-23

## Context

[Issue #1007](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/1007) asks for skins: looks for the scoreboard that other people make and share, with scenes as rich as a painted Wild West wall. The idea, a design and a first look with a scene for every game came with it. That look was a fork of the card: it read the card's own functions, classes and elements, so every release of HomeDarts could break it.

HomeDarts gets new games, new entities and another inside with nearly every release. A skin is made once, by somebody who may never look at it again, and hangs on a wall for years. So the question was not how to let other code draw, but what it may count on.

Three reviews tried the design: somebody wrote skins against it, somebody looked at what has to be kept for years, and somebody ran it in nine browsers and two versions of Home Assistant.

## Options

1. **Other styles for the markup of the card.** Little to build, but every class and element of the card becomes a promise, and a chalkboard is all that comes of it.
2. **The card's own functions and views for other code,** as in the fork. Everything is there at once, and nothing of it can change any more.
3. **A state made for skins, and a function that turns it into a picture.** More to build, and a second model of a game beside the one of the cards.

## Decision

Option 3. A skin is a function of a state that is made for it, and the card does the rest.

- **The state is a model of its own,** made in one place (`skins/state.js`), plain, frozen and complete. A person is always the player and never a number of a seat; a target has one word with one meaning; everything that isn't there is `null`. Three fields are enough for every game, also for one that comes next year.
- **What happened comes from the integration** ([decision 1010](1010-the-integration-tells-what-happened.md)), never from a comparison in the skin.
- **A scene returns HTML, an object that draws by itself, or `null`** for the standard look. A plain text is refused: a name such as `<img onerror=…>` in it would run a program with the rights of the user. HTML is brought up to date and not replaced, so transitions run, and a dart costs an old tablet half the time.
- **A scene is sealed:** a shadow root with the styles of the skin and none of the page, in a room that is its own container. So nobody can come to count on the styles of the card, and a skin can't break its buttons.
- **The card keeps what isn't a picture:** the rules, the darts, the keypad, the buttons, the notices, and the words for a screen reader, which can't read a painted wall. A scene takes no taps.
- **The card loads the files,** not the skin. Browsers keep a file for a month, and the Marketplace changes the address of the first one only; a skin that loaded the others by itself ran with old parts for weeks after an update.
- **A fault costs nobody the game.** The standard look takes the place of a scene that fails. A scene in a loop without an end hangs the page, which nothing can stop; the card leaves a mark before it draws and leaves that skin off after the second time.
- **A file of its own.** A card without a skin loads none of this.

## Consequences

- `docs/skins/homedarts-skin.d.ts` is a promise. A name in it keeps its meaning as long as the interface has the number 1, and tests hold it for every game. A new number comes only with a major version of HomeDarts, which then serves the old one for six months.
- A change of the cards or of the attributes that a skin would notice is made up for in `skins/state.js`.
- A new game needs its values and its type there. Until then, a skin gets no state for it, and the card draws it.
- A skin is a program with the rights of the user, like every card from the Marketplace. HomeDarts can't check it, and says so where people choose one.
- The big moments, such as a 180 or a won match, are a part of their own, `moment`. What a skin returns there plays on the stage of the card, as the films of a user do, and the card ends it.
- The new game screen, the summary, the tournament, the idle screen and the overlay of a stream can become scenes later, each with a state of its own.
