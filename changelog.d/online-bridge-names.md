### Features

- **Online matches say who it was:** the ready-made lines for Tools for Autodarts now carry the name of the player who is up, so every online event has a `name`, for a caller or a notification such as *Lea busts*. It needs version 3.4 of the extension or later. Lines you imported before keep working without names: delete them in the extension and import the new ones from the options of your board to get them.
- **The triggers of Tools for Autodarts 3.6 arrive:** the extension now joins a trigger with a player, a seat, a game or the winning darts, such as `gameshot+lea`, `180+player2` or `gameshot+t20_t15_d20`. HomeDarts refused all of these but a single winning dart; it now takes them, names the player and the darts, and also knows `next_player`, the start of a turn.

### Bug fixes

- **No moment lost to a name:** an online event with a player's name of more than 50 characters or with an invisible character in it, as some emoji have, was refused. The event now comes with the name as the games would keep it.
