---
description: "Why a page of the website, with the real card and recorded games in a frame of its own, is the place where people make and check a skin."
---

# Skins are made in a playground on the website

- Status: accepted
- Date: 2026-12-23

## Context

[Decision 1014](1014-skins-draw-from-a-state-of-their-own.md) lets other people give the scoreboard a look of their own. The first skin by another author, *Pixel*, drew every game without a mistake. But most of the time went into something else: a page with the real card, 43 games played by the rules, pictures of every game in every size. "A stranger has none of it", its author wrote. "The playground decides whether there will be a second author."

Without one, somebody needs Home Assistant, a board or a simulated one, eight friends for Killer, and patience: browsers keep a file of the folder `www` for a month.

## Options

1. **A template repository** with a small server and pictures. It fits people who program, and nobody else gets past the first command.
2. **A demo in Home Assistant,** such as an add-on with a simulated board. It is the real thing, and still an installation.
3. **A page of the website** that plays recorded games with the card of the integration, as the live demo does, with an editor beside it.

## Decision

Option 3, and the same check as a command for a terminal.

- **It begins with a skin that runs.** The first change is a color, and it shows at once. Buttons with ideas change the code where it matters, so the code explains itself.
- **The games are played by the engine,** by chance and with one seed for each, and kept as what changes with each move. So a skin gets the states that it gets in Home Assistant, in every game and with every event, and a change of the engine shows in the recording.
- **The skin runs in a frame of its own** that shares nothing with the page, also as somebody may open the file of somebody else. Page and frame only send each other messages.
- **A loop without an end is stopped.** Half a loop is often one, and code runs with every key here. Each loop asks a brake that ends it after a second and a half and names the line. What it can't reach ends with the frame, where the browser gives it a process of its own.
- **The check looks at the real drawing:** at each text and what hides it, at the colors behind it, at what goes on when the scoreboard is gone. It is made for the mistakes that nobody sees at the own board: eight players, a long name, another language, a game of next year.
- **No code comes from an address.** A link that opens somebody's code would run a program of a stranger on our page. Files come from the disk, or by hand. [Decision 1020](1020-a-link-shows-the-skin-of-somebody-else.md) allows it after a click, on a stage without the internet.
- **No package comes with it.** The editor is a text field with colors behind it, which every phone, keyboard and screen reader knows. The command needs Node.js and an installed browser.

## Consequences

- The website carries 0.7 MB of recorded games, 65 KB on the way to the browser, which only this page loads.
- A new game or event needs a line in `tests/test_playground.py`: a test fails until every game and every event of the types is in it.
- The playground always shows the newest card, that of `main`, which can be some days ahead of the last release.
- What the check finds is what it looks for. A canvas has no text to read, and nobody can measure whether a skin is beautiful.
