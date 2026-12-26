### Features

- **The bot has a name.** Every new match brings another first name, and the screen writes it as *Nora (Bot)*, so nobody takes it for a player; the caller, the voice assistant and your speakers just say Nora. A rematch keeps the name, and so does a restart of Home Assistant.
- **Roll another one.** The die beside the bot on the new game screen gives it another name. None comes twice until all of them had their turn, and none is that of a player: if somebody joins with the name of the bot, the bot takes another one.
- **For automations and skins:** `bot: true` stays, and `bot_name` beside it has the first name, in the events, the attributes and the result of `homedarts.start_game`, which also takes one of your choice. The *Word for the bot* of the practice caller and the score display is empty now, which means the name of the bot; a word of your own stays. Skins find `Nora (Bot)` as the name of the player and `Nora` in `player.rival.name`.
