### Features

- **A skin's own settings are on the scoreboard as well.** Choose a look on the page *Sound & show*, and what it lets you set stands below it: its colors, its music, whatever its maker thought of, for all screens or for this one. *Try for 10 seconds* shows it as you set it.
- **For makers of skins:** the playground shows the result of a training plan, with an example that draws it in your first skin. A setting has an `id` of up to 64 letters, and a text as its value up to 200: Home Assistant keeps no longer ones. Any other setting is left out, and the console of the browser says why.

### Bug fixes

- **One broken skin no longer takes all the others with it.** A skin that HomeDarts couldn't read left the scoreboard without any skin. Now it costs itself alone, and the console of the browser says which one it is.
- **What a look says of its speed is true again.** After an error, *Ran smoothly on this screen* is gone for good, a skin whose colors failed gets no light, and a board that goes offline during the ten seconds counts neither for nor against the look.
