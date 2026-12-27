---
description: "Why an open page asks which cards Home Assistant has and loads itself again for a new version, and why it waits until nobody misses it."
---

# An open page loads itself again for new cards

- Status: accepted
- Date: 2026-12-26

## Context

The address of the cards has their version in it, so a page that is loaded after an update gets the new ones. A page that is open keeps the old ones. A scoreboard on the wall is on for days and weeks, and nobody loads it again. Such a page isn't even the old version as a whole: the skins, the films and the small surprises are files of their own, and one that it asks for only after the update comes from the new version.

Home Assistant reloads a page only for a new version of itself: where its frontend has a service worker, a minute after it says so, and at an `http://` address at once. Its `frontend/subscribe_extra_js` tells of modules that are added while the page is open; its frontend doesn't use it, and after a restart it says nothing of what changed.

## Options

1. **Say it.** A hint "A new version is there, tap to load it", as Home Assistant has for itself. A screen beside the board that nobody taps for days stays old.
2. **Load the page at once,** as the connection comes back. Simple, but the restart may come in the middle of a game, a tournament or while somebody edits the dashboard.
3. **Load the page when nobody misses it.**

## Decision

Option 3, in `new-version.js`. The page asks `homedarts/cards` as it loads and each time its connection comes back, and compares the folder of the cards with that in its own address. For other cards, it loads itself again as idle mode begins, or once nobody has touched it and no dart has landed for five minutes. A running game and a tournament hold it, but no longer than six hours without a dart, as one that was left would hold it for ever. So do an open dialog, something unsaved, the edit mode, a text field and a tab in the background: Home Assistant tells the first two by `history.state` and `isDirtyState`.

Once for each version: the page notes in the storage of its tab which version it loaded itself again for. Where the old files come all the same, it stays and says so to the next person who touches it.

The browser gives full screen only for a tap. A hint in place of the reload would keep every screen in full screen on the old version, and those are the ones that are always on. So the page notes that the scoreboard filled the screen, fills the page with it afterwards, as on an iPhone, and asks for the whole screen with the first tap.

A reload of our own is only one of the ways in which another scoreboard takes the place of the one that filled the screen. Home Assistant builds the dashboard anew each time its connection comes back, once the server has given it, which took longer than ten seconds on a slow one. It builds the automatic dashboard anew whenever a device, an area or an entity changes, and it loads the page again after its own updates without asking the cards. So a scoreboard notes how it is shown as long as it is shown so, in the storage of the tab, by its page and its board, and the next one in that place begins with it, whenever it comes. Where a page has more than one scoreboard of a board, they count from the first to the last as they come, and each has its own note: one that they shared brought back the wrong one. One that leaves the others alone takes its note with it after a few seconds, and those behind it move up, as a page that is loaded again counts only them. The first version noted it only before its own reload and handed it on for ten seconds after the connection came back, which left screens on the wall without their full page. A tap that asks the browser for the whole screen leaves the note as it is until the browser has answered, as the dashboard may be built anew in between. Going to another page of Home Assistant ends it, as does whoever leaves full screen.

The page asks Home Assistant once more right before it loads itself again: while Home Assistant goes down for another restart, the browser would put its own error in place of the page, and nobody is there to load it again.

The browser test changes the version with a stand-in (`tests/e2e/offline/stand_in_update`), as it can't restart Home Assistant with other files.

## Consequences

- The first version that has this still needs a reload by hand.
- Whatever a page must not lose has to say so in `free()` of `new-version.js`.
- The TV of Home Assistant Cast is left out: a reload would end what it shows.
