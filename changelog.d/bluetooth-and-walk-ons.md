### Bug fixes

- **Dartboards with Bluetooth connect again reliably.** A board that failed to connect for about three and a half days was never tried again, and an error of the Bluetooth service of the system ended the connection for good; both needed a reload of the integration. A reload in the moment the board connects no longer leaves it connected to nobody, which kept it from being found again, and the last dart that a board repeats as it connects no longer counts.
- **The song of the winner ends with the next game.** Walk-on music let it play to its end, over the darts, when the next match started with its first dart, when the winning visit was undone, or when the first player of the next game had no song.
- **The detection starts for a board that was still off.** With *Start and stop detection automatically*, someone who arrived before the board was up, for example because its PC starts with the light of the room, had to start the detection by hand. It now starts once the board answers.
- **A board that a newer version stored can be deleted without an error in the log,** and a file in the folder of the backups that can't be read no longer stops a new board from setting up. A backup that a full disk cut off is no longer kept among the newest five.
- **The weekly report no longer says that an average changed by -0.0.**

### Performance

- **Home Assistant no longer pauses while it looks for a checkout.** A score that came up for the first time kept Home Assistant from everything else for up to 16 milliseconds on a fast PC, and several times as long on a small host such as a Raspberry Pi. It now takes less than one. The suggestions are the same.
