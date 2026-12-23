---
description: "Why a link to the playground can show a skin from GitHub, and what keeps the code of somebody else away from the page and from whoever opens it."
---

# A link to the playground shows the skin of somebody else

- Status: accepted
- Date: 2026-12-23

## Context

[Decision 1018](1018-skins-are-made-in-a-playground.md) took no code from an address: a link would run the program of a stranger on our page. Then the first repositories for skins came, and both of their sides missed it. Whoever finds a skin wants to see it before they install a program with the rights of a user in Home Assistant. And whoever makes one on github.com, without a computer to develop on, had no way from *Commit* to a picture.

## Options

1. **Pictures and films in the readme.** They show what the author chose, and no phone, no eight players, no other language.
2. **Every author publishes a page of their own** with the playground in it. Hardly anybody would, and each copy would grow old.
3. **A link to our playground with the name of a repository,** which loads the files from GitHub.

## Decision

Option 3, with `?repo=owner/name`, and what a stranger's code gets is nothing.

- **Nothing runs before a click** on a button that stands beside the name of the owner and says that it isn't the code of HomeDarts. Until then, GitHub isn't asked either.
- **It runs in a frame that only runs scripts:** without the origin of the page, so without its address, its storage and its elements; without windows, forms, files to save and full screen, where it could look like another page.
- **It has no internet.** A policy of the stage lets it load only what the website itself has. So it can't tell anybody who looks at it, and the page can't lead its frame anywhere else.
- **The page reads what comes from the stage by its shape** and shows it as text. The skin runs where the stage runs and can say anything in its name.
- **The stage begins anew** between the code of a stranger and that of the reader. What the one leaves behind would hear of the other.
- **Nothing of it runs by itself later.** The next visit asks again, and the own code is there as it was. What somebody types into the code of such a skin stays in the browser, as they are mostly its author: only the changed texts, with a mark of the ones that they were made in, and nothing that comes out of the stage. The next visit offers them beside the skin as it is on GitHub, until they are there or their author forgets them.

## Consequences

- A test lets a hostile skin loose in Chromium, WebKit and Firefox (`tests/e2e/hostile-skin.js`). Whoever gives the stage something new adds the attack on it there.
- A skin that loads something from the internet looks incomplete at such a link. It should not do that at all.
- It can still waste time and memory in its frame, as every website can. The page takes a stage that hangs away.
- GitHub answers 60 questions an hour to an address without an account, which is some 30 visits. After that, the page says so.
