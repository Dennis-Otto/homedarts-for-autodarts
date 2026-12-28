---
description: "Why a player has one photo for the whole house, behind the login and in no folder, and why the server draws it anew."
---

# A photo belongs to its player

- Status: accepted
- Date: 2026-12-28

## Context

The scoreboard showed a picture only for players who are linked to a person of Home Assistant. Guests and children have none. The author of a skin proposed photos that the pages of a skin keep in the media folder, so that every screen has them. A photo of somebody is personal data, more than a nickname, and often one of a child.

## Options

For where it belongs:

1. **To a skin,** in a folder of the media folder for each skin, as proposed. Then another skin begins without photos, a player who is deleted or renamed leaves the photo behind, and everybody who can open the media browser finds a folder of faces.
2. **To the profile of a player at a board.** Two boards then need copies that follow each other, and an undo, which brings back the profiles from before the visit, has to spare the photo.
3. **To the name, once for the house,** as a name is the same player at every board already.

For the file that comes in:

1. **Keep what comes,** and check its name and type. Both are what a sender says, and a phone writes the place into its photos.
2. **Read the file ourselves and leave out what isn't needed.** That is a reader of a picture format in code of our own.
3. **Draw it anew** with Pillow, which Home Assistant brings along and the thumbnails of the gallery use.

## Decision

Option 3 for both. `photos.py` keeps the photos in one store of Home Assistant, by the name of the player and with a random token.

- **It goes with its player:** with a new name of the player, into the one who stays when two become one, and away with a deletion at any board. Another name for a seat in a game is no new name: somebody else sits down there, and a name with a photo, or one that another board knows, was never mistyped. So nothing that belongs to the player goes to whoever takes the seat, also not the nickname, the dart and the birthday. What a restored backup leaves without a player goes as well, once every board is loaded.
- **Behind the login.** The page fetches a photo with the login of its user, and no browser keeps it. The picture of a person in Home Assistant is open to everybody who knows its address; that is too little for the faces of children.
- **One field for everything that shows a picture.** `personLinks` in `entities.js` gives the photo before the picture of the person, so the cards and every skin have it through the field `avatar`, and the interface of the skins gets nothing new.
- **The place of a photo is there before the photo.** While it is on its way, `personLinks` gives a picture without anything on it (`COMING`), so that no tile moves when it arrives. A skin has no such place and gets none until the photo is there.
- **The face takes what the score leaves.** `tile-faces.js` places it by the shape of the tile, and never takes room from the score, as that is what everybody reads from the oche. A browser that can't ask a tile for its shape keeps the small picture.
- **In a great moment, the face stands where nobody reads.** `moment-faces.js` measures where the tile of the winner and the words of the win are, and takes the largest room beside them, which is the score of the loser as a rule. The middle of the screen lay over *Game shot* on every device. What a skin draws has no place that the card knows, so a skin shows the face itself.
- **No page is trusted.** Only a square JPEG of at most 512 pixels gets in, and what is kept is a drawing of our own. More than 20 scans are refused unseen, as each of them costs the time of a whole picture: a file of 300 KB kept a processor busy for six seconds. The page cuts it, as the people at the board see best where the face is.
- **Whoever may control the board gives a photo and takes it away,** as with the nickname. If only administrators could, somebody at the tablet couldn't take away their own photo.

## Consequences

- A photo costs about 25 KB, in the store, in a backup and once for each page that shows it.
- A photo that somebody removed is in the backups from before, and a restored one brings it back. To prevent that, the house would have to keep a list of the removed ones, by name.
- Photos that this version can't read stay untouched, and nobody can give or remove one until it can: the first change would write over all of them.
- A tablet without https has no camera in the page. The dialog for a file, in which phones offer their camera, works everywhere.
- The attribute of the sensor tells who has a photo, to everybody who may see the players.
- Whatever goes to others, such as a report of an evening or the overlay of a stream, has to go on without the photos. `tests/test_photos.py` looks for them in what a board keeps, a diagnosis, an export and the logs.
