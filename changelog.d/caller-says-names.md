### Bug fixes

- **The caller says the name of a new player from the first game on, in the voice that you recorded.** Before, the name came only after a finished leg, and until then the robot of the browser said it in the middle of a sentence. The name is recorded as the game begins; a call that comes before it is there leaves the name out.
- **"Game shot" sounds English in every voice.** A recorded voice or a speaker read it by the rules of its own language, in German like "gammeschott", and so "Game on", "Leg", "Match", "Double", "Triple" and more in German, Spanish, French and Dutch.
- **The caller no longer says "eight, eight"** when 8 is left and the way out is a single 8.
- **A voice that you recorded gets the new calls of a release by itself,** after the update and while nobody plays, such as "Game on!" and who throws first; before, the caller left them out until you tapped **Record … new calls**. Calls that sound better now, as above, are recorded anew the same way. A voice pack that you copied stays as it is, and one of the action `homedarts.generate_voice_pack` still waits for the tap.
- **A voice that you record in the settings of the automatic dashboard stays chosen.** Now and then, the settings went back to the browser's voice.
