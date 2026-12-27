---
description: "Why a choice at the board lies over the settings of the dashboard instead of changing them, who may make it, and how a mood of the evening ends by itself."
---

# A choice at the board lies over the dashboard

- Status: accepted
- Date: 2026-12-27

## Context

What people hear and see at the board was set in the editor of the dashboard, which only an administrator can open and nobody finds in the middle of a game. Guests want it louder or calmer now, a household wants its voice and its look for good, and with children in the room somebody wants to be sure at once.

## Options

1. **The page changes the dashboard.** Home Assistant lets only administrators do that, a dashboard in YAML can't be changed at all, and what was set there is gone.
2. **Each screen keeps its own choice.** Simple, but the tablet, the TV and the phone of one board would sound different, and a TV that nobody can tap could not be reached.
3. **The board keeps the choices, in layers over the dashboard.**

## Decision

Option 3. The settings of the card come first, then what holds on all screens, which the integration keeps with the board, then what holds on one screen, which its browser keeps, and last the mood of the evening. Whoever takes a choice back has the dashboard as it was.

**A mood is no setting.** It says what the evening should be like, and each screen and the caller make the best of it from what is allowed. So it never switches on what is off, and never brings worse words. It ends by itself with the evening, six quiet hours after the last dart, as nobody remembers to end it.

**Everybody at the table chooses, also what stays.** The mood, a single screen and what holds for good on all screens are for everybody who may control the board: the tablet at the board is seldom signed in as an administrator, and a lock there would send people back to the settings that this page spares them. It costs little to be wrong, as the dashboard stays as it is and one button takes everything back. An administrator who minds keeps what holds for good to the administrators, with a switch on the page. What costs money, can't be taken back or sounds in other rooms is for administrators alone: recording and deleting a voice, its limit, and the speakers. *With children* starts with one tap for anybody, and only an administrator ends it early.

**The editors say so.** A setting that seems to do nothing is a fault to whoever changes it, so both editors name what is chosen at the board instead, and take it back.

## Consequences

- An option of the page needs its rule twice, in `household.py` and in `moods.js`; a test holds them to each other.
- A change of a layer builds the card anew, as a change of its settings does.
- A screen that nobody can tap, such as a TV over Cast, follows the choices for all screens.
