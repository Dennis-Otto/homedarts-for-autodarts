### Features

- **The caller frames the match.** "Alex to throw first. Game on!", "Game shot, and the second leg, Alex!" and, between two players, "Alex leads 2 to 1." before the next leg. Switch it off with *Call who throws first, the number of the leg and the score in legs* (`call_match: false`). A recorded voice gets the 27 new calls with a tap beside it; until then, it leaves out what it can't say, and a pack of darts-caller plays the sounds that it has for them ([the caller](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html#the-caller)).
- **A crowd cheers after a 180** in place of four beeps, once the call is over and not over it. A film or a skin with a sound of its own takes its place.
- **The caller has a volume of its own,** in its settings beside the voice.
- **A better voice that is on the device already is taken by itself,** such as an *Enhanced* or *Premium* voice of an iPhone, and never one that sends the words to the internet.

### Bug fixes

- **The caller keeps up with fast players.** With every dart and the route switched on, as for blind players, it fell half a minute behind within four visits. Now a dart is called as soon as it lands: whatever is over by then is left out or cut short, and what a visit scored and who won a leg is always said. After a dart, the caller names what is left and the next bed alone, and the whole route at the start of a visit.
- **An undo or a correction is not said to its end any more.**
- **The sound is back after a reload,** by itself where the browser allows it, otherwise with the first tap anywhere on the scoreboard, which asks for it once. A caller that you muted stays muted.
- **A device without a voice says so.** In the app of Home Assistant on Android, which can't speak by itself, the button looked as if the caller was on, and nothing was heard. Now it says *No voice*, and the scoreboard says how to record one. A computer that speaks like a robot gets that hint once.
- **A voice pack no longer waits for the Wi-Fi.** The sounds of a game are loaded while nobody speaks, and one that is late doesn't hold up the next call.
- **A tablet that wakes up no longer reads out every dart that it missed,** only the scores of the visits and the darts of the last one.
