---
description: "Why every player has a dart without choosing one, where the integration keeps the one that somebody dressed, and why everybody may dress it."
---

# The name decides the dart of a player

- Status: accepted
- Date: 2026-12-24

## Context

The stickers of [party fun](../tricks.md) have a little dart as their hero, and skins want figures for their players. A figure that is the same for everybody says nothing about who threw. One that somebody has to make first is missing for most players: few open an editor before a game, and a guest never does.

## Options

1. **A picture that a player uploads.** It belongs to the player, but needs a file, checks of what is in it, and no drawing can put it into a scene.
2. **A choice in the settings of the integration,** for administrators. The tablet on the wall is no administrator, and nobody goes there during an evening.
3. **A dart from fixed lists of colors, faces and hats,** which the name decides until somebody dresses it at the board.

## Decision

Option 3.

- **The name decides, by a sum** that the integration and the cards both know, so a new name on the new game screen has its dart before the integration has heard of the player. A recorded table holds both together.
- **In a game, two players who never chose have different colors.** The color is what one sees from the oche. The names decide who keeps theirs, not the seats, so a rematch changes nobody. Whoever chose a color keeps it, even if two chose the same.
- **It is kept with the profile,** and that of a guest with [the evening](1040-the-integration-remembers-the-evening.md), as both end with what they belong to. An undo takes back a visit, never a dress.
- **What the evening does to it is worked out for whoever looks,** from what the match knows already, and never stored: hot, a plaster, sleepy. The cape follows from the highest visit, so it was there for old 180s from the first day.
- **Every user may dress it,** as every user may name the players of a game. The command takes a color as `#rrggbb` and words from the lists, nothing else, as it ends up in a picture.
- **The words and the drawings of the editor load with the stickers,** not with the cards.

## Consequences

- A new face or hat needs a name in `darts.py`, a drawing in `tricks/hero.js` and a word in five languages; a test fails without one of them. The lists keep their order, as another one would change the darts of everybody who never chose. A list that grows would change them as well, so the sum goes on taking the first eight.
- Anybody at the board can dress the dart of somebody else. That is part of the fun, and *As in the beginning* takes it back.
- A skin draws the dart itself, from the four words that it gets, or takes the color alone.
