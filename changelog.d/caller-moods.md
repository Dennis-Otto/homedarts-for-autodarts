### Features

- **The caller has feelings.** A recorded voice shouts a 180, groans at a bust and teases you for a 26, and 180, 140, 100, a bust, a leg and the match come in two or three takes, so that no 180 sounds like the one before. In *Voice*, *Record a better voice* asks how it should call: *Plain*, *Lively* or *Party*.
- **Voices with moods come first in the list, with a button to hear each mood.** Piper has a German voice with seven of them, free and at home, and Home Assistant Cloud and Google Gemini know them as well. Any other voice calls livelier where there is an exclamation mark.
- **A recorded voice speaks from the first minute on.** The most important calls are recorded first. When a recording breaks off, what is there stays, and the rest comes by itself or with a tap.
- **Each recording keeps how it was made,** in the file `recipe.json` beside its sounds: the voice, its settings, and the words and the mood of every call. It has no names of players and no keys.
- **A voice that may cost something says so before you record it,** and gets new calls only after a tap. A switch decides whether it records the names of new players by itself, never more than 500 characters a month. A voice at home still gets everything by itself while nobody plays.
- **A voice that you recorded before gets the new takes by itself.** For its moods, record it once more: until then it speaks as it always did.

### Bug fixes

- **Files of your own in a recorded voice stay.** An update that brought new words replaced your own `180.mp3` as well. Now nothing does, and the settings say how many files of yours are in a voice. What an older recording has replaced lies in its hidden folder `.before`.
- **A tap on *Record* no longer hears that a voice is being recorded,** when that is only HomeDarts filling up another one: whoever taps goes first.
