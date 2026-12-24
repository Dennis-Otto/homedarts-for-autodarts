---
description: "Why the integration keeps what an evening has brought as a part of the game, and says how a game stands in two numbers that mean the same in every game."
---

# The integration remembers the evening

- Status: accepted
- Date: 2026-12-24

## Context

Looks want to build on what happened before: a gag that grows, a finale with the figures of the evening, a picture that leans towards whoever is ahead, music that rises as the leg comes to its end. The first two skins each built that themselves. One kept the surprises in the memory of the page, so that a reload forgot them and a second screen knew none. Both guessed from the scores who leads, with other mistakes in Killer, Cricket and Golf.

The surprises of [party fun](../tricks.md) had a small memory in the integration already, for how often each has come.

## Options

1. **Each skin remembers and works out what it needs.** Nothing to build, and every skin repeats it, differently on every screen.
2. **The cards keep the evening** in the storage of the browser. Shared by the skins of one device, but not by two devices, and a correction made elsewhere is missing.
3. **The integration keeps it as a store of its own,** with events that it books and takes back.
4. **The integration keeps it as a part of the practice game,** fed with the [facts](1010-the-integration-tells-what-happened.md) of a visit.

## Decision

Option 4, with the memory of the surprises moved into it.

- **As a part of the game,** the evening is stored, copied for an undo and brought back with everything else. It is booked once a visit is over; what the darts on the board have brought is added only for whoever looks. So a correction never has to take something back.
- **An evening ends with the first visit after six quiet hours,** and until then stays to look at. No timer ends it, as nobody can say earlier that it is over. What counts is when a dart landed, never when somebody looks at it, takes a visit back or starts Home Assistant again: darts stay in many boards overnight. A single dart that is gone at once is left aside, as it can be a hand; a second visit is somebody who plays.
- **It is an attribute that the recorder leaves out,** not an entity of its own. The store keeps every surprise, and the attribute the newest of each level, so that a scoreboard with few of them loses none to those that it never showed.
- **Everybody has a key for the evening,** which is no name and no seat: skins will hang a color or a hat on it. A player is found by the name, and a guest without one by the seat, which moves with the person.
- **Only what somebody wins against somebody counts** for who leads. Whoever warms up alone has won nothing yet.
- **What a scoreboard hides stays hidden:** the card leaves the surprises that its user doesn't want out of the evening of a skin.
- **How a game stands is said in two numbers,** the lead and the progress, from the state that the cards have. The lead counts in good visits, since a share of the leg would call 100 points a small lead in 1001 and a large one in 301, though both take as long to catch up.

## Consequences

- A new game needs a line in `standing.py`, and a new big moment one in `evening.py`. `tests/test_standing.py` holds every recorded game and random visits in every game to the same promises: each leg begins with 0, both numbers stay between 0 and 1, and neither moves because the darts are pulled.
- What a good visit is in each game is a choice. It can be tuned, as the promise is only what 0 and 1 mean.
- Two boards have two evenings. A common one would need an answer to who *Player 2* is on the other board.
- `evening` in the interface for skins is marked as a preview for one release.
