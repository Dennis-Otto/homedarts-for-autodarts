---
description: "Give the scoreboard at the board another look: install a skin from the Marketplace, or make one of your own with a few lines of HTML."
---

# Skins

[← Documentation](README.md) · [Deutsch](skins.de.md)

A skin gives the [scoreboard](scoreboard.md) another look: other colors, or a whole picture of its own for the running game, such as a chalkboard, a neon sign or a dartboard that the darts fly into. The game itself stays the same. HomeDarts counts, the caller calls, the keypad and the corrections work as ever.

<img src="images/en/skin-chalk.png" alt="The scoreboard with the skin Chalk during a 301 match: the names and scores of Alex and Sam in white handwriting on a green board, a yellow frame around Alex, who throws, and below it the darts of the visit" width="760">

**You want one of your own?** In the [playground](https://dennis-otto.github.io/homedarts-for-autodarts/playground/index.html), one runs in your browser already: change something, and you see it at once. [Your first skin in ten minutes](first-skin.md) leads you from there to your scoreboard, by yourself or with an AI.

**On this page:** [Two to begin with](#two-to-begin-with) · [Choose a look](#choose-a-look) · [Install a skin](#install-a-skin) · [If something is off](#if-something-is-off) · [Make your own](#make-your-own) · [A scene](#a-scene) · [The result of a training plan](#the-result-of-a-training-plan) · [Colors](#colors) · [Scenes that live](#scenes-that-live) · [Big moments](#big-moments) · [Music](#music) · [Settings, fonts and files](#settings-fonts-and-files) · [Check it](#check-it) · [Test it](#test-it) · [Publish it](#publish-it) · [What you can rely on](#what-you-can-rely-on)

## Two to begin with

Both draw every game, on a TV, a tablet and a phone, and both are free. The button opens the skin in the Marketplace of your Home Assistant, where you select **Install**. Then choose it under [**Look**](#choose-a-look).

### Big Show

**A TV final for your dartboard:** a hall in 3D, a crowd that holds its breath, and your name in gold when you win.

<a href="https://github.com/user-attachments/assets/ec06927b-9c95-49b5-9c05-b1ef95676149"><img src="images/skins/big-show-en.webp" alt="The film of Big Show: Alex walks onto the stage of a hall in golden letters, three darts land in the treble 20, and a golden 180 stands between fire and paper. Tap to play it with sound" width="100%"></a>

[![Open your Home Assistant instance and show Big Show in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Dennis-Otto&repository=homedarts-big-show&category=plugin)

[What Big Show can do](https://github.com/Dennis-Otto/homedarts-big-show)

### Pixel

**The LED dart machine of the eighties:** every game on a wall of lamps, and a 180 that rolls in like a jackpot.

<a href="https://github.com/user-attachments/assets/d9af5944-a280-4c71-8e0d-be495440e593"><img src="images/skins/pixel-en.webp" alt="The film of Pixel: a 301 match on a wall of LEDs, a 180 that rolls in like a jackpot, with sparks, and Killer for eight. Tap to play it with sound" width="100%"></a>

[![Open your Home Assistant instance and show Pixel in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Dennis-Otto&repository=homedarts-pixel&category=plugin)

[What Pixel can do](https://github.com/Dennis-Otto/homedarts-pixel)

Home Assistant 2026.10 and older have no Marketplace yet: there, [HACS](#install-a-skin) installs them.

## Choose a look

**At the scoreboard:** **Menu → [Sound & show](scoreboard.md#sound-and-show) → Look** shows every skin that you have installed, with its picture and who made it, and where one can't run here, why. **Try for 10 seconds** puts it on the scoreboard before you decide.

**In the settings,** where a skin has its own settings, too: open the editor of the scoreboard card, or in the [automatic dashboard](cards.md#automatic-dashboard) the pencil at the top right, on a phone the menu (⋮) → **Edit dashboard**, section *Scoreboard view*. **Look** offers *Standard* and every skin that you have installed. The settings of the skin, if it has any, show right below.

A tablet at the wall that is showing the scoreboard already gets a skin that you have just installed on your phone by itself.

A skin draws the running game, and its colors hold for the whole card. It can also bring pictures of its own for the games to choose from, and pages of its own, even one in the place of the new game screen. Everything else, such as the summary of a match and the tournament, looks standard in those colors. Where a skin has no picture for a game, that game looks standard too. The [stream overlay](scoreboard.md#stream-overlay) keeps its own look.

In YAML, `skin` names the skin, and `skin_` with its name has its settings:

```yaml
type: custom:homedarts-scoreboard-card
full_height: true
skin: chalk
skin_chalk:
  chalk: "#9be7ff"
```

## Install a skin

**A skin is a program by somebody else.** Like every card from the Marketplace, it can do in Home Assistant what you can. Install skins only from people you trust. HomeDarts has not checked it.

1. In Home Assistant, open **Settings → Marketplace**, search for the skin and open it. If you have only its address on GitHub, select **Add from link** and choose *Dashboard* as its type. Home Assistant 2026.10 and older have no Marketplace yet: take the same steps in [HACS](https://hacs.xyz).
2. Select **Install**, and reload the page when Home Assistant asks for it.
3. Choose the skin under [**Look**](#choose-a-look).

In HACS, and for a skin that the Marketplace doesn't list, the address is all you need, such as `https://github.com/Dennis-Otto/homedarts-big-show` or `https://github.com/Dennis-Otto/homedarts-pixel`: in HACS, enter it under **⋮ → Custom repositories**, with the type *Dashboard*.

A small skin needs no Marketplace: put its files into the folder `www` of your configuration, such as `www/homedarts-chalk.js`, and add `/local/homedarts-chalk.js` in **Settings → Dashboards**, menu (⋮) → **Resources**, as a *JavaScript module*. Three small ones, all free to use and to change:

- [homedarts-chalk.js](skins/homedarts-chalk.js) with its font [kalam.woff2](skins/kalam.woff2) and its [picture](skins/homedarts-chalk.webp), side by side in `www`: *Chalk*, as at the top of this page, for every game. Without the font, it writes in plain letters.
- [homedarts-midnight.js](skins/homedarts-midnight.js) with its [picture](skins/homedarts-midnight.webp): *Midnight*, the standard look in the colors of the night
- [homedarts-groove.js](skins/homedarts-groove.js): *Groove*, the standard look in warm colors, with [music](#music) that goes along with the game

<img src="images/en/skin-midnight.png" alt="The scoreboard with the skin Midnight during a 301 match: the standard look in white on a dark violet gradient, with a violet frame around Alex, who throws" width="760">

## If something is off

- **The standard look shows instead of the skin.** A quiet line below the title of the scoreboard says why, once, and so does the list under *Look*, behind the name of the skin: it isn't installed, it needs a newer HomeDarts, its files didn't load, or it had an error. The console of the browser has the details, and the address where you can report them.
- **A skin stops the page.** Load it again: after the second time, HomeDarts leaves that version of the skin off until it gets an update. With `?homedarts_skin=standard` at the end of the address, a page starts without any skin.
- **Something is wrong, and you don't know whose fault it is.** Choose *Standard* under *Look*. If it is still there, please [report it to HomeDarts](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/new/choose); if it is gone, the author of the skin wants to know.

## Make your own

**Your first one?** [Your first skin in ten minutes](first-skin.md) goes step by step. This is what is behind it.

**Begin in the [playground](https://dennis-otto.github.io/homedarts-for-autodarts/playground/index.html):** a skin runs there already, in a game, beside its code. Change something, and you see it at once. Nothing to install, and nothing leaves the page.

<img src="images/en/playground.png" alt="The playground: on the left the scoreboard on a TV during a 501, the score of the player at the board large and glowing, below it buttons to play the game and to jump to a 180, a bust or a won leg; on the right the code of the skin with a field for each of its colors and buttons with ideas to try" width="760">

- **38 recorded games** play by themselves or move by move, and a button leads to each event: a 180, a bust, a life lost in Killer.
- **On a TV, a tablet, a phone and in a column,** or on all of them at once; light and dark, with long names, with the keypad, with less motion, with sound, in five languages, and with the new game screen over the game.
- **Your own files,** too: drop them onto the page, or let it follow a folder while you write in your own editor.
- **For an AI:** *Copy for an AI* takes the code, the rules and what is wrong along.

You need some HTML and CSS. A skin is one file of JavaScript, and this is a whole one:

```js
// The smallest skin: a name and a number for each side, in every game.
// Licence of this file: MIT-0.
(window.homedartsSkins ??= []).push({
  id: "first",
  name: "My first skin",
  version: "0.1.0",
  api: 1,
  issues: "https://github.com/your-name/homedarts-first/issues",
  colors: { background: "#101820", text: "#ffffff", muted: "#b8c4ce", accent: "#ffcc00", tile: "#22303c" },
  styles: `
    .wall { height: 100%; display: grid; grid-template-columns: repeat(auto-fit, minmax(22cqw, 1fr)); align-content: center; text-align: center; }
    .side { font-size: min(5cqw, 16cqh / var(--rows)); opacity: .6; transition: opacity .3s; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .side.up { opacity: 1; }
    b { display: block; font-size: 2.3em; line-height: 1.1; }
    small { display: block; min-height: 1.3em; font-size: .6em; white-space: normal; }
  `,
  scenes: {
    game: ({ game }, ui) => ui.html`
      <div class="wall" style="--rows: ${Math.ceil(game.sides.length / 4)}">
        ${game.sides.map((side) => ui.html`
          <div class="side ${side.up ? "up" : ""}" data-key=${side.key}>
            ${side.name} <b>${side.score}</b> <small>${(side.up || game.over) && game.note}</small>
          </div>`)}
      </div>`,
  },
});
```

[Save it](skins/homedarts-first.js), install it as [a single file](#install-a-skin) and choose it.

**See each change on your own board:** open the dashboard with `?homedarts_skin=live` at the end of its address, such as `http://homeassistant.local:8123/dashboard-darts/0?homedarts_skin=live`. This page looks every second whether a file of a skin in `www` has changed, shows it at once and says in a corner what became of it. Every other page stays as it is, and browsers keep a file of the folder `www` for a month: load such a page once with **Ctrl+F5**, on a Mac **⌘+Shift+R**, or change the address of the resource, such as `/local/homedarts-first.js?v=2`.

- **`id`** is the name by which dashboards know the skin. It never changes: lower-case letters, digits and hyphens.
- **`version`** stands in the console beside an error and in the address of the files, so a new version reaches every browser at once.
- **`issues`** is the page where people report what is wrong with the skin.
- **`api: 1`** is the interface that the skin is made for.

**For those who choose a look,** a skin can say more about itself. All of it is optional:

```js
  about: { en: "A dark hall with a crowd", de: "Eine dunkle Halle mit Publikum" },
  author: "Sam",
  from: import.meta.url,
  picture: "night.webp",
  needs: "2.24",
```

The page [Sound & show](scoreboard.md#sound-and-show) introduces your skin with it:

- **`about`** is one sentence about what people see, and **`author`** is who made it.
- **`picture`** is a file beside the skin, taken in the middle of a game: 16:9, some 640 by 360 pixels and less than 100 kB. The [check](#check-it) takes one for you, `501-tv.png`: make it half as wide.
- **`needs`** is the first version of HomeDarts that has all that the skin uses. An older one shows the standard look and says that it needs a newer HomeDarts.

[homedarts-chalk.js](skins/homedarts-chalk.js) is a skin to go on from: some hundred lines that draw every game on every screen, with the marks of Cricket, the numbers of Killer and a font of its own. Everything that a skin can use, with a comment for each part, is in [homedarts-skin.d.ts](skins/homedarts-skin.d.ts). Visual Studio Code reads it: put it beside your file, begin the file with `/// <reference path="homedarts-skin.d.ts" />`, and the editor completes the fields inside of `push({ … })` as you type.

**You work with an AI?** Give it [homedarts-skins.txt](skins/homedarts-skins.txt): the rules, the types, the examples and the state of every game in one file. Then say what you have in mind.

## A scene

`scenes.game` is a function. It gets the state of the game and returns what shows. The card asks it again after every dart.

**Three fields are enough for every game,** also for one that HomeDarts gets next year:

| Field | What it is |
| --- | --- |
| `game.sides` | What a scoreboard has a column for: each player, or each of the two teams, with `name`, `up` (throws now), `won`, `out`, `legs` and `sets` |
| `side.score` | The one big number: what is left in X01, points, lives in Killer. `null` where there is none, as in the bull-off |
| `game.note` | The words for the moment, in the language of the user: `T20 T19 D12`, the target `D16`, `Any double`, `Bust`. They belong to the side that is `up`, or once a training game is over, say how it went |

Everything else is there when you want it. A few of the fields:

- **`game.kind`** is the game, such as `"x01"`, `"cricket"` or `"killer"`, and each kind has fields of its own: `route` and `leaves` in X01, `rows` and `marks` in Cricket, `lives` and `number` in Killer, `scorecard` in Golf.
- **`game.aim`** has the beds to aim at next, for a board that you draw. **`darts`** has the darts in the board with the place where they landed.
- **`match`** has the format, the leg, who won, what the next dart can decide (`stakes`) and with which beds (`stakesBeds`). It is `null` in a training game.
- **`game.up`** is who throws, and `null` once the game is over. A scene that always shows somebody takes `match?.result?.winners[0]` then.
- **`visit`** has what the visit is worth in the game, whether it bust, and in `events` all that it did, such as a life that was lost. Say `visit.worth.words`: it is *6 marks* in Cricket, *1 stroke* in Golf and *26* in X01, in the language of the user. The `points` of the beds are 122 for six marks, and for three darts in Cricket that count nothing they can be more than 100.
- **`room`** is the size of the scene in pixels, and whether a keypad stands beside it.
- **`side.lead`** says from 0 to 1 how far a side is ahead, in every game alike: 0 is level or behind, 1 is five good visits. **`game.progress`** says from 0 to 1 how close the leg is to its end. So a picture can lean towards whoever leads and music can grow, without a rule of any game in your skin. Both change with a dart, and each leg begins with 0. [How they are worked out](how-it-works.md#how-a-game-stands)
- **`player.dart`** is the [little dart](tricks.md#your-own-dart) that the player has dressed: `color`, `face` and `hat`, what the evening does to it just now (`hot`, `plaster`, `sleepy`) and the cape that it has earned. Make it the hero of your scenes, or take only the color: without a choice, no two players of a game have the same.
- **`evening`** remembers what came before, over all games of the evening: who has won how many legs and matches (`players`), who leads (`leaders`), and the surprises (`tricks`) and big moments that this scoreboard has seen, each with who and how often, the newest last. For a finale, take `evening.tricks`: those are the figures that people know. `key` finds a player again for the whole evening, also a guest in another seat, and `lastVisit` says whether the evening still goes on. There is nothing to store.
- **`evening.meter`** is the [party meter](tricks.md#the-party-meter), from 0 to 1, and `evening.fever` says when the minute of its fever began and when it ends: in it, every surprise is golden. The card draws a line above your scene and lets its edge glow. With `draws: "meter"`, it leaves both to you: draw them from `state.evening`, and take from `heat` of the event `visit` what the last one has brought. Your own answer to `match_won` takes the place of the bow after the match.

- **`game.next`** is who throws after this visit, and **`game.maxPlayers`** how many can play: 4 in X01 and Cricket, 8 in the party games. A layout for that many always fits.
- **A dart with `dart.dead`** counts nothing: on a number of Cricket that nobody needs any more, or in the bull-off beside the one dart that each player has. Draw it grey. In the bull-off, `game.dart` says which one counts, and once there is another one, `game.note` says why it doesn't: `The first dart counts`.
- **`game.noteKind`** says what the note is about: `aim`, `bust`, `won` or `info`. **`game.shortNote`** is the same in few letters, `Bust` in place of `Bust: no final double`.

**The card keeps its title above and the darts of the visit with their sum below:** you don't need to draw them, and a scene can't reach them. Only [`colors`](#colors) can, also as a function of the game: the tiles turn red after a bust, for example. `visit(state, ui)`, a part of the skin beside `scenes`, can say a few words of its own there, such as `Birdie` in Golf; `null` leaves what the visit is worth. `guest(ui)`, a part beside it, words the button on the new game screen that adds a player without a name, such as `Play without a name`; `null` leaves `+ Guest`. A keypad stands beside the scene or below it.

What a scene returns:

- **`` ui.html`…` ``** makes HTML and makes every value safe that you put in. A name such as `<b>` stays a name. Lists go in as they are, and `null`, `undefined` and `false` are nothing. The card brings what shows up to date with it: elements that are the same stay, so transitions run. `data-key` ties an element to a player wherever it moves.
- **`null`** gives this game the standard look. Draw the games that you like, and leave the others.
- **A living scene,** for a canvas or animations of your own: [see below](#scenes-that-live).

`ui` has the words of the card as well: `ui.bed("BULL")`, `ui.target("any_double")`, `ui.number(57.3, 1)` and `ui.t("score_legs")` in the language and the number format of the user.

A scene is **sealed**: it has your styles and none of the page, and your styles reach nothing else. It fills a room that is a size container, so `cqw` and `cqh` are a hundredth of its width and height, on a phone as on a TV. It is a picture: it takes no taps, and screen readers get the game from the card in words.

These are real rooms, in pixels, alone and with the *Keys* or the *Board* of the keypad. Killer with eight players in the smallest one is the hardest picture of all:

| Screen | The scene alone | With *Keys* | With *Board* |
| --- | --- | --- | --- |
| Phone upright, in a dashboard | 344 × 430 | 344 × 430 | 344 × 430 |
| Phone upright, `full_height` | 360 × 580 | 360 × 270 | 360 × 110 |
| Phone on its side, `full_height` | 810 × 190 | 400 × 190 | 400 × 190 |
| Tablet upright, `full_height` | 780 × 880 | 780 × 650 | 780 × 170 |
| Tablet on its side, `full_height` | 1120 × 420 | 660 × 440 | 660 × 440 |
| TV, 1280 × 720 | 1220 × 350 | 720 × 380 | 720 × 380 |

A result above it, such as *Alex wins the match*, takes some 50 more: a phone on its side then leaves 810 × 140. A scene never gets less than 96 of height.

## The result of a training plan

`scenes.planResult` is a second scene, for what a [training plan](games.md#training-plans) brought. It gets a state of its own: `name` and `note` say in words which plan it was and how it ended, `steps` has a row for each step with its `value`, the `best` before it and `newBest`, and `next` says what to practise next. A scene for up to twelve steps always fits:

```js
planResult: ({ steps }, ui) =>
  ui.html`<div>${steps.map((step) => ui.html`<p class=${step.newBest ? "best" : ""}>${step.name} <b>${ui.number(step.value)}</b></p>`)}</div>`,
```

The card keeps its title and that sentence above the scene, and its buttons for the next training and a new game below it. Without this scene, or where it returns `null`, the result has the standard look in your colors.

In the [playground](https://dennis-otto.github.io/homedarts-for-autodarts/playground/index.html), *Training plan finished* shows one, and the idea *The result of a training plan* draws it in your first skin.

## Colors

`colors` alone is a skin. Twelve colors and two fonts, each one optional:

| Color | Where it shows |
| --- | --- |
| `background` | The ground of the whole card: a color, a gradient or a picture beside the skin |
| `text`, `muted` | Text, and secondary text |
| `line` | Frames and dividers |
| `accent` | What is chosen, and the player at the board |
| `tile`, `tileText` | The dart tiles, the keys and the buttons, and the text on them |
| `tileLine` | The line around the dart tiles and the score of the visit |
| `buttonLine`, `titleLine` | The line around the board status and the buttons at the top, and the one below the title |
| `titleTile`, `titleText` | The ground of the title on a pattern and the text on it, otherwise `tile` and `tileText`; `transparent` leaves the pattern in sight |
| `titleFont`, `tileFont` | The lettering of the title, and that of the darts and the score of the visit: the `family` of one of your `fonts` |

On a pattern, give `tile` as well: the card then lays it under its texts, so that they stay readable. The colors of the board status stay as they are.

`colors` can also be a function, `(state, ui) => ({ … })`: for colors that follow a setting of your skin, or the game. It holds for the whole card as well, so `state` is `null` wherever your scene draws no game, such as on the new game screen: write `state?.game.kind`.

## Scenes that live

Return an object with `mount()` in place of HTML, and draw by yourself:

```js
const night = {
  mount(root, state, ui) {
    const canvas = root.appendChild(document.createElement("canvas"));
    const pen = canvas.getContext("2d");
    return {
      update({ darts, room }, change, ui) {
        if (change.cause === "first" || change.cause === "size") Object.assign(canvas, { width: room.width, height: room.height });
        for (const event of change.events) if (event.type === "dart") { /* a dart flies in */ }
        ui.frame((time, delta) => { /* draw; return false when nothing moves any more */ });
      },
      destroy() {},
    };
  },
};
const scenes = { game: (state) => (state.game.mode === "x01" ? night : null) };
```

- **Return the same object** as long as the scene goes on. Keep nothing in it: `mount` runs once for each card, and again whenever the card comes back to the page.
- **`change`** says what led to the state: its `cause`, such as `dart`, `visit`, `correction` or `undo`, the `events` that are new, and whether to `animate`. After a correction, an undo or a pause, be there at once. Another `size` always comes by itself, before anything else that is new with it, so fit your canvas there.
- **`ui.frame`** draws with every frame while the scene shows, and rests while it is scrolled away. `update` comes first, so a new score is in the very next picture: draw it at once, and let it move afterwards. **`ui.signal`** ends your listeners and requests with the scene. **`ui.render`** brings an element up to date with `ui.html`.
- **`ui.after(700, blink)`** calls you once after so many milliseconds. Its clock stands still on a page that nobody sees and ends with the scene, so a scene that rests costs nothing. **`ui.room`** is the size of the place.

**A light that runs around a frame** is a dash of an SVG, as `@property` does nothing inside a scene. `ui.html` takes SVG as it takes HTML:

```js
const styles = `
  .ring { position: absolute; inset: 0; width: 100%; height: 100%; }
  .ring rect { fill: none; stroke: #ff7a00; stroke-width: 6; stroke-dasharray: 8 92; animation: run 2s linear infinite; }
  @keyframes run { to { stroke-dashoffset: -100; } }
`;
const ring = (ui) => ui.html`<svg class="ring"><rect width="100%" height="100%" pathLength="100"/></svg>`;
```

**HTML can move, too.** An element that is the same stays, so its CSS animation plays once. Give it a `data-key` that changes with the dart, and each dart brings a new one, which plays it again:

```js
const last = {
  game({ darts, visit }, ui) {
    const dart = darts.at(-1) ?? null;
    return ui.html`<div class="wall">
      ${dart && ui.html`<b class="hit" data-key="${visit.id}.${darts.length}">${ui.bed(dart.bed)}</b>`}
    </div>`;
  },
};
const styles = `
  .hit { animation: hit .4s; }
  @keyframes hit { from { transform: scale(3); opacity: 0; } }
`;
```

## Big moments

`moment` is a function as well. The card asks it at every big moment, such as a 180, a bust, a leg or the match, and what it returns lies over the scoreboard, which goes on below:

```js
const moment = (event, state, ui) => {
  if (event.type === "visit" && event.great === 3) return ui.html`<div class="big">${event.worth.words}!<small>${event.player.name}</small></div>`;
  if (event.type === "match_won") return ui.film("champion.mp4");
};
```

| You return | What shows |
| --- | --- |
| `` ui.html`…` `` | Your HTML over the card, for two and a half seconds. Animate it with CSS |
| `{ html, over, ms, sound }` | The same over the `"scene"`, the `"card"` or the whole `"screen"`, for longer, or with one of your `sounds` |
| `ui.film("180.mp4")` | A film or a picture beside the skin, over the whole screen, with its sound |
| `{ mount(root, state, ui) { … } }` | A moment that draws by itself, as a [scene that lives](#scenes-that-live), for a canvas or a 3D world |
| `null` | Nothing at all |
| `undefined`, or no `return` | The standard glow and confetti |

- **A great visit** says so itself: `event.great` is 3 for a 180 and for nine marks in Cricket, 2 from 140 points or seven marks on, 1 from 100 points or five marks, and else 0. Go by it, and write `event.worth.words`, not the `points` of the beds.
- **It comes behind the score.** Your scene draws the new state first, and your moment begins with the picture after it, so building something large costs nobody the score. The state that you get has it already.
- **You never have to end it.** The next dart does, a tap, an undo or the clock, and picture and sound fade out. Everything that you started with `ui.frame`, `ui.play` and `ui.signal` ends with it.
- **`ui.effects`** is `"full"` or `"light"`. With `light`, answer with a little HTML: somebody wants it calm, the device is slow or has no graphics card, or the large files aren't there yet.
- **`prepare(ui)`** gets the large files once for each page, behind the first picture of the game: `prepare: (ui) => ui.load("champion.mp4")`. Until it is done, `ui.effects` is `light`. If it returns a function, the card calls that once no scoreboard of the page needs them any more: a 3D world gives its memory back there.
- **`sounds`** has your sounds by their names, `{ cheer: "cheer.mp3" }`, or a function that makes one by code: it gives the bytes of a WAV. `sound: "cheer"` plays one with a moment, and `ui.play("cheer")` in what lives. Nobody hears one before the first tap on the scoreboard, and it gets quieter while the caller speaks. A hall that murmurs all evening is `ui.play("crowd", { loop: true, music: false })` in a scene that lives: it begins once the sound is on, and `volume(0.1, 2)` lets it hold its breath. A `loop` in a scene counts as music, for which HomeDarts keeps its own out: the ticking at the end of a match, the march and the band. With `music: false`, for a crowd or the rain, they stay in, and `music: true` gives a tune that plays once the room to itself, such as one for the walk-on. Music that goes along with the game has [a part of its own](#music).
- **`ui.room`** is the size of what lives there, as a moment over the whole screen is larger than the scene.
- **`highlight`** is an event of its own, for whoever wants a [replay](films.md#a-replay-from-a-camera): the clip of a camera is recorded, some seconds after the 180. It has the `player` and the `points` or the `checkout`. `ui.film(event.film)` plays it, also in a frame of yours; with `undefined`, the card plays it.
- **`ui.alone`** is `true` on a [second screen](films.md#a-second-screen), where no scene is to be seen. What your scene shows by itself needs a moment there.
- **`ui.quiet`** is `true` in the [quiet hours](speakers.md#voice-volume-and-quiet-hours) of a board. Your sounds and your music are softer then by themselves, and `ui.effects` is `light`. Keep your own lights dim, and let nothing flash.
- **`trick`** is a small surprise for everybody, such as three doubles or 26 once more: `event.trick` is its [name](tricks.md#the-tricks), `event.mood` says whether it cheers, jokes or teases, `event.timesAll` how often it has come this evening, so that a gag can grow, and `` ui.t(`trick_${event.trick}`) `` is its title in the language of the user. Chance and the [settings of the user](tricks.md#how-often) have decided already: what reaches you is wanted. Where you return `undefined`, the sticker of the card shows, so begin with the few that fit your world.
- **A player can have a nickname.** `player.nickname`, such as `Lightning Lisa`, is for the show: small beside or below the name, never in place of it. It is `null` for whoever wants none and for the bot, and has up to 32 characters, so measure it as you do a name.
- **A player can have a birthday.** `player.celebrates` is `true` for the evening: `` ${player.celebrates && ui.html`<i class=hat>🥳</i>`} `` beside the name is enough. Which day it is, no skin hears.
- **The bot has a name.** `player.name` is what every screen writes, such as `Nora (Bot)`, and `player.rival.name` is the first name on its own, such as `Nora`, for a line that somebody says. Always show that it is one: where `player.name` doesn't fit, draw `player.rival.name`, cut as much as it has to be, with a small sign of a robot at its end, and never half a bracket. For a person, `player.rival` is `null`.
- **The bot goes along with its players.** `player.rival` says who the bot is, whether it adapts and in which mood, whether it has just sped up or slackened, and whether it stands a step closer to the board; `player.bot` is the level that it plays now. While it is at the board in a party game, `game.aim` has the bed of its next dart alone, and in Killer and Gotcha, `rival.after` is the seat of the player whom it goes for. The events `bot_pace` and `bot_closer` tell when that changes: small ones, for a wink of your scene and no moment of their own.
- **A leg can have a last round.** Killer, Round the World and Gotcha carry `game.round` and `game.rounds` then, as they always do against the bot: say it once only three are left, as the card does in a banner. After a tie, `game.playoff` is true: the game stands still, and the highest visit wins: `side.shot` has the points of each. In Round the World, the targets in `side.done` decide after the last round, not the points in `side.score`: show them large in a leg with `game.rounds`.
- **A best of the board belongs to the visit or the leg that sets it.** `state.visit.events` has a `personal_best` beside the 180, so say both in one line and answer with `best: true`. Without that, the card shows a small line behind your moment. Once the next player is at the board, nobody is asked for a best any more.
- **The films of a user come first.** Somebody who has a [film for the 180](films.md) sees that one, with every skin.

## Music

A room without music gets quiet between two darts. `music` plays all evening long, and the card does what is hard about it. Give it your files and their tempo:

```js
  from: import.meta.url,
  music: {
    pieces: [
      { bpm: 118, parts: { calm: "calm.mp3", grow: "grow.mp3", full: ["full.mp3", "full-2.mp3"], win: "win.mp3" }, hooks: ["melody.mp3"] },
    ],
  },
```

**One file is enough,** `parts: { full: "tune.mp3" }`: the card makes the quieter levels from it, duller and softer. Every other part makes it better:

| Part | When it plays |
| --- | --- |
| `calm`, `grow`, `full` | In the first, the second and the last third of a leg. A great visit brings more of the band for a while, a bust takes some away, and after a 180 everybody plays for half a minute |
| `dark` | At the end of the leg that can end the match |
| `fill` | One bar before everybody plays after a 180, such as a roll of the drums |
| `break` | At the end of a leg that decides no match, or where the bot wins it. Without it, the next piece begins at once |
| `win` | For whoever wins the match, to its end |
| `hooks`, beside `parts` | Melodies without the band, which come over it now and then |

- **What the card does by itself:** every change waits for the next bar. The music gets quiet before the caller speaks, from the screen or from the speakers of the home, and before the dart that can win the match there is nothing but a heartbeat. A match has music from its first moment on, also after a rematch. Between two legs it goes on softly, in the statistics and on the new game screen as if it came from next door, and after three minutes without a dart it fades out. Each leg has the next piece.
- **`bpm`** has to be exact, or the changes come beside the beat. A bar has four beats; say `beats: 3` for a waltz. Cut each part to 1, 2, 4, 8, 16 or 32 whole bars. What rings on behind them may stay in the file, for up to a bar, and `bars: 8` says where it begins if the card can't tell.
- **How loud:** bring every file to about −18 LUFS. The card plays it some 9 dB below that under a game, and users set the rest themselves. Listen to it on a tablet as well: its small speaker plays next to nothing below 300 Hz, so a calm part with nothing but a bass is silence there.
- **Lists** keep it fresh: of `["full.mp3", "full-2.mp3"]`, another one plays each time.
- **The band can answer the darts,** with `answers: { note: "note.mp3", tones: [[0, 3, 7], [-2, 2, 5]], roll: "roll.mp3" }` beside `parts`. Each dart that sticks gets three tones of its bar, a bust stops the band like a record for two seconds, and after two triples the drums of `roll` go round until the third dart, if it can still make 140 points or seven marks. Training games, Killer, Golf and Baseball count neither and have no roll. `tones` are in semitones from the note, for each bar of `calm`, `grow` and `full` those that fit it.
- **How much of the band plays,** you can say yourself with `level(state, ui)` beside `pieces`: it returns `"muffled"`, `"calm"`, `"grow"`, `"full"`, `"dark"` or `"heart"`, and nothing where the card knows best. Whatever it returns, the heartbeat stays before the dart that can win the match, and after a minute without a dart the music is `"muffled"`, as if it came from next door.
- **In a scene or a moment that lives,** `ui.music.cue("drop")` asks for all of the band in the next bar, `"break"` for the end of a leg, and `"hush"` for silence until the next dart. Over the heartbeat, only `"hush"` does something. `ui.music.beat` says when the next beat comes, `{ bpm, next, count }`, with `next` in the time of `ui.frame`: let your lamps flash with it. It is `null` while no band plays.
- **Sounds of your own beside it:** `ui.music.state` is `"on"` where the music plays or will with the first tap: leave out your own music and heart. With `"off"`, somebody wants none: play no other. With `"none"`, this screen can't have it: quiet music of your own may come back. Take any other word as `"off"`.
- **Not everybody hears it.** Users switch it off or set it lower for each screen, a calm evening has none, and neither has an old tablet, a TV with Cast, a browser that saves data, or somebody who has every dart called. If your skin had a switch for its music before, `setting: "music"` beside `pieces` names it, and it still turns the music off. So nothing that matters may be only in the music.
- **A mistake costs the music alone.** A file that is missing, a wrong `bpm` or a function that fails never stops the game: the console says what is wrong.
- **`ui.play` stays** for everything else. In a skin with `music`, a loop such as a crowd is no music, unless it says `music: true`: then the band makes room for it.

[homedarts-groove.js](skins/homedarts-groove.js) is an example that needs no files: a function makes each part.

## Pages

`pages` are pages of your own over the whole scoreboard, such as the rules, a look back at the evening or a quick start for a party. They get taps, which a scene doesn't:

```js
const pages = {
  rules: {
    name: { en: "Rules", de: "Regeln" },
    mount(root, state, ui) {
      ui.render(root, ui.html`<h1>${state?.game.name ?? "HomeDarts"}</h1><button data-close>OK</button>`);
    },
  },
};
```

- **`name`** gives the page a button in the [menu](scoreboard.md#the-menu-at-the-top) of the scoreboard, the first one there, or at its top with `menu: false`. Without one, only `ui.open("rules")` in another page opens it.
- **`intro: true`** opens the page with every new game. It goes with the first dart, so nobody has to close it to play.
- **`outro: true`** opens the page once a game is over, such as for the next game of a party. It goes when that starts. Without a ground of its own, the result shows through.
- **`newGame: true`** opens the page in the place of the new game screen: for a tap on *New game*, here or on the card *Live*, and by itself a while after a game. One that opened by itself goes with the next dart, and each goes when a game starts elsewhere, also where it has led to another page of yours. Only the new game screen of HomeDarts has tournaments and ends a game, so give your page a button with `ui.newGame()`, which opens it. It also opens where your page fails.
- **`mount`** can return `{ update(state, ui), destroy() }`. `state` is `null` while no game is being played. It may be `async`, but draw something at once: a page that is still empty after three seconds counts as failed and goes.
- **A button with `data-close`** closes the page, as `ui.close()` and Escape do. A touch screen has no Escape, so nobody may be caught before a page: one without a `data-close` that shows gets a ✕ of the card in a free corner after three seconds, and an introduction after ten.
- **`ui.start({ game: "killer", players: ["Alex", "Sam"] })`** starts a game, for a tap, or after a countdown that everybody sees and can stop. `starts: [501, 301]` gives each player a start score of their own in X01, and the rules of the game, such as `out: "double"`, are those of its `options`; those that you leave out stay as the last game had them. `bot: 55` seats the bot with that average, and `bot: "adaptive"` the one that adapts to its players; it keeps its name when the same players play the same game again. It ends no game that is being played unless you add `replace: true`; ask before. Where the board refuses, the new game screen says why. It also opens with more players than the game has seats, and shows who would sit out.
- **`ui.games()`** are the games that the board offers, without those that the user has left out, each with its `name`, its `group`, how many can play it and its `options`: the rules that fit it, as `{ key, name, value, usual, values }`, and half a sentence `about` each value for somebody who doesn't know darts. `ui.start({ game, players, [key]: value })` plays by one. **`ui.people()`** are the players with their averages, those at home first. **`await ui.nicknames(["Alex", ""])`** are the [nicknames](tricks.md#nicknames) of the players of a new game, also of a guest without a name, and with `{ roll: 0 }` the first of them gets another one, once for each click in your page. **`ui.lastGame()`** is the last game with its players and rules, in the form that `ui.start()` takes: `ui.start({ ...ui.lastGame(), game: "cricket" })` plays another one with the same people.
- **`ui.arrange("shuffle", { players })`** draws the order. With four, the bot included, `"partners"` changes who plays with whom, so that after three games everybody has played with everybody, and whoever has waited longest to begin a game does; `"even"` makes the teams as even as they get. It returns the `players` for `ui.start()`, with `teams: true` for two teams. Where somebody starts from a score of their own, give it the `starts` as well and take both from it, so that each score stays with its player: `const { players, starts } = ui.arrange("shuffle", ui.lastGame())`. Besides, `pairs`, `averages` and `unknown` say who plays with whom, how even that is and who has no average yet.

## Settings, fonts and files

- **`settings`** is a list of what users can choose: `select`, `switch`, `number`, `text` or `color`. The card editor shows them, and so does [Sound & show](scoreboard.md#sound-and-show) on the scoreboard. `ui.settings` has their values. An `id` has up to 64 lower-case letters, digits and `_`, and a text as a value up to 200 letters. A setting that is broken is left out, and the others stay.
- **`fonts`** loads fonts that lie beside the skin, each once a scene has text in it, as *Chalk* does. A font has a licence: put its text beside it. `@font-face` in `styles` does nothing.
- **`pictures`** has your pictures of the games for the new game screen, by the names of the games: `{ 501: "501.svg", killer: "killer.png" }`, with `from: import.meta.url` beside `id`. Each is a square of 200 by 200 pixels or a drawing, without words, as the name stands beside it. Make one or all of them: a game without one keeps that of the card, which takes a tint of your `accent`. A picture [may move](#a-picture-that-moves).
- **`shape`** is the width of a scene divided by its height, where the card has no height of its own.
- **`rest`** is where the small sticker of a [trick](tricks.md) may rest over your scene, so that it covers no score: `{ x: 0.62, y: 0.7, width: 0.36, height: 0.26 }` is a place in the lower right corner, in parts of the scene from its upper left corner. As a function, it follows the game and `state.room`, such as for a screen that stands upright. A sticker is a quarter wider than high, and one that is as high as a quarter of the shorter side can be read from the line. Without `rest`, it lies in the middle at the bottom, whatever is there.
- **A large skin** pushes a few lines and names the file with the rest: `from: import.meta.url, file: "arcade-parts.js"`. The card loads it once somebody has chosen the skin. That file exports its parts by their names, such as `export const scenes = { … }`.
- **`ui.file("board.svg")`** is the address of a file beside the skin, always that of its version. Like every other file beside it, it needs `from: import.meta.url` beside `id`. For another module, use `import(ui.file("killer.js"))`: browsers keep the file of a plain `import` for a month, also after an update.
- **All files lie side by side,** without folders: the Marketplace brings only the files directly in `dist/`.
- **You write in many modules?** Join them with a bundler, such as esbuild or Rollup, into the one file that `file` names. So an update brings all of them at once.

### A picture that moves

The picture of a game may move, on the new game screen and on a wall of games of your own:

```js
const pictures = {
  501: "501.svg",
  killer: { still: "killer.webp", moving: "killer.mp4" },
};
```

- **`still`** is there at once, and `moving` takes its place once it has loaded. The still one stays where somebody wants less motion or the light effects, on a device that was too slow for a big moment, and on a phone that saves its battery. So give both the same shape, and make the still one good alone. Where it doesn't come within five seconds, that of the card shows meanwhile.
- **`moving`** is a film without sound, which runs in a loop, as MP4 or WebM, or a GIF, an animated WebP or AVIF. A film often has a tenth of the size of a GIF. MP4 plays everywhere, also on an old iPad. A few seconds and 400 by 400 pixels are enough.
- **Keep the files small:** up to 100 KB for a still picture, up to 1 MB for a moving one, and up to 10 MB for all that move. *Check my skin* names the ones that are too large.
- **No more than three flashes a second,** in a picture as in a moment: faster ones can give people with epilepsy a seizure.
- **Six move at once,** as many as an old tablet carries. The chosen and the touched game come first, the others take turns, and what nobody sees stands still.
- **One file alone works as well,** a GIF, or a WebP, AVIF or PNG that moves: `killer: "killer.gif"`. It shows once all of it has loaded, takes turns like the others, and whoever wants less motion sees its first picture. Nothing stops an SVG that moves, unless you name it as both: `killer: { still: "killer.svg", moving: "killer.svg" }`.
- **On a page of your own,** `ui.picture("killer")` gives the picture with all of this, or that of the card where you have none: `` ui.html`<button data-game="killer">${ui.picture("killer")} Killer</button>` ``. It is as wide as its place, and your `styles` give it a size: `homedarts-picture { width: 160px; border-radius: 16px; }`.

[ffmpeg](https://ffmpeg.org) makes both of a GIF:

```sh
ffmpeg -i killer.gif -an -vf "scale=400:400,format=yuv420p" -movflags +faststart killer.mp4
ffmpeg -i killer.gif -frames:v 1 -vf "scale=400:400" killer.webp
```

## Check it

**Check my skin** in the [playground](https://dennis-otto.github.io/homedarts-for-autodarts/playground/index.html) draws every move of all games, on four screens, with long names, in every language, with each setting and with a game that doesn't exist yet. It says what it finds in words, each with a button that shows the place: a text that is cut off, `undefined` where a name should be, a name that gets into the page as HTML, a file from the internet, a picture of a game that doesn't load or that is far too large, music that has odd bars or is far too loud, a page that nobody can close on a touch screen, a timer that goes on when the scoreboard is gone.

The same check runs in a terminal, for you and for your AI. It needs Node.js 22 and an installed Chrome, Edge or Chromium, and your files stay on your computer:

```sh
curl -O https://dennis-otto.github.io/homedarts-for-autodarts/playground/check-skin.mjs
node check-skin.mjs dist
node check-skin.mjs dist --pictures pictures
```

- **`--pictures`** also takes seven pictures, for your readme or for an AI that wants to see what it made. Their names stay: `501-tv.png`, `cricket-tv.png`, `killer-tv.png`, `count-up-eight-tv.png`, `501-phone.png`, `cricket-tablet.png` and `around-the-clock-column.png`.
- **`--json`** gives the findings to a program. The exit code is 1 when something is to be repaired.

**Your skin draws 3D?** Without a graphics card, as on a runner of GitHub, `ui.effects` is `"light"`, and the check sees your skin as such a device does. It says so at its end. The full show is checked on a computer that has one.

**Other devices have other fonts.** What just fits on Windows can be cut off on Linux or on a tablet, as its letters are wider. Leave a tenth of the width free, or bring [a font](#settings-fonts-and-files) along.

## Test it

[homedarts-fake-ui.mjs](skins/homedarts-fake-ui.mjs) is a stand-in for `ui`, so that a scene draws in Node, without a browser:

```js
import assert from "node:assert/strict";
import test from "node:test";
import { fakeUi } from "./homedarts-fake-ui.mjs";
import { scenes } from "../dist/arcade-parts.js";

test("a name stays a name", () => {
  const sides = [{ key: "1", name: "<b>", up: true, score: 501 }];
  const { html } = scenes.game({ game: { kind: "x01", sides, note: "" } }, fakeUi());
  assert.match(html, /&lt;b&gt;/);
});
```

The states of all games, also with eight players, are in [homedarts-skins.txt](skins/homedarts-skins.txt). What you export for your tests alone, call `_draw` or so: with `_` in front, the card says nothing about it.

## Publish it

**The [template for skins](https://github.com/Dennis-Otto/homedarts-skin-template) does all of this for you,** in your browser and without Git: a repository of your own with the check, a readme with pictures and a button that publishes. By hand:

1. Create a repository on GitHub, such as `homedarts-arcade`, with a readme that has a picture.
2. Put the files into a folder `dist/`, the first one with the name of the repository: `dist/homedarts-arcade.js`. That is where the Marketplace looks for it; another name needs `"filename"` in `hacs.json`. If you rename the repository later, rename the file with it, or nobody gets an update any more.
3. Add `hacs.json` with `{ "name": "Arcade for HomeDarts", "homeassistant": "2026.8.0" }`.
4. Choose a licence that lets others use it, such as MIT, Apache-2.0, GPL-3.0 or AGPL-3.0. The examples here are MIT-0: take what you like, without a word about it. Only the font of *Chalk*, Kalam by the Indian Type Foundry, has a licence of its own, the [SIL Open Font License](skins/kalam-OFL.txt): pass it on with the font.
5. Create a release. People then install the skin [with its address](#install-a-skin).

**Two steps of a workflow check every change,** as the template has them. The findings stand in the summary of the run and at their lines in a pull request:

```yaml
- run: curl -fsSO https://dennis-otto.github.io/homedarts-for-autodarts/playground/check-skin.mjs
- run: node check-skin.mjs . --pictures pictures
```

**Let people try it before they install it,** with a link to the playground and the name of your repository, such as `https://dennis-otto.github.io/homedarts-for-autodarts/playground/index.html?repo=your-name/homedarts-arcade`. It is the code of somebody else, so the page asks before it runs, and keeps it away from everything else and from the internet. For you, it is the shortest way as well: what you change there stays in your browser, *Copy the code* and *Open this file on GitHub* bring it into your repository, and *Load it again* shows what is there now.

Only take pictures, fonts and logos that you may pass on.

## What you can rely on

- **Everything that [homedarts-skin.d.ts](skins/homedarts-skin.d.ts) names keeps its name and its meaning** as long as `api` is 1. New fields, events and games can come at any time. Return `null` for a game that you don't know, or draw it with the three fields.
- **What isn't in that file isn't promised,** even if you find it: classes, elements, entities.
- **A new `api` comes only with a major version of HomeDarts,** which then runs the old one for six months more.
- `scenes`, `colors`, `rest`, `moment`, `prepare`, `sounds`, `music`, `pictures`, `pages` and the `evening` of a state are new and can still change until the first skins have run with them through one release.
- **A mistake costs nobody the game:** the card shows the standard look in its place, and says in the console what is wrong and where.
