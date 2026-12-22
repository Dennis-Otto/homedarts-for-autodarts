### Bug fixes

- **The grouping and the aim map know where you aimed:** where the darts in hand can't finish, the cards show a setup, such as T16 for 80 with one dart. Home Assistant still took such a dart for one at the treble 20, so your grouping there looked wider than it is. It now logs the bed that the cards show; darts from before the update stay as they are.
- **A setting no longer throws a game away for nothing:** a start score set during Cricket, a party game or a training game started that game anew, though only X01 has start scores, and so did the legs and sets during a training game. The number of players, the legs, the sets or a start score set to what it already is, such as by a scene or an automation, started a new match, too. All of these now leave the game alone.
- **A renamed player has the new name everywhere at once:** the summary of the last match and the list of the last legs kept the old one until the next match.
- **Names cut at 20 characters** no longer keep a space at their end, by which a player could not be found again.
- **Less work at each takeout:** the copy that *Undo* keeps no longer copies the whole match history, which was most of its work.
