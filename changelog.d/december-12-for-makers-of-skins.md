### Features

- **For makers of skins, a skin says more about itself:** what it looks like (`about`), who made it (`author`), a picture (`picture`) and the HomeDarts that it needs (`needs`).
- **For makers of skins, a page has the rules of each game:** `ui.games()` gives them with the same half sentences as the new game screen, and `ui.arrange()` shuffles the players, with their start scores, and makes the teams.
- **For makers of skins, the playground shows the result of a training plan,** with an example that draws it in your first skin.
- **For makers of skins, a setting has its limits:** an `id` of up to 64 letters, and a text as its value up to 200, as Home Assistant keeps no longer ones. Any other setting is left out, and the console of the browser says why.
