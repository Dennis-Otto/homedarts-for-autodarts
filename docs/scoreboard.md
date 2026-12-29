---
description: "A scoreboard on a tablet or TV next to the board: the score readable from the oche, checkout routes, a caller, tournaments and a leaderboard."
---

# Scoreboard at the board

[← Documentation](README.md) · [Deutsch](scoreboard.de.md)

A tablet or a TV next to the board turns your darts room into a stage: the score large enough to read from the oche, the checkout route of the player at the board, the next game or a whole tournament chosen right there, a caller, and between games a leaderboard. Everything runs in Home Assistant; the screen only needs a browser.

<img src="images/en/scoreboard.webp" alt="Animation: the scoreboard during a 501 match. The turn passes between Alex and Sam after every visit, and Alex checks out 141 with T20 T19 D12 to win the match" width="760">

**On this page:** [What you need](#what-you-need) · [Set up the screen](#set-up-the-screen) · [The menu at the top](#the-menu-at-the-top) · [Full screen](#full-screen) · [On a TV with Home Assistant Cast](#on-a-tv-with-home-assistant-cast) · [Landscape, portrait and TV](#landscape-portrait-and-tv) · [Choose the next game](#choose-the-next-game) · [During the game](#during-the-game) · [Correct and enter darts](#correct-and-enter-darts) · [Tournaments](#tournaments) · [Sound and show](#sound-and-show) · [The caller](#the-caller) · [Between games: idle mode](#between-games-idle-mode) · [After an update](#after-an-update) · [Stream overlay](#stream-overlay) · [Tips](#tips) · [If something is off](#if-something-is-off)

## What you need

- **A screen with a browser:** a tablet on the wall, a TV with a browser or a small PC, an old phone. Any of them works whose browser opens your Home Assistant and is [recent enough](#browsers), and a TV with a Chromecast [through Home Assistant Cast](#on-a-tv-with-home-assistant-cast).
- **A Home Assistant user for the screen.** A user of its own, without administrator rights, keeps the screen from changing your settings. The screen shows the dashboard in that user's language: English, German, Dutch, French or Spanish, other [languages](README.md#languages) in English.
- **The integration's cards,** which load by themselves. There is nothing to install on the screen.

### Browsers

The cards are made for **Safari 16.4** and newer (iPhone and iPad from iOS and iPadOS 16.4), **Chrome, Edge and the Android System WebView 111** and newer, and **Firefox 121** and newer. A browser that updates itself is always among them, and so is a kiosk browser such as Fully Kiosk Browser while the Android System WebView, which it shows the page with, gets its updates from the Play Store.

An older browser, such as that of an iPad that ends at iPadOS 15 (iPad Air 2, iPad mini 4), of an Android tablet whose WebView no longer updates or of an older Chromecast, whose browser comes with its firmware, still shows the cards, in plain colours without their tints; where a tint shows who is at the board, such as a Cricket column, the name takes the accent color there, with a bar. Such a browser lacks the container queries that the cards fit themselves to the screen with, so the cards do the same there with a few lines of their own: the scores fill an old tablet or the TV of an older Chromecast as they fill a newer screen. Before you mount an old tablet on the wall, open the scoreboard on it once; on Android, *Settings → Apps → Android System WebView* shows the version of the WebView.

## Set up the screen

1. **Create the dashboard.** Go to **Settings → Dashboards → Add dashboard → HomeDarts**. The [automatic dashboard](cards.md#automatic-dashboard) has a *Scoreboard* view that shows the [scoreboard card](cards.md#scoreboard-card) across the whole screen.
2. **Open the view on the screen.** Sign in as the screen's user and open the dashboard's *Scoreboard* view. Its address ends in `/scoreboard`, with several boards in `/scoreboard-1`, `/scoreboard-2` and so on; bookmark it or put it on the home screen of the tablet.
3. **Go full screen.** Tap **Menu** at the top right of the scoreboard, then **Full screen**: the bars of the browser, Home Assistant's header and its sidebar disappear, and the screen stays on while the scoreboard fills it. The same button, Escape or a double tap leaves full screen again. [Full screen](#full-screen) says which browsers keep the screen on, and what helps in the others.
4. **Switch on what you like.** Select the pencil at the top right of the dashboard, on a phone its menu (⋮) → **Edit dashboard**. The [caller](#the-caller) waits in the menu from the start. In the section *Scoreboard view*, switch on the [keypad](#correct-and-enter-darts), and choose the games of the [new game screen](#choose-the-next-game) and the panels of [idle mode](#between-games-idle-mode); the dashboard stays automatic and gets the views of later releases. For every other option, build a view of your own: a view in panel mode with the scoreboard card and `full_height: true`, or choose **Take control** in that editor's menu, which turns the dashboard into one you edit yourself:

```yaml
type: custom:homedarts-scoreboard-card
full_height: true
caller: true
lobby_games: ["301", "501", cricket, killer, around_the_clock]
idle_after: 300
idle_panels: [leaderboard, today, last_match, clock]
```

The [card guide](cards.md#scoreboard-card) lists every option.

## The menu at the top

What you need now and then waits behind one button, **Menu** at the top right of the scoreboard, so that the scores have the room and the top stays calm: the [caller](#the-caller), [Sound & show](#sound-and-show), [full screen](#full-screen), the [films](films.md) and the [pages of a skin](skins.md#pages). Below them stands what you can do with the game that is on, and how it is played, with a link to all of its rules.

<img src="images/en/scoreboard-menu.png" alt="The open menu of the scoreboard on a landscape tablet, over a game of 501 between Alex and Sam: Caller, Sound & show and the pressed Full screen, below them the group Game with Take a player out and End game, and how the game is played. The button of the menu has a small speaker that is crossed out, as the caller is off; New game stays beside it" width="760">

**The game that is on** has a group of its own there, for everybody who can start a game on this scoreboard. Each of the three takes a second tap:

- **Take a player out**, when somebody stops playing: tap it, and then the player twice. The others play on, in a match as in a tournament; [what counts then](games.md#a-player-leaves). With only two, or in a team match, nobody can leave: then it says so, and *End game* is the way.
- **Undo last visit** does the same as a tap on *Last* beside the darts, and is only there while the visit [can be taken back](games.md#corrections-and-darts-entered-by-hand).
- **End game**, or **Stop tournament**. Finished legs count, an unfinished leg or match doesn't, and a tournament ends without a winner; [what stays](games.md#end-a-game).

And about the menu itself:

- **One tap away as before:** **New game**, the keypad's switch and the 👎 for a saying of the caller stay at the top.
- **The caller at a glance:** a small speaker on the button says whether he is on, crossed out when he isn't. Without the caller, it is the sound of the films. An orange dot on the button, and in the menu on what it is about, says that a film needs a look or this device has no voice.
- **It gets out of the way:** a tap beside the open menu only closes it and presses nothing below it. Escape closes it as well, and with a keyboard or the remote of a TV, Enter opens it. Whoever leaves it open sees the scores again with the next dart, half a minute after the last tap in it.
- **The first time,** a line at the top says once on each screen what waits there, before a game and never over one.
- **Your choice:** `menu: false`, or *One Menu button* in the card editor and in the section *Scoreboard view* of the [automatic dashboard](cards.md#automatic-dashboard), switched off, brings each button back to the top. On a TV [through Home Assistant Cast](#on-a-tv-with-home-assistant-cast), where nobody taps, there is no menu.

## Full screen

**Menu → Full screen** at the top right of the scoreboard puts the scoreboard alone on the screen, from edge to edge: without the bars of the browser, without Home Assistant's header and sidebar. The scores take the whole height, as with `full_height`, and the button stays pressed. The button, Escape or a double tap on the scoreboard leaves full screen; a tap on one of its buttons, such as those of the keypad, never counts as half of a double tap.

<img src="images/en/scoreboard-fullscreen.png" alt="The scoreboard in full screen on a landscape tablet, without Home Assistant's header and sidebar: 501, Alex at the board with 301 left after a T20, Sam with 417, and at the top right New game and the button of the menu, with a crossed-out speaker for the caller that is off" width="760">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/fullscreen-dark.png">
  <img src="images/en/fullscreen-light.png" alt="How the scoreboard keeps the screen on in full screen: A tap on the full-screen button puts the scoreboard alone on the screen, without the bars of the browser and the header and sidebar of Home Assistant. Where the browser lets a page hold the screen on, the screen stays on: Chrome, Edge and Firefox do at every address, Safari only at an https:// address. When the tablet shows another app, the scoreboard lets go, and it holds the screen on again when the page shows. Where the browser can't, a hint says once to switch off the screen timeout of the tablet. The button, Escape or a double tap leaves full screen and lets the screen sleep." width="560">
</picture>

- **The screen stays on** while the scoreboard fills it, and may sleep again after that or while the tablet shows another app. The card has two ways to do it. At an address that starts with `https://`, it asks the browser for a screen wake lock. Browsers give that to no page at an address that starts with `http://`, so there the card plays a video of its own, which holds the screen on just the same: a single dark picture, two pixels wide and see-through. It has no sound, so the caller and your music stay as they are, and it comes from no other server.

    | Browser | At `https://` | At `http://` |
    | --- | --- | --- |
    | Chrome, Edge and others made of Chromium, such as Samsung Internet; the Companion app on Android | yes | yes |
    | Firefox | yes | yes |
    | Safari; every browser and the Companion app on an iPhone or iPad | yes | no |

    We have tried the video on Linux, with Chrome 161 and Firefox 162. For Android we only know it from the source code of Chromium. If a screen of yours goes dark all the same, do what the next point says, and [tell us](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues).

- **Where the browser can't,** the scoreboard says so once, with a link to this section. Switch off the screen timeout in the settings of the tablet, at least while it is on the charger, or open the view in a kiosk browser that keeps the screen on. The Android Companion app can also keep the screen on by itself, with a setting under *Companion app* in its settings. Safari would count only a video with a sound, and that would stop the music of another app on the iPad, so the card has none for it.
- **A kiosk of your own,** such as a small Linux computer behind the TV, needs the tap on **Menu → Full screen** too, once after each start: the full screen that the browser starts in by itself doesn't count. To keep the screen on without a tap and whatever it shows, switch off the screen saver and the power saving of the screen in the script that starts the browser. With X11, these are two commands, which hold until the next start:

    ```sh
    xset s off
    xset -dpms
    ```

    With Wayland, the settings of the desktop do that.

- **Where the button shows:** in every browser that lets a page go full screen, such as Chrome, Edge, Firefox and Samsung Internet on a tablet, a computer or a phone, and Safari on an iPad. Where the browser gives a page no full screen, as on an iPhone and in a page that an iPad opens from its home screen, the same button fills the page instead: Home Assistant's header and sidebar disappear, and the bars of the browser stay where it has any. That takes Safari 17 or newer. The TV of [Home Assistant Cast](#on-a-tv-with-home-assistant-cast) and the [stream overlay](#stream-overlay) have no button either, as they fill their screen anyway.
- **On an iPad,** the home screen or the Companion app suits a game best, see [the ways to play on an iPad](#the-ways-to-play-on-an-ipad).
- **Your choice:** `fullscreen_button: false` hides the button, and `keep_awake: false` leaves the screen to the settings of the tablet. Both are in the card editor and in the section *Scoreboard view* of the [automatic dashboard](cards.md#automatic-dashboard).

### The ways to play on an iPad

What you want at the board is the scoreboard alone on the screen, which stays there while you tap and scroll through a whole evening. The iPad has several ways to open Home Assistant, and they differ in that:

| Way | What you get |
| --- | --- |
| **The Companion app, or an icon on the home screen, with the full-screen button** | The scoreboard alone on the screen. Scrolling, quick taps on the keypad and turning the iPad leave it there. The best way to play. |
| **The same without the button** | No bars of a browser, but Home Assistant's header and sidebar take their room. |
| **Safari with the full-screen button** | The scoreboard alone on the screen, with Safari's ✕ in its top left corner. A quick swipe down ends full screen, which happens easily on the long new game screen, and quick taps on the keypad can bring up Safari's warning about typing in full screen. A page can prevent neither. |
| **Chrome with the full-screen button** | The same ✕ and the same warning, as Chrome on an iPad runs on the engine of Safari. |
| **Safari or Chrome in a tab** | The bars of the browser, and Home Assistant's header and sidebar, take their room. |

For an icon on the home screen, open Home Assistant in Safari, tap **Share** and then **Add to Home Screen**. The screen stays on by itself only at an address that starts with `https://`; otherwise set **Auto-Lock** in the settings of the iPad to **Never** while you play.

## On a TV with Home Assistant Cast

A TV with a Chromecast, or a Google Nest Hub, shows the scoreboard without a browser of its own: [Home Assistant Cast](https://www.home-assistant.io/integrations/cast/#home-assistant-cast) puts a dashboard on it, and the cards load there by themselves.

1. **Reach Home Assistant over HTTPS.** Cast needs an address of Home Assistant that starts with `https://`, such as the one of Home Assistant Cloud.
2. **Cast the view.** Open [cast.home-assistant.io](https://cast.home-assistant.io) in Chrome on a computer or an Android phone in the network of the TV, connect your Home Assistant, choose the TV, then the HomeDarts dashboard and its *Scoreboard* view. Or let an automation cast it, for example when a game starts, with the action of the [Google Cast](https://www.home-assistant.io/integrations/cast/) integration:

    ```yaml
    action: cast.show_lovelace_view
    data:
      entity_id: media_player.living_room_tv
      dashboard_path: dashboard-darts
      view_path: scoreboard
    ```

    `dashboard_path` is the first part of the dashboard's address after the host, `view_path` the last part of the view's address.

3. **Play as usual.** The TV shows the dashboard; start games, enter darts and choose the next game at the board, on a phone or a tablet. The TV leaves out the keypad, which nobody taps there, so the scores take the whole screen. The [caller](#the-caller) starts with a tap on the screen, so the TV stays silent: choose a [speaker of your home](speakers.md), and the caller, the crowd and the films come from there.

[How the cards reach the TV](cards.md#home-assistant-cast), with the lines for resources in YAML.

## Landscape, portrait and TV

The scoreboard adapts to the shape of the screen. With `full_height: true` it is exactly the screen below the toolbar: a banner, the visit or the keypad make the numbers and tables smaller instead of pushing the page past the screen, so nothing needs scrolling, from a small 800 × 480 display to a TV. On a phone it leaves room for the browser's address bar, and in the companion app for the status bar and the home indicator.

- **Landscape tablet or TV:** the best choice for X01 and the party games, whose player tiles sit side by side. A party of five to eight stands in two rows as even as they can be.

    <img src="images/en/scoreboard-teams.png" alt="The scoreboard on a landscape tablet: a 501 team match of Alex and Kim with 45 left against Sam and Lea with 216" width="760">

- **Portrait tablet:** fine for Cricket, whose chalkboard is tall, and for X01: two players stand one above the other, three or four two by two, and the scores use the height of the screen.

    <img src="images/en/scoreboard-portrait.png" alt="The scoreboard on a portrait tablet: the Cricket chalkboard of Alex and Sam with T19 as the next target and the current visit along the bottom" width="400">

- **Phone:** everything fits one screen, upright or on its side. Where the keypad or the board to tap leaves a tile too little height, the name and the score share one line, so all scores stay in sight; on its side, the keypad takes the right half of the screen, below one row with the title and the buttons, and the new game screen keeps the game being played and the start to one line each, so that the games are in sight at once. To [correct a dart](#correct-and-enter-darts), the board opens zoomed in, with a loupe under the finger.
- **Touch monitor:** on a 24 or 27 inch touch screen beside the board, every button is large enough for a finger, also with a mouse plugged in, and the board to tap has the loupe and the two-finger zoom of a phone.
- **Distance:** every tile fills itself: the score is as large as its tile allows, and the name, the checkout route, the legs and the average grow with it, so they read from the oche too. All tiles of a game use the same sizes, and a long name takes two lines instead of making the others small. The bigger the screen, the farther away it reads, so a TV also serves the people watching. Are the average or the marks still too small for you? Make them [large or very large](#large-details), also for this one screen alone.

## Choose the next game

After a match, **Rematch** beside the result plays it once more with one tap: the same game, players and settings, and the player whose name the button says begins, the next one in the order. After a game of one player it says **Play again**. A bot keeps throwing after the players, and with a bull-off the bull decides who begins.

For another game, tap **New game** below the score between games, or at the top right during a game. The screen also opens by itself a few seconds after a training game or a party game ends, with the last choice ready; a dart thrown instead closes it again. `lobby_after` sets how many seconds that takes, and `0` keeps the result on the screen instead. What a [training plan](games.md#training-plans) brought stays for at least a minute. On the *Live* view of the [automatic dashboard](cards.md#automatic-dashboard), **New game** below the visit opens it too, from a phone in the hand for example. A game that starts elsewhere, by voice, by an automation or on another screen, closes it too, also when you opened it yourself.

Beside **New game**, one tap starts the training for [your weakest skill](statistics.md#are-you-getting-better), once it is known, or the [plan of the day](games.md#training-plans). While a plan runs, the header says which step you are on, and **Skip** and **Stop** below the score leave the step or end the plan, each after a second tap.

<img src="images/en/lobby.webp" alt="Animation: on the tablet, New game opens the screen, Cricket is chosen, Sam joins Alex, the legs to win a set go up to three and the game starts on the scoreboard" width="760">

1. **Game:** X01, the Cricket games, the party games and the training games, grouped, each with a small picture of what it is about. A [skin](skins.md) can bring pictures of its own, or a [page of its own](skins.md#pages) in the place of this screen. `lobby_games` limits the choice to the games you play. Below the games, *How to play* explains the chosen game in a sentence or two, for guests who have never played it, and *All rules* opens its rules on the documentation website.
2. **Players:** tap a name to add the player, ▲ and ▼ to change the order, ✕ to remove them; *Shuffle* draws the order. Players [linked to a person](statistics.md#players-and-persons) who is at home come first, with their picture. Type a new name, or add a guest without one. Four players of X01 or Cricket, the bot included, can play as [*Two teams*](games.md#teams), and the screen says who plays with whom. In X01, the Cricket and the party games, **+ Bot** seats the [bot](games.md#playing-against-the-bot) after the players, and below them you choose who it is: one that adapts to you, or a player from *First time ever* to *Pro*. The die beside its name rolls another one.
3. **Format and rules:** legs to win a set and sets to win. The rule that most depends on the game stands below it, such as how X01 ends or how many holes Golf has. The others wait behind *Options*, which says what isn't as usual: double in, the [bull-off](games.md#bull-off), a [last round](games.md#the-last-round) for games that end late, and in X01 [start scores of their own](games.md#start-scores-handicap) or a [fair start](games.md#fair-start) by the averages. Half a sentence below each says what it means.
4. **Start.** The scoreboard shows the game at once. If detection is stopped, the start switches it on, and the screen says so above the button beforehand, as it does while the board reports an error. The start button stays at the bottom of the screen while the page scrolls. While a game runs, the top of the screen ends it with *End game* and a second tap, or takes a player out, as the [menu](#the-menu-at-the-top) does.

<img src="images/en/scoreboard-lobby.png" alt="The new game screen on a landscape tablet: the games by group with 501 chosen, Alex and Sam with their pictures, Sam starting from 301, three legs to win a set, double out and the start button" width="760">

The screen starts the game with [`homedarts.start_game`](entities.md#start-a-practice-game-homedartsstart_game), exactly like an automation or a voice command would. The [games guide](games.md#start-a-game) shows the other ways.

## During the game

The scoreboard always shows what is being played, and the player at the board is outlined:

- **X01:** Every player's or team's remaining score, legs, sets and average; the checkout route, a bust or the game shot of the player at the board, and where no checkout exists the [setup](games.md#x01) with the score it leaves
- **Cricket games:** A large chalkboard with the marks of every player or team, the points and the marks per round; the next open number in the top-left corner, and [frames](games.md#cricket-games) where the player at the board scores or had better close
- **Party games:** The round and the target, every player's points, in Killer their number beside the name and their lives, in Golf and Baseball a scorecard of every hole or inning
- **Bull-off:** The bed of every player's dart and its distance from the center, the dart that leads, and *Tie – throw again* when a tie throws again. Each player has one dart: a further one of the same player is grey, and *The first dart counts* says why. The tile beside the darts says the distance of the dart that counts instead of points, or its bed where nobody measured it
- **Training games:** The target in large type with the round, the points or the hit rate

Nobody has to know the game: below the title of a party game, a Cricket game or a training game, one line says what it is about, such as *The last player with a life wins*. A bust says why, such as *Bust: no final double*, and Killer says what to do next, such as *Now pull your dart*.

Along the bottom it shows the three darts of the current visit and [what they are worth](cards.md#what-the-visit-is-worth) in the game, such as *6 marks* in Cricket, and while the board is empty the last visit; a tap on a dart [corrects it](#correct-and-enter-darts). Nothing moves while you play: the tiles keep their height from the first dart to the game shot. Big moments are celebrated on top, without moving anything and gone after two seconds and a half: confetti and a golden glow for a 180, confetti for a game shot and the match, and a glow for a visit of 100 or more, in Cricket for one of five marks or more. In place of them, the scoreboard plays [films of your own](films.md), such as a clip of a few seconds for the 180. *Celebrate with: Nothing* in the card's settings switches all of it off, and with reduced motion in the system it stays away. When a match is decided, a banner names the winner with the result, for example *Alex wins the match 3 : 2!*, and after an X01 or Cricket match the [match summary](games.md#match-summary) takes the place of the players: averages, checkout rate, highest checkout, 180s and the best leg of everybody.

<img src="images/en/celebration.webp" alt="Animation: a 180 on the scoreboard. Alex throws three triple 20s, a golden glow lights up the scoreboard and confetti flies from its middle, then the scoreboard shows 321 as before" width="760">

<img src="images/en/match-summary.png" alt="Scoreboard after Alex beat Sam 2 : 1 in 301: the match summary with legs, 3-dart average, first 9, checkout rate, highest checkout, 180s, 140+, 100+, best leg, darts at a double and darts of both players" width="760">

Every game brings a screen of its own:

- **Killer:** every player's lives as hearts, with their number and whether they are a killer, until one player is left.

    <img src="images/en/killer.webp" alt="Animation: Killer for Alex, Sam and Kim on the scoreboard. Everybody throws for a number, Alex becomes a killer and takes Sam's lives, Kim becomes a killer too, and Alex takes the last life to win" width="760">

- **Cricket:** the chalkboard with the marks, the points and the marks per round, and the next target in the top-left corner.

    <img src="images/en/scoreboard-cricket.png" alt="Scoreboard in Cricket between Alex and Sam: the chalkboard with marks, points and marks per round, and T19 as the next target" width="760">

- **Golf:** the hole being played and every player's strokes.

    <img src="images/en/golf.webp" alt="Animation: Golf for Alex and Sam on the scoreboard. After every visit the scorecard fills: Alex plays 2, 3 and 1, Sam 4, 5 and 5, and the fourth hole is under way" width="760">

- **Catch 40:** the score to check out in large type, with the route, the round and the points so far.

    <img src="images/en/scoreboard-catch-40.png" alt="Catch 40 on the scoreboard: in the second round a single 12 leaves 50 of 62, the route is the bull, and the first checkout scored 3 points" width="760">

## Correct and enter darts

<img src="images/en/correct-dart.webp" alt="Animation: the scoreboard shows T20, S20 and T20 for 140; a tap on the second dart opens the pad, a tap on T and on 20 corrects it, and the visit reads 180" width="760">

- **A dart read wrong:** tap it in the visit along the bottom. A pad opens with S, D and T, the numbers 1 to 20, 25, Bull and Miss; tap the multiplier and the number, and the game counts the dart there. A second tap on the dart, or *Cancel*, closes the pad.
- **Where it really is:** choose *Board* at the top of the pad and tap the spot on the board where the dart is. The bed follows from the spot, and the dart counts there for the [dart positions](statistics.md#heatmap-and-dart-positions). A dashed ring shows where the board saw it. Corrected with the keys, the dart has no position, so a misread spot never spoils the grouping.

    <img src="images/en/correct-dart-board.webp" alt="Animation: the board read the second dart as T20 for 180; a tap on it opens the pad, Board shows the board with a dashed ring where the board saw the dart, and a tap on the single 20 above it corrects the visit to 140" width="760">

- **On a phone:** the board opens zoomed in around where the board saw the dart, so a fingertip finds the right bed. Hold a finger on the board and slide it: a loupe above the finger shows the spot enlarged with a cross, and the dart goes where the finger lets go. Two fingers zoom further and move the board; the round magnifier in the board's corner shows all of it with its minus and zooms back in with its plus.

    <img src="images/en/correct-dart-loupe.webp" alt="Animation on a phone: the board read the second dart as T20 for 180; a tap on it and on Board opens the board zoomed in around the dashed ring where the board saw it; a finger slides up from the ring, the loupe above it shows the single 20 under a cross, and where the finger lets go the visit becomes 140" width="360">

- **A dart that does not count:** somebody threw before their turn, or the board saw a dart that was none. Tap it and then **Delete dart**. It scores for nobody, and the player at the board has another one instead. It can stay in the board, or you pull it alone: neither ends the visit.
    - **All darts pulled?** Then a line across the scoreboard says whose turn it still is, such as *1 dart left for Alex*. Alex throws it, or, where all three were thrown, a tap on **Next: Kim** beside it goes on. The caller says it once.
    - **Kim has thrown into it already?** Delete that dart and tap **Next: Kim**: it counts as Kim's first.
    - **Deleted by mistake:** the dart stays as a faint tile with a curved arrow until the visit ends or another dart takes its place. A tap brings it back.
    - **Noticed once the next player has thrown:** delete the darts of the next visit, take the one before back as below, and delete the wrong dart there.
- **A visit noticed too late:** after the takeout, the tile *Last* beside the darts shows the last visit with a curved arrow; a tap on it and a second one on the red *Undo?* take it back. Correct its darts, then end it with *Next player*. **Was it the visit before that?** Then tap the tile, which now says *Visit*, twice again: the visit before comes back instead, up to the last ten.
- **Darts entered by hand:** for darts the board missed, or a player without cameras, switch on *Practice manual entry* and the card's `keypad` option. The keypad enters every tapped bed as a dart; *Next player* ends the visit. On a landscape screen, the pad and the keypad sit beside the scores, so both fit the screen. A [dartboard without Autodarts](without-autodarts.md) has the keypad without either; on one [over Bluetooth](bluetooth.md), which enters its own darts, it waits hidden until **Keypad** or the card's `keypad: true` shows it. On such a dartboard, **Keypad** at the top, before the other buttons and on a phone in the title's row, hides the keypad and shows it again; each screen, such as the tablet at the board and a phone, keeps its own choice.
- **The score of a visit:** in X01, *Score* at the top of the keypad takes a visit as its score, such as 140, with **OK**; a checkout asks for its darts and the darts at a double. With a keyboard, type the score and press Enter, and a digit answers a question; the pad keeps the keys for the next visit. [How it counts](without-autodarts.md#enter-your-darts).
- **What you see:** a pencil marks every dart that a tap corrects or deletes; darts entered or corrected by hand get a dashed frame, and the bot's darts a tint of the accent color.

<img src="images/en/scoreboard-keypad.png" alt="The scoreboard with the keypad: Alex has entered T20 and S19 by hand, marked with dashed frames; below, S, D and T, the numbers 1 to 20, 25, Bull, Miss and Next player" width="760">

The [games guide](games.md#corrections-and-darts-entered-by-hand) explains what a correction changes, [all details](cards.md#correcting-and-entering-darts) are in the card guide.

## Tournaments

For a [tournament](games.md#tournaments) of three to 32 players, the screen at the board runs the evening:

1. **Start it here:** tap **New game**, then **Tournament**. Choose the named players, up to eight for a round robin and 32 for the other formats, X01 with start scores for a handicap or a Cricket game, round robin, knockout, double elimination or groups and knockout, legs and sets or the best of a number of legs, the points of the table, the rules, the match for third place and a random draw, and tap **Start tournament**.
2. **During a match,** the title line names the round and the match, for example *Tournament · Semi-final · Match 5 of 7* or *Tournament · Group B · Round 2 · Match 6 of 63*.
3. **Between the matches,** the summary of the match stays for a few seconds, then the table of a round robin, the tables of the groups or the bracket shows, with the losers' bracket of a double elimination below it, with the next match, a countdown and the time at which the tournament is expected to end. **Start now** starts the match at once; otherwise it starts by itself as soon as the darts are out of the board.
4. **A wrong last dart:** **Undo the result** beside the next match takes the visit back that decided the last one, after a second tap, and the match goes on. Once the next match has started, a tap on the last visit does it, until its first dart.
5. **Somebody stops playing, or comes late:** tap **Menu → Take a player out**, and then the player, twice. For *A player comes late*, open **New game**. The matches of somebody who leaves go to the opponents, and the table and the bracket say so. [The rules](games.md#a-player-leaves).
6. **At the end,** a banner names the winner of the tournament, and the table or the bracket stays until a new match begins. *Stop tournament* on the new game screen ends a tournament early. Starting a new tournament while one is played stops that one first, after a second tap.
7. **On several boards,** the scoreboard of every board shows its own match, and between the matches a box for every board above the table or the bracket: what it plays, or when its next match starts, its own box marked, and the expected end of the tournament. [A tournament on several boards](games.md#a-tournament-on-several-boards).

**Tournament** on the new game screen sets up the players, the game, the format and the rules:

<img src="images/en/tournament-lobby.png" alt="The new game screen in tournament mode: X01 and the Cricket games, six players, knockout with the match for third place, and the start button" width="560">

Between two matches, the next match waits with its countdown above the table of a round robin:

<img src="images/en/tournament-table.png" alt="The round robin of four players on the scoreboard between two matches: next up Lea against Sam with a countdown, and the table with Alex first on 4 points" width="760">

The table ranks by points, two for a win and one for a [draw](games.md#best-of-and-draws) unless the tournament sets others, then by the tie-breakers of the [tournament rules](games.md#tournament-rules). In the bracket, a player who goes on slides into the next round. [All details](cards.md#tournaments).

## Sound and show

**Menu → Sound & show** at the top right of the scoreboard opens one page for everything that you hear and see: louder or quieter, a calm evening, another voice, another look. Nobody has to open the settings of Home Assistant for it, and nothing is more than four taps away.

<img src="images/en/sound-and-show.png" alt="The page Sound and show on a phone. This screen: the caller, off, with the volume at 100%. Tonight: the moods As usual, Party, Calm and With children. How it should always be: Voice, Sayings, Second commentator, House rules, Effects, Look, Calls and Speakers, and below them the switch Everybody may change this" width="380">

From top to bottom, the page goes from what holds for a moment to what holds for good:

- **This screen:** the caller on or off, and how loud. Where the look has [music](skins.md#music), it has a switch and a volume of its own below. Both hold for this one device alone. Where the caller speaks from [speakers of your home](speakers.md), the switch is that of everybody, and the page names the speakers; how loud they are stands on their own page.
- **Tonight:** the mood, on every screen of the board. It goes by itself: six hours after the last dart, everything is as usual again.

    | Mood | What it does |
    | --- | --- |
    | **As usual** | What you chose below |
    | **Party** | The caller has something to say as often as he can, and the [surprises](tricks.md) come as often as they can, with the [party meter](tricks.md#the-party-meter) and its fever |
    | **Calm** | Only the calls: no sayings, no surprises, no films, no music and no crowd |
    | **With children** | Only nice words, and nobody gets teased |
    | **Ragebait** | For adults: he puts everybody down after every visit, a good one too, always about the throwing. The page asks first whether everybody in the room is fine with it, see [Ragebait](#ragebait) |

    A mood never switches on what you switched off, and it never brings worse words than you allowed. Only *Ragebait* does, and it asks first. *With children* works while the caller is off, too, and only an administrator ends it earlier. Until then, the page of the sayings has only the nice ones as well, also in its samples.

    Does somebody sleep next door every night? Then let the board do it by the clock: the [quiet hours](speakers.md#voice-volume-and-quiet-hours) below **Speakers** make its screens softer, and nothing flashes.

- **How it should always be:** the voice, the sayings, the [second commentator](#the-second-commentator), the [house rules](#house-rules), the effects, the look, the calls and the speakers. A tap opens each of them, and a tap on its choice is all there is to it; there is nothing to save. The pages ask where the choice holds: on **all screens** of the board or on **only this one**. The sayings, the house rules and the [speakers](speakers.md) are always those of the board. Administrators also [record](#a-better-voice), [load](#voices-from-others), [share](#share-a-voice) and [delete](#delete-a-voice) voices here.

**Hear it and see it first.** ▶ beside a voice and beside each level of the sayings plays a sample, **Show one** plays a surprise, and **Try for 10 seconds** puts a look on the scoreboard, over your game or over an example. The game goes on meanwhile, and a tap anywhere brings the page back. Under a look, the page says who made it and how smoothly it ran on this screen, once you tried it there, or why it didn't show. What a [skin](skins.md) lets you set, such as its colors or its music, stands below it once you chose it, for all screens or for this one.

**Guests and administrators.** Everybody who may use the board changes everything here, also the voice and the look of all screens for good: **Everything as set up** takes it back with two taps. What costs money or can't be taken back stays with administrators: recording, loading and deleting a voice, its limit, the second commentator, and the speakers of the home. An administrator who wants to keep the choices for good as well switches **Everybody may change this** off at the bottom of the page. Everybody else then sees them with a lock and still changes this screen and tonight. A user whom Home Assistant lets only look at the board changes nothing for others.

**Nothing gets lost.** The page never changes your dashboard. What somebody chose here lies over its settings, and **Everything as set up** takes all of it back. The board keeps the sayings and the speakers itself, so they stay. The editors of the card and of the dashboard say when something of theirs is chosen on this page instead, with a button that takes it back.

- **Your choice:** `sound_button: false` hides the button. It isn't on a TV with Home Assistant Cast and not in the [stream overlay](#stream-overlay), as nobody can tap there; both follow the choices for all screens.
- **For automations:** the attribute [`household`](entities.md#attributes-of-practice-remaining-score) of the practice sensor says which mood it is.

### Large details

The big numbers read from the oche, but the average, the legs and the marks per round stand small beside them. **Menu → Sound & show → Look** has three sizes for these **Details**: *Normal*, *Large* and *Very large*. They hold for all screens or for this one alone, as the TV on the wall needs other sizes than the phone in your hand.

- **What becomes larger:** in X01 the average, the legs, the sets and the checkout route, in Cricket the marks, the points and the marks per round (MPR), and in the party games, the training games and the summary of a match what stands around the big number. *Large* makes the average and the MPR at least one and a half times as large wherever the tile has the room, and *Very large* mostly twice as large, a little less in a match with sets and in teams.
- **What gives way:** the big number, which keeps more than half of its size, the nickname, and the large [photo](#a-photo-of-a-player), which is small beside the name then. Where that isn't enough, the least important goes first; the average and the MPR go last.
- **Nothing jumps:** every line has the size that its longest words need, from the first dart to the last.
- **Skins:** colors and pictures of a [skin](skins.md) stay as they are. A skin that draws the game itself has sizes of its own, and so has the [stream overlay](#stream-overlay).

The option [`details`](cards.md#scoreboard-card) of the card and of the automatic dashboard sets it from the start.

### House rules

At every board, something happens to whoever throws a 26. Write it down once, and the caller says it, with the name of whoever it is: *"Breakfast! Kim gets the next round."* The scoreboard shows it large at the same time, so it works without sound, too.

<img src="images/en/house-rules.png" alt="The page House rules on a phone: the button New rule and below it ten rules that are ready to use, such as A 26: Breakfast! Name gets the next round, each with a button that takes it and one that tries it" width="380">

**House rules** is a row of the page [Sound & show](#sound-and-show). One tap takes one of the ten ready rules, and one more gives it back. A rule of your own takes four taps, the first of them on **＋ New rule**:

1. **What happens:** a 26, three misses, a bust, a 180, a leg or a match won or lost. **More …** has the rest: exactly 57 points or any other number, a visit of 100 or more, a checkout of 100 or more, a finish on double 1, a match lost without a leg, a new best and the bullseye.
2. **What to do then:** one of three sentences, or your own words, up to 120 letters. **＋ Name** puts the player into them, at most twice, and a name counts as ten letters.
3. **Holds from now on.** ▶ **Try** plays it before and after: the scoreboard shows the rule, and you hear it.

- **When you hear it.** Right after the visit, in the place of a [saying](#more-than-numbers-sayings), and never over a call. A rule of more than 60 letters is shown at once and said after the leg. Before a dart that can win the match, nobody shows or says one; the caller makes up for it after the leg. **The next score comes first:** it cuts a rule off, also in the middle of a word, and one that still waits isn't said any more. The scoreboard shows it all the same. A speaker of Music Assistant can't be interrupted, so it only says the rules that are over [about twelve seconds after the visit](speakers.md#what-comes-from-there). Taking a visit back takes its rules back as well.
- **Whom it hits.** The player who threw it, and for a lost leg or match the one who lost, in a match of two. In a team or with three and more, nobody has lost alone, so these rules are silent. The bot never fulfills one: it can't get the next round.
- **With children.** The ready rules have words for an evening with [children](#sound-and-show): "Kim gets juice for everybody". Your own rules rest then, except for those with **Also with children**; while the mood or the lock of the sayings is on, only an administrator sets that switch. On a **calm** evening, all rules rest.
- **In whose voice.** In that of the caller. A [recorded voice](#a-better-voice) of an engine that costs nothing says your rule after a moment. One that costs something says it once for all, around the name that it knows already: about 50 characters, which the page tells before the tap. That goes by the monthly limit of the voice: without one, or when it is used up, the page says so, and the browser says the rule. A rule that comes true never costs anything.
- **After a change of the voice,** the new one hasn't said your rules yet. **Record in this voice** at the top of the page does it for all of them with one tap, and the button says how many characters that takes. A paid voice records at most 3,000 characters of rules in a day: if yours need more, the button takes as many of them as fit, and the rest the next day. If you may go back to the old voice later, switch a rule off rather than remove it: one that is off keeps its sounds.
- **In your own voice.** 🎙️ on a rule lets you say it into the phone. The caller says the name, and then comes you. It needs [an address with https](#your-own-voice), as every microphone in a browser does.
- **Who writes them.** Everybody who may use the board, up to 30 for each board, and they are the same on all of its screens. They stay in the language in which somebody wrote them. An administrator who switches **Everybody may change this** off keeps them to administrators.
- **For automations:** every fulfilled rule is an [event](entities.md#board-events), `house_rule`, with the name and the words. [An example](automations.md#keep-count-of-the-house-rules) writes them on a list.

## The caller

With the caller, the screen at the board calls the game itself, through the speaker of the tablet or the TV. It needs no speakers or text-to-speech in Home Assistant, but it can [use them](#speakers-in-the-room).

1. A dashboard that you add has the button **Caller** in the [menu](#the-menu-at-the-top) of its scoreboard from the start, and before the first game, a line at the top says once what it does, for twenty seconds or until somebody taps. Where the button is missing, as on a dashboard from before or a card of your own, switch on `caller`: in the card's editor, or for the automatic dashboard in its settings, the pencil at the top right, on a phone the menu (⋮) → **Edit dashboard**, then *Scoreboard view*. To have no button, switch it off there.
2. Nobody speaks until you tap, as browsers play sound only then: tap **Menu → Caller** on the scoreboard once. The pressed button and the speaker on that of the menu show that it is on; tap again to mute it. The page [Sound & show](#sound-and-show) beside it has the same switch, with the volume below.

The screen remembers it. After the page was loaded again, the sound is back by itself where the browser allows that. Everywhere else, *Tap for sound* stands large over the scoreboard for a moment, and any tap on it brings the sound back. A caller that you muted stays muted, in every tab of the device. A screen without a touch needs a browser that lets a page sound without a tap: in Fully Kiosk Browser with **Autoplay Audio** in its settings, in Chromium with `--autoplay-policy=no-user-gesture-required`.

It calls only what counts, in the language of the screen's user: English, German, Dutch, French or Spanish.

- **X01:** the points of a visit, "No score" for a bust or a visit before the opening double, "you require 81" whenever the remaining score can be finished, "leave yourself 32" when only a setup is possible, the game shot of a leg and the match, and after the call of a 180 a crowd that cheers. A film or a skin with a sound of its own for the 180 takes its place. The bot is called by its first name, such as "Nora" for *Nora (Bot)*.
- **The match around it:** who throws first, "Alex to throw first. Game on!", or alone just "Game on!", in a match of several legs which one was won, "Game shot, and the second leg, Alex!", or that it was the set, and between two players the score in legs before the next one, "Alex leads 2 to 1." `call_match: false` leaves it out.
- **Who throws next,** when you switch it on with `call_turn: true`: just the name, such as "Alex", in every game with two or more players, for a room in which nobody looks at the screen all the time. It never comes twice: where the caller says "Alex, you require 79" or "Alex to throw first" anyway, that is it. Near the end of a deciding leg, where he only whispers the number, the name stays with it: "Alex, 121". Before a dart that can win the match, he says no name, and none of the [bot](games.md#playing-against-the-bot) where it throws before the name would be over.
- **Cricket games:** the marks of a visit, such as "5 marks"; in [Random Cricket](games.md#random-cricket) the numbers of every leg as it begins, such as "Numbers 18, 14, 11, 7, 5, 2 and the bull", and in [Hidden Cricket](games.md#hidden-cricket) a number as soon as a dart shows it, such as "17 is in". **Shanghai**, **Halve-It** and **Bermuda:** the points on the target; **Count-Up** and **Round the World:** the points of the visit; **Gotcha:** the points of the visit, or "No score" for a visit that went too far; **Baseball:** the runs.
- **Checkout training, 121 checkout and Catch 40:** what the next attempt requires.
- **The end of a leg or a match:** the game shot with the dart that decides it, and only the match where the leg decides it. The winner is named in a match of several legs, and everywhere where it isn't the player at the board, as in Killer and Cut-Throat, or where the last round decides. A leg of Shanghai, Halve-It or Bermuda that ends in a tie: "The leg is a tie. It is played again."
- **A visit entered as its score** and one whose takeout the board noticed late are called like any other. A visit taken back is not called again, a corrected one is.
- **Tournaments:** every match as it starts, "Next match: Alex against Sam", and the winner of the tournament.
- Darts after a bust or a game shot are not called. Killer, Golf and the other training games get no score calls.
- **For blind and low-vision players**, when you switch it on: every dart, the route of a checkout and the next target ([details](#for-blind-and-low-vision-players)).

**It keeps up with the game, and falls silent when you throw.** What a visit scored and who won a leg is always said. What somebody requires or should aim at ends with the next dart, even in the middle of a word: after it, you hear only what holds now. After the last dart of a visit, that is what the visit brought, and nothing to aim at. A visit that you take back or correct is not said to its end.

A screen that was away, on another view or without its connection to Home Assistant, calls and celebrates nothing that happened meanwhile, such as a match that ended in the minutes before; it calls the game again from its return.

Two scoreboards of one board in a view, such as a large one and a smaller one beside it, call each call once: one tap on **Menu → Caller** switches the caller on for both, and what one of them called the other leaves out. A call that only one of them makes, because the other has that kind of call switched off, is called by that one. A dart or a route that the two word differently, such as a dart by its bed on one and by its score on the other, is called once, in the words of one of them.

`call_scores`, `call_checkouts`, `call_results`, `call_match`, `call_turn`, `call_sounds`, [`call_sayings`](#more-than-numbers-sayings) and [`call_show`](#before-a-match-everybody-walks-on) switch each kind of call on or off, [`call_sentences`](#the-end-of-a-match-silence-and-victory) keeps them whole to the end of a match, and `caller_volume` sets how loud the caller is, in percent beside the volume of the device. Which voice speaks depends on the browser and the operating system: offline voices of the operating system keep the calls in your home; some browsers use online voices that send the text to their provider. Where the device has a better offline voice of your language than its usual one, such as an *Enhanced* or *Premium* voice of an iPhone, the caller takes it. A device without any voice, such as the app of Home Assistant on Android, says *No voice* on the button. A [better voice](#a-better-voice) takes a tap in the settings. For speakers in the room, use the [dart caller and practice caller blueprints](automations.md#which-caller), which play voice packs, too.

### More than numbers: sayings

The caller also has something to say besides the numbers: he teases three darts in the wall, serves breakfast with a 26, praises whoever recovers and wonders where you are when it is your turn.

> "26." "How would you like your eggs?"

- **When:** after three misses, very few points, a 26, a good visit or an outstanding one, a bust and a double that is missed again and again, when somebody catches up or a lead melts, at the end of a leg and a match, in a rematch, at the beginning of the evening and late at night. In [Gotcha](games.md#gotcha), he always has something to say when somebody sends another player back to 0, and whoever that was hears of it with the next visit. The bot gets its share from him, who is a machine as well: while it boots, when it hits and misses, and when one that adapts to you speeds up or slackens. He sees the clock as well: whoever throws much faster than usual hears of it, and so does whoever stands there with a dart in the hand for long. Each player is measured against their own pace. If nobody throws although somebody is up, he asks. Whoever is simply slow hears that once in an evening, as the caller knows your pace then; whoever disappears again and again hears it three times at most, with breaks in between.
- **He never gets in the way.** A saying only fills a silence: your next dart ends it at once, the score comes first, and before a dart that can win the match he keeps silent, in any game: the first two times that a player comes to it in a leg, and only the first time with *Whenever he can*. After that he goes on talking, as it can take many darts until one of them wins. With [*Ragebait*](#ragebait), he never keeps silent. As long as nobody throws, he says it to its end: pulling the darts doesn't end it, and what the next player needs to know, such as "you require 40", comes right after it. A film with a sound of its own takes its place. The sounds of a [skin](skins.md) and the short tune of a [surprise](tricks.md) don't: he goes on speaking over them, and they are quieter as long as he speaks. After a while without Wi-Fi, a tablet makes up for nothing that it missed.
- **He is fair, as far as you want him to be.** With *Nice*, nobody is teased twice without a kind word in between, and after several weak visits comes something kind. With *Cheeky*, he teases twice in a row and then leaves you alone once. With *No filter*, a bad evening has no end to it, and a kind word after several weak visits is a rare surprise. With both, he measures a weak visit as a beginner would: whatever is less than you usually throw, and in a game without points every visit that brings nothing. Nobody hears more than two in a row while others play, and whoever leads gets a share. No saying comes twice in an evening while others of its kind are left; after that, the one comes first that you haven't heard for longest.
- **The crowd plays along:** it groans, claps or goes "shh", and laughs at a joke now and then. `call_sounds: false` leaves it out, together with the cheers for a 180.

**He hosts the evening, too.** He welcomes everybody to the first game and says who plays whom, and what is special about it: a rematch, somebody who keeps winning, or two who have never met at your board. Between two legs he knows where the match stands, and whoever comes back from far behind is welcomed back. Once a match is over and nobody begins another one, he asks for it after a while. A break is not the end: whoever plays on after one is welcomed back, and only after a quarter of an hour without a dart does a long evening end with a [prize giving](#the-prize-giving) and a good night, or as soon as you tap *New evening* on the players card. Each of these lines comes once in an evening, and towards the end of a match he is as tense as you are: he says less, and more quietly.

- **Every evening has a question.** Whoever won the last one is asked for at the beginning: who stops them tonight? Until somebody does, he comes back to it, and the match that does it, or the end of the evening, gives the answer. Whoever has lost to the same player again and again and wins at last hears that, too, and whoever plays at your board for the first time hears a welcome of their own.
- **He remembers earlier evenings,** if two of you have met before: who won last Friday, who has beaten the other one five times in a row and who has just put an end to that, how it stands between you, and how long the highest visit of the board has stood. He says only what the [training calendar](statistics.md#training-calendar) and the statistics prove, at most three times in an evening with *Now and then* and five times otherwise, and never twice in a row. Whoever doesn't want to hear it has a switch, see [What he remembers](#what-he-remembers).
- **Jokes grow.** The first breakfast of an evening is explained, the next one is funnier with somebody else, and after many a 26, the kitchen is open again. Whoever wins with it at last gets the last word on it.
- **A bot waits for him:** where it throws first in a leg, he takes a short line, and it gives him up to six seconds, as long as a screen on which somebody sees and hears him is open. In the middle of a leg, it waits up to four seconds for the end of what he says about your visit, unless its pause is shorter than a second. Whoever throws at the board waits for nobody.
- **He knows the room.** Give the board an area in Home Assistant, such as *Darts room*, on the page of its device, and he greets it by its name. A [recorded voice](#a-better-voice) records that name with those of the players. Under [Names and words](#names-and-words), ✕ beside the room makes him leave it out.

> "Good evening, everyone! I'm the voice. You're the entertainment."

#### The prize giving

After at least three matches in at least 45 minutes, he calls you all to the front, from the last place to the first. **Nobody goes home without a prize, and each one has a reason that is true:** the highest visit of the day, the most breakfasts, the most darts in the wall, the comeback that nobody expected, or the one dart that was missing. Then he crowns whoever won, says what he has counted, and good night. It comes when you tap *New evening* on the players card within half an hour of the last dart, or by itself after a quarter of an hour without one. It happens once in an evening, and a game that somebody begins ends it at once. He calls only players with a name, and at least two. Whoever left a match with *Take a player out* isn't called any more until they play again, but is still named as the winner of the evening. Whoever hears only nice things hears them here as well. Where a guest or the bot did better than all of you, there is no prize for that, and nobody gets a prize for what went wrong twice in a row, or right after hearing about a lost match.

**A tournament has its own,** right after its last match, with third, second and first place. A tournament on several boards has one for everybody, at the board where it ends. It also comes when somebody has to go home before the last match, or in the middle of the final, and that decides the tournament. Whoever has left gets their place on the podium and a friendly line, but isn't called to the front. If Home Assistant restarts right after the last match, it comes as soon as that is done, unless somebody has begun another game or half an hour has passed. The final is announced as one, and in a break of a minute or more he sends you to get a drink and, in a break of at least three minutes, calls you back one minute before it ends. [*Tournament pause*](entities.md#tournaments) sets how long the break is.

> "The prize for interior design: Sam. That wall will never be the same."

What he says is about the throwing, never about you. How much of it you want to hear is in the settings of the caller, under **Sayings**. The board keeps it for all its screens:

| Setting | Choices |
| --- | --- |
| How often | *Never*, *Now and then* (about every eighth visit, the default), *Often* (about every fifth, and every third with *Cheeky* or *No filter*) or *Whenever he can* (every second or third; with *Cheeky* or *No filter* more than every second one, and about two of three among beginners) |
| How cheeky | *Nice* (the default) winks and praises. *Cheeky* really teases, without swearing. *No filter* is for adults: he swears and roasts, and asks before you switch it on. [*Ragebait*](#ragebait) goes further still, and asks as well |
| Children are playing | Everybody hears only the nice ones, and only an administrator switches it off again. A backup that you restore doesn't take the lock off either, nor makes the caller cheekier than he is |
| Only nice ones for | Players who are left out of the cheek. While one of them plays, the caller swears at nobody, not even at the bot. What he says to everybody, such as the good night, stays nice for the whole evening once one of them has played |
| What he remembers | How many evenings he knows, whether he talks about them, and the players about whose past he says nothing, see [below](#what-he-remembers) |
| The lists | Every saying that your settings allow, by occasion, each with a switch and a sample, and below them the dialogues with [the second commentator](#the-second-commentator). Of the cheekier ones they say only how many there are |

<img src="images/en/caller-sayings.png" alt="The sayings of the caller in the settings of the automatic dashboard: how often, from Never to Whenever he can, how cheeky, with Nice, Cheeky and No filter and what each of them is, the switch Children are playing, the players who hear only nice ones, and the closed list of the sayings" width="520">

**Heard enough of one?** The 👎 at the top of the scoreboard shows for some seconds after he has said something. Tap it, and the caller falls silent at once and never says that one again, on any board; in the list, you can switch it on again.

`call_sayings: false` keeps one screen from saying them, and with `teasing: false` it leaves out those that tease. A [recorded voice](#a-better-voice) says only what it has recorded, instead of mixing two voices, and the board chooses among that: a voice that lacks the cheekier ones goes on with the nice ones, and repeats one after a while rather than say nothing. When HomeDarts records it, the sayings that your settings allow are part of it; if you make the caller cheekier later, the new ones come by themselves once nobody plays, or with a tap where the voice may cost something, and the number of characters stands beside it. If you make him tamer or switch the sayings off, those that are recorded stay, so nobody waits or pays for them again. There are sayings in English, German, Spanish, French and Dutch, each written in the language and not translated.

#### Ragebait

**For adults who want to be put down.** He has a go at everybody, after good visits too, and swears while he does. It is about the throwing alone: never about somebody's looks, origin or family, or anything else.

- **For tonight, or for good.** On the page [Sound & show](#sound-and-show), *Ragebait* is a mood for the evening: he has something to say at every visit, also where the sayings are on *Never* or switched off for a screen, and with `teasing: false`, and the [surprises](tricks.md) come as often as with *Party*, unless you have switched them off. Among the sayings, it is the level above *No filter*, as often as you have chosen there, and changes nothing else. Both ask first whether everybody in the room is fine with it.
- **He loses it himself.** He begins with contempt, gets into a rage as the poor visits add up, and breaks down in the end. Then he pulls himself together and begins anew.
- **He counts what is true:** the darts in the wall, the darts since the last treble, your average. Over an evening, he tells stories in several steps and plays parts, such as a judge, a satnav or an airport. So far, the stories, the parts and the dialogues are only in German; English, Spanish, French and Dutch have the short lines.
- **Children come first, and whoever hears only nice ones.** While one of them plays, or waits for the next match of a tournament, nobody can choose *Ragebait*, and the page says why. Where it is on already, it rests until then. With children, everything is as you have set it, and everybody hears only the nice ones, or none with *Never*. With somebody of *Only nice ones for*, that player hears the nice ones, and the others hear what is set for the house, without swearing, and as often as in this mood, also with *Never*.
- **A recorded voice has to learn it.** Where the voice lacks some of these lines, the page says how many, and an administrator records them with one tap. If the voice may cost something, the number of characters stands on the button, and nothing is recorded before that tap, even if the voice may otherwise record new calls by itself. After it, the rest follows within your limit.

#### The second commentator

> "Your prediction?" "Somebody wins." "That's bold." "I stand by it."

The host doesn't have to be alone. An expert can answer him: factual, without any emotion, a complete professional.

| When | What you hear of him |
| --- | --- |
| **Within a leg** | He answers about every third saying in one dry sentence: "Mathematically speaking: a shame." Every few minutes, a short dialogue of the two takes the place of a saying |
| **Between the legs,** before and after a match, at the prize giving and with the good night | A short dialogue in place of a line of the host: about two times in three, and one in three with *Now and then* |

So with three beginners at the board and cheeky sayings, you hear him about every three minutes, and every two with *Whenever he can*. Where only nice ones are allowed, there are fewer sayings and so fewer answers. **He is never in the way:** none of it comes between a dart and its score, or before a dart that can win a leg. If your name or number is due, it comes in place of an answer that hasn't begun. Whoever pulls the darts hears the sentence to its end, and the next dart ends it at once, like any other saying.

1. The host needs a voice that [was recorded here](#a-better-voice), with the feeling **Lively** or **Party**. The browser has only one voice, so it talks to nobody.
2. As an administrator, open **Menu → Sound & show → Second commentator** on the scoreboard, and choose who answers him:

    | Who answers | What you hear |
    | --- | --- |
    | **A second voice** | Two voices, which sounds best. You can take every voice that you could [record](#a-better-voice), also one of another provider, such as Piper for the expert and ElevenLabs for the host |
    | **The host himself** | The same voice, a bit slower and deeper. That is how it is as long as nobody has chosen |
    | **Nobody** | No dialogues. What is recorded stays |

3. With ElevenLabs, our proposal stands first: the **Dry expert**. **Invent** has his description ready, ElevenLabs makes three voices of it, and you keep one. What the three count together stands beside it before.
4. Choosing a voice costs nothing. Then the page says how many dialogues and answers you can hear, and what the missing ones count for the host and for the second voice. **Record the dialogues** is the tap that pays for it, the answers first, within your [monthly limit](#elevenlabs). Two providers have a limit each.

<img src="images/en/second-commentator.png" alt="The page Second commentator on a phone. At its top a dialogue: Host, Talk us through the tactics. Expert, They throw the darts. Host, And then? Expert, They go and get them. Below it, who answers the host: a second voice, the Dry expert, is chosen, before The host himself and Nobody. Choosing costs nothing. You can hear 0 of 174 dialogues and answers, 440 calls are still missing, 10,745 characters in all: 5,314 for the host and 5,431 for the second voice. The buttons Record the dialogues (10,745 characters), Limit and Choose another voice" width="380">

- **The second voice says only its own part,** never a whole voice: all of it is about 5,400 characters with ElevenLabs in English, and less with nicer sayings. A voice that costs nothing, such as Piper, records it by itself while nobody plays, or at once with **Record now**. It doesn't wait for a host who may record nothing right now, such as one at his limit.
- **Nobody hears half a dialogue.** As soon as both halves of one are there, it can come. A host who has said both already goes on answering himself in each dialogue until the second voice has its whole part of it, so whoever chooses one hears no dialogue less. Until then, and on a screen whose voice lacks it, the host says what he would have said alone. An answer that nobody has recorded is just not there.
- **They are sayings like the others:** *How often* and *How cheeky* hold for them, so do children, the calm mood and the names of those who hear nice things only, and one tap on 👎 bans the whole dialogue. While the expert answers, the tap is for his answer. With *Ragebait*, he says nothing nice. A dialogue comes once in an evening at most, and none after a leg that took less than a minute or while a bot waits for its throw. There are never two answers in a row and none to a question, and they begin again only once you have heard all of them. The list of the sayings has them as well, with a switch and a sample.
- **Every voice of the host has its own second voice.** If another voice of this home has recorded some of its part already, that comes along for nothing.
- **Your second voice goes,** such as a *default voice* of ElevenLabs on December 31, 2026? The page says until when it can record something. What is there stays and goes on speaking. If you choose another voice, you hear the old one no longer, and the new one has to record its part; the host keeps his.
- **From the [speakers](speakers.md) as well,** where both voices come from a recorded pack. A speaker that plays every announcement to its end, such as one of Music Assistant, gets no answers within a leg, as you would wait for them. If you [share](#share-a-voice) the voice of the host, the second one stays here.

#### What he remembers

> "Kim, last Friday you lost to Alex. I didn't want to mention it. Oops."

The caller talks about earlier evenings from the start. Three things in the settings, under **What he remembers**, change that:

- **Talk about earlier evenings** switches it off for everybody.
- **Nothing about the past of** leaves single players out, at every board of the house. A board that is disabled in Home Assistant just then follows once it is back; whomever you take off the list meanwhile, take off there as well. He then says neither how their last matches went nor that they won the last evening, and never mentions that he leaves something out. The prizes and jokes of tonight stay.
- **Forget the earlier evenings** makes him begin anew, at every board as well: he talks only about what happens from then on, and somebody who walks on is known for nothing from before. The recorded sentences that tell of an earlier evening are deleted. Only an administrator can do that, and nothing brings the evenings back to him, not even an older backup. The calendar and the statistics stay as they are.

He knows the matches of the last year from the training calendar, so he remembers evenings from before this version as well. Where the calendar and the statistics don't agree, for example because somebody else had the name before, he says nothing. If you play at two boards, he tells only what is true at both together. Each board has profiles of its own, so [rename](entities.md#rename-or-merge-players-homedartsrename_player) or delete a player at both: for him, two names are two people. A player whom you [delete](entities.md#delete-a-player-profile-homedartsdelete_player) is gone from his memory at once, and whoever plays under that name later inherits nothing.

Whoever loses every week needn't hear it every week: once he has said who won last time, who has won how many in a row or how it stands, the same two have two evenings without any of it. With the nice sayings alone, with children, and for a player whom he doesn't tease, he never counts somebody's defeats in a row; with children and with such a player, he says how it stands only when it is close.

A voice that you recorded before this version says what it has always said instead, until it has the new sentences.

### Before a match: everybody walks on

The first match of an evening begins as on television. Once the host has said who plays, he calls one after the other to the board:

> *A march, and everybody claps.* "I have been saving my voice for this name all day." *A roll of the drum.* "RUUUUBEN!" *The band hits it, the crowd goes wild.*

- **A line of their own,** about what is true: who won the last evening, who leads tonight, who has thrown a 180 here before, who hasn't been here for a while, and who is new. With three players, two of them get one, and with four, one does; chance decides who, and the others walk on to their name alone. The bot is announced as the machine that it is. No line comes twice in an evening, and *How cheeky* holds here as well.
- **Then the name.** An [ElevenLabs voice](#elevenlabs) draws it out like a hall announcer, once somebody has allowed it something for the evening. Any other recorded voice calls the name as it always does, and a voice without the name leaves the player out. A guest without a name is "Player 3", as on the scoreboard.
- **And the [nickname](tricks.md#nicknames), for whoever has one:** "RUUUUBEN! The Kettle!" The voice of the browser says it, and a recorded voice where it may say [sentences with your names](#sentences-with-your-names-in-one-go); otherwise the name stands alone. The bot has none.
- **Once in an evening,** for two to four players. When somebody new plays later, they alone walk on, and after them the caller only names whoever is there already. So at a party where the winner stays on, the band plays once for everybody.
- **In a [tournament](#tournaments)** everybody is called once as well, before their first match. When several boards begin at the same moment, only one of them has the march, as two would be nothing but noise; at the others, the names come with the hit of the band alone, without nicknames. The final gets another walk-on, once the host has announced it.
- **Too long today?** Throw. The first dart ends it at once, and the game counts it like any other. A bot that begins waits until everybody has walked on, but only while somebody hears it, from a screen with the caller on or from a [speaker](speakers.md).

It takes about half a minute. It belongs to the sayings: whoever has chosen *Never*, or switched off `call_sayings` or `call_show`, begins with "Game on!". So does a board whose host speaks from the [speakers in the room](#speakers-in-the-room).

### A birthday

Somebody celebrates today? Then the evening has a moment of its own, before the first match in which they play and before anybody walks on:

> "Hold on, today we celebrate! Happy birthday, Ruben!" *The band plays "For he's a jolly good fellow", and the hall claps along.*

- **The day and the month,** never a year. They stand in the dialog of the [nickname](tricks.md#nicknames), on the new game screen and in the menu of the [players card](cards.md#players-card). Nobody is asked for them: whoever leaves them empty never hears a word about it.
- **Celebrate today** is the switch for a party on another day, and for a guest without a name. Switched off on the day itself, nothing happens. Switched on shortly before midnight, it counts for the whole night, also when the first match begins only after it.
- **A small hat** sits at the name on every screen of the board, for the whole evening, also when it gets later than midnight.
- **One more line** comes at their first good visit after that, and another one before the host says good night. Each of all this comes once in the day, however many games you play and at whichever board of the house. Nobody's age is ever a joke, whatever *How cheeky* says.
- **Too long?** Throw. The first dart ends the words and the song.
- **Only what fits.** The song belongs to `call_show`: without it, with *Big moments* off, while another board of a tournament has the band, or over music that isn't that of the skin, there are only the words. The music of a skin rests while the band plays. In a *Calm* evening, with the sayings on *Never* or without `call_sayings`, nobody says or plays anything, and only the hat is there.
- **Whoever is on [*Nothing about the past of*](#what-he-remembers)** gets neither words nor a song nor a hat.
- **A recorded voice** has these lines once its [new calls](#a-better-voice) are recorded. Until then, the band plays without them.

The date stays in the profile of the player in Home Assistant, and in the [backups](entities.md#back-up-a-board-homedartsbackup) of the board, which have to bring it back. No entity has it, no log, no diagnosis and no shared voice; the scoreboard only knows who celebrates this evening. Whoever empties the field or deletes the player takes it away at every board of the house that is loaded.

### A photo of a player

A face says faster than a name who throws next. A player can have a photo, and it shows wherever the picture of a player shows: on the scoreboard and its keypad, in a new game, in the players card, in a tournament, while nobody plays, and in every skin that shows pictures.

1. Tap the nickname below the name on the [new game screen](cards.md#new-game-screen), or open *Edit profile* in the menu of the [players card](cards.md#players-card).
2. Tap **Choose a photo**. A phone offers its camera there as well. **Use the camera** takes the photo right in the dialog, such as at the tablet on the wall; it is there only under an address with https, as browsers give a camera to no other.
3. Move, zoom and turn the photo until the face is in the circle, and tap **Use the photo**.

- **Large where there is room.** With up to four players, the face is large on the tile of the player, beside or above the name, so you recognize it from the oche. The score keeps its size. With more players, with [large details](#large-details) and where a tile is small, the face is small beside the name. The picture of a [person](statistics.md#players-and-persons) shows the same way.
- **In the great moments.** Whoever wins a leg or the match, or throws a 180 or nine marks, shows large in the confetti, beside their own tile, so that the name, the score and *Game shot* stay free. Only when you type in a score, the turn passes at once: then the face lies over the thrower's own name and new score for 2.8 seconds, and the tile of whoever throws next stays free. The winner also stands above the words of the [second screen](films.md#a-second-screen), at the top of the match summary and among the surprises that take a bow. A new best shows whose it is, and a tournament who plays next. Nobody's face shows for a bust or a defeat.
- **Ask first,** and for a child the parents. *Remove the photo* takes it away at once, for everybody who may control the board, so also for whoever is on it.
- **One photo in the whole house.** It belongs to the player, not to a board or to a skin: every board shows it, it goes along when you [rename the player](entities.md#rename-or-merge-players-homedartsrename_player), and it is gone as soon as somebody deletes the player at one of the boards. When two players become one, the photo of the one who stays comes first. Whoever takes the seat of a player in a game doesn't take over the photo. A player who is [linked to a person](statistics.md#players-and-persons) shows the photo instead of the picture of the person.
- **Only for whoever is signed in.** The photo stays in your Home Assistant. Only a page that is signed in there gets it, and no browser keeps it on the device. It is in no report of an evening, no [picture of a stream](#stream-overlay), no file that you share, no export, no log and no diagnosis.
- **Only the face.** The page sends a small square of 400 × 400 pixels, and Home Assistant draws it anew. So the place, the time and the phone, which are hidden in many photos, are gone.
- **In the backups** of Home Assistant and in those of the [board](entities.md#back-up-a-board-homedartsbackup), which have to bring it back. A backup that you restore gives its photos to whoever has none. So a photo that somebody has removed stays in the backups from before, and is back once you restore one of them: remove it again then.
- **A guest without a name** has no photo, and a house keeps no more than 200.

### The end of a match: silence and victory

The closer a match comes to its end, the less the caller says, and whoever wins it gets a show, as on television:

- **Music in the last third** of the leg that can end the match: a low note, and a tick like that of a clock. It begins while nobody throws, gets quiet before every word, and breaks off in the middle of a note before the dart that can win the match. After a minute it fades out on its own, and it comes once in a leg.
- **Then nothing.** After a moment of silence, the caller whispers only what is left: "40." As soon as a dart can win a leg, "Alex, 40" is enough, and the longer the match has kept you waiting, the longer is the pause before "Game on!".
- **The victory:** a blow of the drum, "Game shot, and the match!", everybody jumps up, the name of the winner, and the band plays. The next match ends it, and so does an undo or a correction of the last dart, at once.
- **How much of a victory** depends on the evening. The first match that somebody wins tonight, a final and a comeback get all of it, 17 seconds, and so does a match that goes to its deciding leg, once four victories have had less. The others get about 8 seconds, and from the fourth such match in a row between the same players about 4. The band has three pieces and never plays the same one twice in a row.
- **A leg on the way there** gets applause. Nobody cheers for the bot, and whoever plays alone has no audience.

It works with the voice of the browser and with every voice pack, in every game. A film or a skin with a sound of its own takes the place of the victory. While a skin plays music of its own, that of HomeDarts stays out, the ticking, the march and the band alike, as two at once would be nothing but noise. A skin can also bring [music for the whole evening](skins.md#music), which takes over all of that: it accompanies whoever walks on, gets fuller towards the end of a leg, and celebrates the winner. Whoever wants to hear [every dart, the route or the target](#for-blind-and-low-vision-players) keeps the whole words and has no music under the game and no march at the walk-on, so that nothing comes late. An old tablet with little memory, a television that gets the scoreboard by Cast and a browser that saves data leave out the music under the game.

**Whole sentences, please?** Some like to hear "Alex, you require 40" to the last dart. Switch on *Whole sentences*, on the page [Sound & show](#sound-and-show) below **Calls**, or in the caller options of the card's editor and in the settings of the automatic dashboard: `call_sentences: true`. The walk-on, the music, the silence and the victory stay, and before the dart that can win the match, he still whispers. Only before a bot that throws at once does he say less, as there is no time for more.

**Only the calls, please?** Switch off *The match as a show* in the caller options of the card's editor, or for the automatic dashboard in its settings, *Scoreboard view*: `call_show: false`. Without the results, `call_results: false`, there is no show either. All of it is as loud as the caller, by `caller_volume`, and ends when you mute him or edit the dashboard. The sayings and the crowd after a 180 have switches of their own, `call_sayings` and `call_sounds`.

No recording of a band or a crowd is in it: HomeDarts makes every sound itself, by formulas. How tense a match is, from 0 to 4, is in the attribute [`tension`](entities.md) of the practice game, so that a light can follow it.

### The evening as a sports report

> "Alex turns the evening around! Three wins behind, and top of the table at the end."

Once the host has said good night, or 15 minutes after the last dart, a button stands on the scoreboard and in the [players card](cards.md#players-card): **The evening as a sports report**. It opens a page with about a minute to read and to hear, as after a match on television: the headline, the story of the evening, the best moment, what the dry expert thinks of it, how it ended and what is still open for the next time. It comes only on a tap, and the button goes with the first dart of the next evening.

- **Everything in it is true.** HomeDarts tells only what it has counted tonight, and what it can't prove isn't in it. There are 171 lines in each language, written by us, so nothing goes to an AI.
- **Whoever lost is never laughed at.** The only one who gets teased is somebody who won, and with the nice sayings alone nobody is. How cheeky the report may be goes by the [caller](#more-than-numbers-sayings): with children, or while somebody plays who hears nice ones only, every line is a nice one, and it swears only where he may.
- **Listen:** the [caller](#the-caller) of the board reads the report, with a band, the crowd and a laugh behind the line of the expert, who has the voice of the [second commentator](#the-second-commentator) where there is one. It comes from the [speakers](speakers.md) where the caller speaks there, and otherwise from the device in your hand. The next tap or the next dart ends it, and the dart closes the page as well.
- **The first one who listens has it made,** which takes some seconds. With [Piper](#a-new-voice-right-in-the-settings) that costs nothing. With a voice that costs something, such as one of ElevenLabs, the button says how many characters it takes, usually 500 to 700, only a tap of somebody who may write [house rules](#house-rules) uses them, and they count within the monthly limit of the voice. Where it would cost more by now, nothing is recorded, and the button shows the new price. After that, the report plays as often as you like, and after one more match only what is new in it is said again. Such a voice gets each section as one text, with the names of who is in it.
- **Without a voice that says new sentences,** such as a pack of recorded files, the voice of the device reads the report. It does so as well while the monthly limit is used up.
- **Send:** once somebody has listened, the menu of your phone sends the report to whoever wasn't there, as one mp3 of about a minute that says in its title that the voice is an AI voice. HomeDarts asks first whether that is all right with everybody whose name is in it. Where a browser has no such menu, as in most on a computer or without https, the button saves the file. The report of an evening with children has no such button, also later.
- **What you may do with it, the voice decides,** and the page says it before you send anything: with one of the free voices of Piper, *thorsten_emotional*, *cori*, *ljspeech*, *davefx*, *siwis*, *pim* and *ronnie*, as when you [share a voice](#share-a-voice), or with ElevenLabs on a paid plan, send it to anybody. Without a paid plan, ElevenLabs wants its name in the title and nobody to earn money with it. With any other voice, the page only saves the file, as only the provider of the voice knows. The band and the crowd are our own, and music of yours is never in it.
- **An evening** needs a finished match, also a drawn one, and two people with a name. A [tournament](#tournaments) has a report of its own, with the podium, on every board that took part.
- **Nothing in the report about** a player: whoever doesn't want to be in it is chosen in **Menu**, **Sound & show**, **Sayings**, under **What he remembers**, at every board of the house. Then the report leaves out everything about them, also what would give away that somebody is missing, and where they won the evening there is none.
- **HomeDarts keeps the reports of the last five evenings of a board, for 30 days,** in each language in which somebody has opened one. They stand below the newest one, with their sound where somebody has listened. A report goes at once, with its sound, when somebody in it is deleted or renamed, when they no longer want to be in it, then also with every sentence in which a voice has said their name for one, and when an administrator lets the caller forget the earlier evenings.

### Speakers in the room

The caller, the crowd, the films and the sounds of a skin can also come from the speakers that Home Assistant knows, such as a HomePod, a Sonos or a Chromecast: choose them below **Speakers**, on the page [Sound & show](#sound-and-show) or in the settings of the caller. A test there measures how late a speaker is, and what would come too late from it stays on the screen. [The sound on your speakers](speakers.md) has every step, and how late each kind of speaker is.

### For blind and low-vision players

Three options make the board playable without seeing it: the caller says every dart, where a checkout goes and what to aim at next. They are off by default. Switch them on in the caller options of the card's editor, or for the automatic dashboard in its settings, *Scoreboard view*:

```yaml
type: custom:homedarts-scoreboard-card
caller: true
call_darts: bed
call_route: true
call_target: true
```

- `call_darts: bed`: Every dart as it lands, in every game, by its bed: "Treble 20", "Double 16", "Single 5", "25", "Bull" for the bullseye or "Miss". `call_darts: score` says its points instead, such as "60" or "50". A voice that you recorded earlier says "5" for a single until it gets its [new calls](#a-better-voice). A dart you correct is called again, and in the bull-off a dart that counts for nobody isn't called.
- `call_route: true`: In X01, the checkout training, 121 checkout and Catch 40: the route of a checkout after what the player requires, such as "Treble 19, Double 12", and after each dart that leaves another finish for the darts left, the score that is left and the bed that comes next: "62: Treble 10".
- `call_target: true`: In Around the Clock, the doubles and singles training, Bob's 27, the JDC Challenge and the party games with a target, such as Shanghai, Halve-It, Bermuda, Round the World, Golf and Baseball: the next target, such as "Target: Double 16", "Target: Any double" or "Target: Bull", as soon as it moves on and whenever a player's turn comes. A target that moves on with the last dart of a visit is said when the next visit begins.

A visit of Sam at 81 in a match, with all three on:

| On the board | The caller says |
| --- | --- |
| Sam's turn | "Sam, you require 81", "Treble 19, Double 12" |
| The first dart in single 19 | "19", "62: Treble 10" |
| The second dart in treble 10 | "Treble 10", "32: Double 16" |
| The third dart in double 16 | "Double 16", "Game shot, and the first leg, Sam!" |
| The darts are pulled | "Alex to throw first. Game on!" |

Whoever throws without waiting for the end misses nothing that counts: the caller breaks off, the next dart is called at once, and the visit at its end. Where the last dart of a visit lands while the caller still speaks, or within two and a half seconds after the one before, you hear at once what the visit brought, without that dart.

The bot's turns get the darts, but no route and no target. With a [voice pack](#voice-packs), the darts, routes and targets play the files of their beds, and the browser's voice says a call the pack lacks a file for.

### A better voice

You don't want to pay anything? [A free voice for your caller](free-voice.md) shows you two ways, step by step.

The browser's voice sounds different on every device, and like a robot on many, such as a small PC with Linux; the app of Home Assistant on Android has none at all. Home Assistant can say every call once with a voice that sounds like a person, and the caller plays these recordings on every screen from then on:

1. Open the settings of the caller: on the [automatic dashboard](cards.md#automatic-dashboard), the pencil at the top right, then **Scoreboard view**; for a card of your own, its editor, then **Caller options**.
2. Under **Voice**, tap **Record a better voice**. You see the text-to-speech engines that Home Assistant has, one of them open, and a tap on another name opens that one. Choose a voice of your language and [how it should call](#moods-and-party), and tap **Listen** for a sample.
3. Tap **Record this voice** and save. It takes a few minutes and goes on when you close the page. The most important calls come first, so the voice speaks from the first minute on, and the browser's voice says what it lacks until then.

<img src="images/en/caller-voice.png" alt="The voice of the caller in the settings of the automatic dashboard: below Record a better voice stand Plain, Lively and Party, then Piper, which speaks at home, with a voice that has moods, the buttons Listen and Record this voice, and More, which has the moods" width="480">

- **No engine yet?** The settings show the two ways to one: [Piper](https://www.home-assistant.io/integrations/piper/) is free and speaks at home, [Home Assistant Cloud](https://www.nabucasa.com/) is a subscription with the most natural voices.
- **The names of your players** belong to the recording, so "Alex, you require 40" is one voice. A new player is recorded as the first game begins, and the first call with the name waits a moment for it; a call that comes before the sound is there leaves the name out. So does every call for a guest whose name isn't recorded, also "you require 79": to hear it, choose a text-to-speech engine under *Voice for what the recorded one lacks* in the settings of the [speakers](speakers.md#voice-volume-and-quiet-hours), or [record the name yourself](#your-own-voice). A renamed one is recorded anew, and the name of a deleted one goes. Names are personal: only the engine that you chose for this voice ever gets them, and the settings say whether it speaks at home or on the internet. The sample of an engine on the internet has an invented name.
- **A name sounds like what stands beside it.** A voice with [moods](#moods-and-party) says every name in up to seven tones: calm in "Alex, you require 40", loud in "Game shot, and the leg, Alex!", whispered before the last dart, and each as the sentence goes on after the name or ends with it. That is about 60 characters more for a player, once. A new voice says every name once, then the scores and calls, and only then the other tones, those of whoever plays first. A voice that you recorded before gets only what it lacks: a voice at home by itself, any other as you have allowed it or with a tap, and the settings say how many characters that is.
- **The bot has a name of its own in every match,** such as *Elias (Bot)*, and the caller says "Elias". That name is recorded as the match begins, as the name of a new player is, and under the same rule: a voice at home does it by itself, any other as far as you have allowed it for the names of new players. A name that is there comes back in a later match and counts nothing. Your guests come first: the bot gets no new name once a limit has only room for theirs, and as long as you have set no limit, it gets its name in one tone only, about 5 characters. All forty names count about 2,700 characters in a voice of ElevenLabs with moods, and 3,500 in **Party**; whoever wants them all at once taps **Record names of the bot** beside the voice, or ticks them before recording a new one. While a name is missing, the caller leaves it out, as in "Game shot, and the match", or says "the bot" where nobody would know who leads.
- **When a recording breaks off,** as when the engine ends or Home Assistant starts anew, what is there stays and speaks. A voice at home gets the rest by itself while nobody plays, and one that [grows within a limit](#elevenlabs) as well, any other with a tap on **Record … new calls**. A new player's name that breaks off, such as for another guest, goes on by itself.
- **Files of your own stay.** Put your own `180.mp3` into a recorded voice, and no recording, no update and no other choice ever replaces it. The settings say how many there are. A recording from before version 2.21 didn't keep what it had recorded itself: what it replaces lies in the hidden folder `.before` of the voice, in case something of yours is among it.
- **Who may record:** administrators. Everybody else chooses among the voices that are there and listens to them.
- **New calls of a later release** come into your recording by themselves after the update, while nobody plays, and so does a call that has got better words since. **Record … new calls** beside a voice does it at once. A voice whose provider may charge for it waits for this tap, unless you let it [grow within a limit](#elevenlabs), and the settings say of which voice that may be true. A pack that the action recorded has no names and stays without them, as nobody has chosen its engine for them; record a voice here to have them.
- **If a sentence fails,** HomeDarts waits a moment and asks once more. A voice whose provider may charge for it then waits half a day, or until you tap again, and what failed counts, as the provider may charge for it too.

### Moods and party

A voice that says a 180 like the time of day is no fun. So every call has a mood: a 180 is a shout, a bust annoys, and a 26 earns you a tease. **How to call** decides how much of it the recording gets:

| Choice | What you hear |
| --- | --- |
| **Plain** | Every call alike, as a referee says it |
| **Lively** | The great moments have their mood, and 180, 140, 100, a bust, no score, a leg and the match come in two or three takes, so that no 180 sounds like the one before |
| **Party** | All of that, and every other call has something more as well |

How well a voice does that depends on the voice. A voice that has moods has a button for each of them behind **More**, so listen before you record:

- **Piper**, free and at home, has a German voice with seven moods, *thorsten_emotional*, and an English one, *semaine*, whose four moods are four people. They stand first in the list. If yours are missing, update Piper.
- **Home Assistant Cloud** has a cheerful Conrad in German, and in English many voices that shout, whisper and grumble, such as Aria.
- **ElevenLabs** plays every mood, and speaks on the internet: see [below](#elevenlabs).
- **Google Gemini** plays every mood, from Home Assistant 2026.12 on. Its free plan says only a few sentences a day, though, far fewer than a recording has.
- **Any other voice** calls a little livelier where there is an exclamation mark, and still has all the takes.

A recording of the same voice with another choice changes that recording. One from before version 2.21 gets the takes by itself, but its moods only when you record the voice once more: until then, it speaks as it always did.

What was recorded, with which voice and in which mood, stands in `recipe.json` beside the sounds, so that the voice can be completed in the same way later. It has no names of players and no keys.

### ElevenLabs

[ElevenLabs](https://elevenlabs.io/) has voices that act. It is a service on the internet with a free account of 10,000 characters a month. A whole voice counts more or less, depending on **How to call** and on how cheeky his [sayings](#more-than-numbers-sayings) may be; in English about:

| What he says | Characters |
| --- | --- |
| **Plain**, only what a referee says | 4,800 |
| **Lively**, without sayings | 8,100 |
| with the nice sayings | 29,500 |
| with the cheeky ones as well | 37,000 |
| with no filter | 41,500 |
| with Ragebait | 53,000 |
| **Party** instead of **Lively**, on top | 2,100 |
| The nice dialogues and answers of a second commentator, on top | 5,600 |
| the nice and the cheeky ones | 9,100 |
| also those with no filter | 11,200 |
| all of them, also with Ragebait | 11,200 |

The table counts no names: each of your players adds about 75 characters once, with **Party** about 90. And without sayings, **Party** itself adds only about 850.

The dialogues and answers are those with [the second commentator](#the-second-commentator). About half of their characters is the host's, and the rest belongs to the second voice, which says nothing else. With **Party**, they are up to a tenth more. They never come by themselves for a voice that may cost something, and no other number includes them: the page **Second commentator** says how many characters both halves count, and records them with a tap.

So the characters of a free account last for the names, all scores and the first of the sayings in the first month, and for the rest in the months after. The settings count it exactly before you record, for your language and your choice. Not every voice of ElevenLabs works with a free account, though:

| Voices | With a free account |
| --- | --- |
| Your own, which *Voice Design* makes from a description | [Three of them](https://elevenlabs.io/docs/overview/administration/billing). They should speak here as well, but nobody has tried it yet: you know [once you have listened to one](free-voice.md#does-it-really-work-for-free) |
| The *default voices* that ElevenLabs gave to every account | Only in an account from [before March 2026](https://elevenlabs.io/docs/help-center/product/voices/my-voices/what-are-default-voices), and only [until December 31, 2026](https://elevenlabs.io/docs/overview/capabilities/voices): then ElevenLabs switches them off, with a paid plan as well |
| The *Voice Library* | No, [they need a paid plan](https://elevenlabs.io/docs/overview/capabilities/voices) |
| A clone of a real voice | No, [from the plan *Starter* on](https://elevenlabs.io/docs/overview/administration/billing) |

1. A new free account has no voice yet, and Home Assistant can't connect it like that: create one at ElevenLabs with *Voice Design* first. Then, under **Record a better voice**, tap **Connect with ElevenLabs**. It opens the setup of [Home Assistant's own integration](https://www.home-assistant.io/integrations/elevenlabs), which asks for an API key.
2. Create the key at ElevenLabs, under *Developers*, *API Keys*, with the permissions for *Text to Speech*, *Speech to Text*, *Voices* and *Models*, and for *User*, so that the settings can say how many characters you have left and HomeDarts knows when your month ends. You can give the key a limit there as well. It stays with Home Assistant: HomeDarts never sees it.
3. Go back to the settings. The voices are there by themselves, those for announcers first. Tap **Listen** to hear one, and its moods behind **More**. A voice that you create later appears once you have reloaded the integration *ElevenLabs* in Home Assistant.
4. Set the limit: how many characters ElevenLabs may count in a month. Then tap **Record this voice**. Where not all of the voice fits into this month, the settings ask first whether the rest comes by itself each month. Where all of it fits, what comes later waits for a tap, unless you allow it behind **More**.

- **Before anything is spent,** the settings say above the button how many characters are still to be recorded, how many of them fit into the month, what your limit and your account still leave, and what counts later. Right above the button stands also whether the names of your players go to a provider on the internet. How it is counted, the cheaper model and the names of the bot are behind **More**. A voice that is there in part counts only what it lacks. The cheaper model, *Turbo*, counts half. Some older voices of the library of ElevenLabs count more, as their owners want it: the list says so beside them, such as *at 200% of the price*, and the numbers and the limit reckon with it. Where nobody tells HomeDarts what a voice costs, each of its characters counts ten times against the limit until ElevenLabs says so, and the settings mention it before you tap. A recording may pause early then and tells you why: record again later, no higher limit is needed.
- <a id="what-the-button-says"></a>**You pay what the button says.** With your tap, HomeDarts first asks your account at ElevenLabs what a character costs right now with this voice and this model, which is free. If that makes it more than the button said, nothing is recorded: the button gets the new number, and you decide again. If only the answers of ElevenLabs show that the voice costs more, the recording pauses once it has used up the number that you have seen, and the rest waits for another tap, also after a restart. Only the last sentence may go beyond that number, and what failed without a word from ElevenLabs about its cost: HomeDarts tries that sentence again and counts both tries for your monthly limit, in case ElevenLabs does as well. That goes for a new voice, new calls, names, dialogues, [sentences](#sentences-with-your-names-in-one-go) and [house rules](#house-rules), and a sample ends with the first sentence that costs more than the page says. If a voice already has the names of the bot, and you record it with another model, they stay as they are until you tap **Record names of the bot**.
- **The limit is a promise.** Every sentence counts before ElevenLabs hears it, also a sample, and what no longer fits is never asked for. One that fails counts with what ElevenLabs says that it has cost, and as a whole one where it says nothing. The limit holds for ElevenLabs as a whole: for all its voices together, for names, samples, new calls, words for the [speakers](speakers.md) and automations. Its month is that of your account, where ElevenLabs tells it. What is said in the minutes around the turn of the month counts in both, so neither costs more than you allow.
- **Nothing beyond your account.** Recordings also stop at what your account has left, even where your limit is higher and even where your account goes on after that and charges extra. HomeDarts asks ElevenLabs before each recording, and once a minute while it runs, so credits that you buy count a few minutes later. A key without the permission for *User* can't answer that; then your limit alone counts, and the settings say so.
- **Whose month counts:** with the permission for *User*, your account tells when its month ends. Without it, HomeDarts goes by the calendar and the clock of Home Assistant. If that clock is ahead for a while, HomeDarts can begin a new month too early, and with it another limit. Once the clock is right again, all of that counts, so what is left may have to last for as long as the clock was ahead. A clock that is more than a year behind can begin a month too early as well. So a limit for the key itself is a good second guard.
- **When the limit or your credits are used up,** what is there stays and speaks, and that is most of a game: the names come first, then the scores and the calls of the great moments, then the sayings, with what you hear most in front. If you said yes, the rest follows by itself, next month or once your account has credits again. If you said no, it waits for a tap.
- **Changed your mind?** **Limit** beside the voice has all of it: the limit, the monthly recording and the names of new players and of the bot. It holds from the next sentence on, also while a recording goes on, and with 0, nothing is said any more. **Stop** ends a recording, and what is there stays.
- **Without a limit,** nothing is recorded in the settings. Samples, the names of new players and of the bot and words for the [speakers](speakers.md) together then count at most 500 characters a month. Whoever removes ElevenLabs from Home Assistant and adds it again starts without a limit.
- **A recorded voice goes on speaking without the account.** Its sounds are for your home alone; what you can share is [its recipe](#share-a-voice).
- **A voice that ElevenLabs switches off** stands last in the list, with its last day, and a voice that you recorded with one says so as well, also in the [repairs](troubleshooting.md#repairs) of Home Assistant. Whatever is recorded by then goes on speaking. After that day, HomeDarts asks for nothing more with it by itself: ElevenLabs may answer with another voice, which would then say a name in your pack. A tap still records what is missing. A voice that nobody named, but that stands in the options of ElevenLabs in Home Assistant, is different: HomeDarts [goes on asking for it](speakers.md#voice-volume-and-quiet-hours) until ElevenLabs refuses it.
- **A voice is gone,** or ElevenLabs no longer lets your account use it? The caller goes on with everything that is recorded. HomeDarts notices it once, says so below the voice and, where the voice speaks, in the [repairs](troubleshooting.md#repairs) of Home Assistant, and asks for nothing more by itself, so nothing counts in vain. New names and sentences need another voice then: record one, and the old one stays. **Try again** asks once more, for a single character, such as after you have changed your plan.

#### A new voice, right in the settings

Once ElevenLabs is connected, **Record a better voice** has **A new voice for your caller** as well. There are two ways, and with both you hear the voice before you take it.

**Choose from the library** (with a paid plan): People share their voices there. HomeDarts shows those that suit a show first, in the language of your caller. You can also search for a name or a word. Listening and taking cost nothing, and the voice takes none of your places. Characters only count once you record it.

- **How long it stays** is written at every voice. Whoever shares it can take it back, and many promise a time for that, such as 90 days or two years. If somebody takes yours back, the settings and the [repairs](troubleshooting.md#repairs) of Home Assistant say so in time, with the last day.
- **Some voices aren't in the list:** those for which ElevenLabs counts more characters than usual, and those whose every text it checks first. You can add one of them yourself at elevenlabs.io.
- **Does your voice go on December 31, 2026,** because it is one of the *default voices*? Then the voice that ElevenLabs names as its successor stands beside it. Listen to it, and take it with a tap.

**Invent a voice of your own:** Describe whom you have in mind, or tap one of the ideas, such as the showmaster or the dry expert. ElevenLabs makes three proposals of it. What they count together stands on the button before, and it comes off your limit. Taking one of them counts nothing, but needs one of your places for own voices. Please don't imitate real people.

**Your key needs more permissions for it:** *Voices* for writing as well, and *Voice Generation* on top to invent one. If something is missing, the settings say so, and a link leads to [your keys](https://elevenlabs.io/app/developers/api-keys).

#### Back to the free plan

What is recorded stays and goes on speaking, for good and without the internet. But not every voice can record anything new afterwards:

- **A voice from the library** learns nothing more without a paid plan. So record what is still missing before, and enter everybody who may play one day under **Names and words**. After the change, the settings say so, and HomeDarts asks for nothing in vain.
- **A voice of your own invention** is the better choice for it: a free account has three places for them too. But ElevenLabs hasn't firmly promised that it still says something new from here then.

Any other voice on the internet that may cost something, such as one of OpenAI, asks for a limit in the same way. Each provider has its own.

### Names and words

Whoever plays gets a sound for their name as their first game begins. **Names and words**, below the voices, takes names before anybody plays, for people who will come sooner or later and for nicknames:

- **Type them in,** with commas or one per line, or tap a person of Home Assistant or a player who is there already. Every voice that you recorded learns them at once, and every one that you record later knows them from the start. They stay although nobody has a profile with them, until you remove them.
- **A name sounds wrong?** Write beside it what it sounds like, such as *Shiv awn* for Siobhan, and tap ▶ to hear it in the voice that you chose. Only the voices get this spelling: the scoreboard writes the name as it is. The same goes for a nickname.
- **They play here:** below the names that you typed in stand the players of your boards, whose names come by themselves. ✕ deletes the player there, with the statistics, badges and records, as in the menu of the [players card](cards.md#players-card): it asks first, and with several boards it says on which. A board that isn't loaded right now, such as one that was off as Home Assistant started or that you disabled there, keeps the player and brings the name back with it: the question names it. A player of the tournament that is being played stays until it is over. Whoever only plays along as a guest has nothing to delete, and goes from the list with the game.
- **The room** of the board stands there as well, by the name of its area, since the caller greets it. With ✕, he leaves it out and no voice records its name; **Greet it again** brings it back.
- **Names are personal.** The list stays in Home Assistant, and a name goes only to the engines that you chose for your voices. Where a voice may cost something, all of it counts: each new name, each new spelling and each ▶. What stands in square or angle brackets is no stage direction for a voice: it gets a name without them. With a player whom you delete, the name and its spelling go from this list as well.

The caller needn't speak the language of the dashboard: **Language of the caller**, under **Record a better voice**, has voices of every language of HomeDarts, so a German home can have an English caller. A call that such a voice lacks is said by the browser's voice, in the language of the dashboard.

### Sentences with your names in one go

A recorded voice has a sound for every name and for the words around it, so it can say anything at once. You hear where they are glued together. While nobody throws, there is time for more: before a match, between two legs and after the last dart, the engine of the voice says such a sentence as a whole, with your names in the middle of it.

> "Alex against Sam. We've had that one today already!"

- **It never holds you up.** The scoreboard asks for the sentence while the calls before it are still being said, and waits three seconds for it at most, else you hear the recorded parts, as before. The next dart ends either of them.
- **A voice at home does it by itself.** One that may cost something only does it once you say yes: tick **Say sentences with your names in one go** under **Limit** beside the voice, and say how many characters one evening may have, 2,000 to begin with. They count to the limit of the month, which holds as well. An evening ends at six in the morning.
- **No sentence is paid twice.** Each is kept in the folder `homedarts/takes` of the media folder and is there at once the next time. It goes after 30 days in which nobody has heard it, and with the profile of a player whose name is in it, also with the nickname behind it; one with the name of a guest who never finished a leg stays for this evening. It never becomes part of the voice pack, so a pack that you share has nothing of your evenings in it.
- **Is the engine off or slow?** After three sentences in a row that didn't come in time, nobody waits for it any more, and the recorded parts speak at once. Every ten minutes, it says one sentence to show whether it is quicker by now. What came too late is kept for the next time.
- **Is the media folder full?** Then no engine is asked, as nobody should pay for what can't be kept, and the line of the voice in the settings says so.

### The sentences of those who play often

"Alex, you require 40" comes again and again, and between two darts nobody waits for an engine. So HomeDarts can record such sentences ahead, for the players who are often here. **Whole sentences**, beside a voice that you recorded, asks for whom and how many:

| How many | For each player | Characters for each, about |
| --- | --- | --- |
| **The most frequent:** who throws first, the first three legs, the first lead, and what you require at a double, such as 40, 32 and 16 | 13 | 320 |
| **Most of them** | 50 | 1,100 |
| **Nearly all** | 152 | 3,300 |

With the most frequent ones, every second sentence with a name comes in one go, and with nearly all of them, only now and then one is still put together from parts. The settings suggest the first choice, for everybody who has finished ten legs and was here in the last three months, and count the characters for your players before you say yes.

- **They come while nobody plays,** the most frequent for everybody first. A new game, a new name or a tap of yours goes before them.
- **Each is paid once and stays,** as long as the player is there and you want it, also when you delete the voice and bring it back. If a later release says a sentence in other words or in another mood, your recording goes on speaking, and nobody pays for it a second time.
- **What matters more goes first in the limit.** There is always room for what the voice still lacks and for the names of four new guests. The sentences take only what is left after that, and what doesn't fit into the month comes in the next one.
- **If the voice ends on a day,** as the *Default Voices* of ElevenLabs do on December 31, 2026, nothing comes after it. The settings say how much still fits by then, so that you raise the limit in time or choose fewer. Whatever is there by then goes on speaking, and you can still choose for whom.
- **You never pay more than you have seen.** If the voice has become dearer since your yes, nothing is recorded until you say yes to the new price. Where ElevenLabs names no price, the settings say that a sentence may count more.
- **A sentence that fails holds up no other one.** HomeDarts tries it again later, and never beyond the characters that you have seen. If it still doesn't work, the row of the voice says how many are missing, and another yes under **Whole sentences** tries again.
- **Another name is another yes.** Whoever is renamed, or gets another spelling under **Names and words**, has the name itself recorded anew, and is put together from parts until you say yes to the sentences once more. With a player whom you delete, all of them go.
- **Your own voice comes first.** Whoever has [said their name themselves](#your-own-voice) hears that and can't be chosen here, and a call of your own is heard in place of the sentence with it.
- **Another voice or another way to call** begins anew, and asks you first.
- **A voice at home** costs nothing, so take nearly all of them.

### Your own voice

Whoever wants to shout the 180 themselves does: **Say it yourself**, beside a voice that HomeDarts recorded, takes a call or a name with the microphone of your phone.

<img src="images/en/own-voice.png" alt="Say it yourself in the settings of the caller: the call One hundred and eighty is chosen, a hint asks for five seconds of quiet, and below it is the button Record" width="480">

- **Choose the call, record, listen and keep it.** What the room does around your words is cut off: the silence, the hum of a fridge, the tap on **Done**. Voices and music in the background stay in it, so ask for five seconds of quiet first. However softly you speak, your call is as loud as the others, also on [speakers](speakers.md). Where the room is loud next to your voice, a soft ending may be missing: the settings say so, and you decide once you have listened. It takes the place of the engine's, and nothing that is recorded later says it over. **Keep as another take** puts a second one beside the first, and the caller changes between them.
- **Remove your recording** gives the call back to the voice, which says it itself again. Where the voice may cost something, that waits for a tap on the button beside the voice.
- **It needs https.** Browsers give the microphone only to a secure address, such as that of Home Assistant Cloud; the settings say so where they can't have it. In the app, the phone has to allow it as well: on an iPhone under **Settings › Apps › Home Assistant**, on Android in the permissions of the app.
- **It comes along into another voice.** Whoever turns to another recorded voice, or records a new one, is asked **Take your own recordings along?** Both voices have them then, and the engine says none of it.
- **A name goes along with its player.** It stays when you rename them, which is just right for a nickname. For a new name, the dialog of the [players card](cards.md#players-card) says so and takes the new one with the microphone right there. Once a player is gone, because you deleted the profile or removed their board, nobody hears the name any more: it lies in the hidden folder `.before/own names` of the voice and is there again with the next player of that name. The bot, which may be called the same, never gets your voice. The card says that before it deletes a player, or merges one into another. To delete the name for good, use **Remove your recording** while the player is still there, or delete that folder.
- **It stays at home.** Your recording goes to Home Assistant and nowhere else. It is a file of the voice, so whoever gets the folder from you hears you.

### A voice for each player

At a party, everybody can hear who is up: each player may choose another voice of the house, and it says what they throw.

- **It says the points** of the player's visits, or in Cricket the marks, *No score* or a bust, and the game shot that wins a leg or the match. Everything else stays with the host: who throws next, what somebody requires, every single dart, the sayings, the walk-on and the prize giving.
- **Choose it** in the dialog of the [nickname](tricks.md#nicknames), on the new game screen below the name or in the menu of the [players card](cards.md#players-card). The part is called *Own caller*, and at first it says *None*: the host says everything. The button **Listen** says a 180, a 26 and a bust with the voice. The choice holds in every game, at every board of the house that knows the player.
- **The list has every voice pack that is in the house,** recorded here, [from others](#voices-from-others) or copied. Choosing one records nothing and costs nothing. The voice of an engine is recorded once as [a voice of its own](#a-better-voice) first, with its price and your limit in view; then it is in the list. Without any voice pack, the dialog says nothing about it.
- **A call is never half in one voice and half in another.** Where the voice lacks one of the sounds, or a sound would come late, the host says all of it. The one exception is the name of the winner: a voice that never recorded it leaves it out, as everybody hears whose voice it is.
- **A voice that speaks another language than the host** says only the points, so "sixty" can sound in a German round. The words stay with the host.
- **In a [team match](games.md#teams),** each player's points come in the voice of the player, and the win of the team from the host. A guest without a name and the bot have no voice of their own.
- **[Speakers](speakers.md) as well:** the calls of a speaker have the same voices.
- **When somebody [deletes the voice](#delete-a-voice),** the question names the players who chose it, and the host speaks for them. The choice stays, for the case that you bring the voice back.

The choice stays in the profile of the player and goes along with a new name. When you delete the profile, it goes at every board. And it is in the [backups](entities.md#back-up-a-board-homedartsbackup) of the board.

### Voice packs

A recorded voice is a voice pack, and so are the packs of others. A voice pack gives the caller a voice of its own: recorded calls in the media folder of Home Assistant, which the screen plays through its speaker. Its files are named as in the voice packs of [darts-caller](https://github.com/Peschi90/darts-caller), so a pack of darts-caller works as it is. The integration never changes a pack that you copied there, also one that HomeDarts recorded in another home: your players' names never go to its engine.

1. Put the pack in a folder of `homedarts/voices` in the media folder, for example `/media/homedarts/voices/russ-bray/` on Home Assistant OS, with the *Samba share* or the *File editor* app. Or [record one](#a-better-voice); for an automation, the action [`homedarts.generate_voice_pack`](entities.md#record-a-voice-pack-homedartsgenerate_voice_pack) does it, without the names of players.
2. Choose the folder under **Voice** in the settings of the caller, in YAML `caller_voice: russ-bray`.
3. Tap **Menu → Caller**. Each tap that switches it on asks for the pack again, so files you added since count from then on.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/voice-packs-dark.png">
  <img src="images/en/voice-packs-light.png" alt="How the caller speaks with a voice pack: a pack of darts-caller copied to the media folder, or one that homedarts.generate_voice_pack recorded with Piper, is a folder of homedarts/voices. When the pack has the files of a call, such as 180, busted, gameshot, matchshot or yr_40, the screen loads them with its login and plays them one after the other, with a name without a file in the browser's voice. When the pack lacks the call or a file does not load, the browser's voice says the whole call. The next call waits until this one has ended" width="560">
</picture>

| Call | Files of the pack |
| --- | --- |
| The points of a visit | `0` to `180`; `0` is "No score" |
| A bust | `busted` |
| The game shot of a leg | `gameshot`; with its number `gameshot_l2_n`, or `gameshot` and `leg_2`; then the winner's name |
| The match | `matchshot`, then the winner's name |
| Who throws first | The player's name, `first_to_throw`, then `matchon` for a match, where the pack has it, or `gameon` |
| What a player requires | `yr_40`, or `you_require` and then `c_40` or `40`; in a match, the player's name first |
| Who throws next, with `call_turn` | The player's name alone, the nearest one to `alex_calm_end` |
| A player's name | A file named like the player in lower case, such as `alex.mp3`; without one, the browser's voice says the name, and a voice that you recorded in the settings leaves it out. In other tones, if you like: `alex_calm_on`, `alex_warm_on`, `alex_whisper_on` and `alex_loud_on` where the sentence goes on after the name, `alex_calm_end` and `alex_loud_end` where it ends with it. The nearest one that is there is played |
| [Every dart](#for-blind-and-low-vision-players) | By its bed `t20`, `d16`, `single_5` in packs that HomeDarts records, else `s5` or `5`, `bull` for the 25 and `bullseye`, by its points `1` to `60`, and `outside` for a miss |
| The route of a checkout | The files of its beds; with the score, `c_62` or `62` first, and that alone where the way out is the number itself, such as single 8 with 8 left |
| The next target | `bs_target_is`, then the target: `20` or `s20`, `d16`, `t20`, `bs_any_double` for any double, `bull` for the bull and `bullseye` for the bullseye alone |
| Only in packs that HomeDarts records: Cricket and Baseball | `marks_1` to `marks_9`, `runs_1` to `runs_9`; a number that Hidden Cricket shows `shown_17`; the numbers of Random Cricket `numbers`, `s20`, `s15` and so on, `and_the_bull` |
| Only there: legs, matches and tournaments | `gameshot_set` for a set; the score in legs with a name and `leads_2_1`, or `leg_leads`, `2`, `leg_to` and `1` or `leg_zero`, or `legs_level_2` without a name; `draw`, `leg_tied`, `limit_leg` and `limit_match` for the round limit, `next_match`, a name, `against` and a name, a name and `wins_tournament` |
| Only there: a [saying](#more-than-numbers-sayings) | `say_` and its identifier, such as `say_en_bust_01`; with the name of a player in it, the parts around the name, `say_en_wait_01_1` |
| Only there: a dart left after the takeout, as somebody [deleted one](#correct-and-enter-darts) | `dart_left` for one, `darts_left` for two |
| Only there, and not in a plain one: a party | `fever_near`, `fever` and `fever_over` for the fever of the evening, `count_10` to `count_1` for its last seconds, `bows` for the bow after a match. See [the party meter](tricks.md#the-party-meter) |
| Only there: everything else | `leave_yourself` and a score, `bs_any_triple`, `player_1` to `player_4` for players without a name, `the_bot` and `the_bot_calm_on` for a bot whose name is missing, `caller_on` |

The files are `.mp3`, `.wav`, `.ogg` or `.flac`, also in folders of the pack. A call with several files, such as `gameshot.mp3` and `gameshot+2.mp3`, plays one of them at random, as in darts-caller. Every call the pack has no file for, such as the marks of a Cricket visit with a pack of darts-caller, is said by the browser's voice, as is a call whose file does not load in time. Only who throws first and the score in legs are left out where the pack has no files for them. The files of one call follow each other like the words of a sentence, without the silence and the breath at their ends and with a short pause where there would be a comma. The sounds that HomeDarts recorded are all played equally loud. Calls never talk over each other. The screen loads the files from Home Assistant with its own login, and only those Home Assistant lists for the pack: those of this game while nobody speaks, so that no call waits for the Wi-Fi.

### Voices from others

People share voices for the caller on GitHub, and administrators load one with a few taps. **Six [finished voices](free-voice.md#a-finished-voice) stand there already,** in German, English, Spanish, French and Dutch: tap **Look at it** beside one, and go on with step 3.

1. In the settings of the caller, under **Voice**, tap **Voices from others**.
2. Paste the address of its page, such as `https://github.com/owner/repository`, and tap **Look at it**. You see who made the voice, its language, how large it is, what you may do with it, whether an AI or a person speaks, and whether it has sayings without a filter.
3. Tap **Listen**, then **Load this voice**, and save.

- **HomeDarts has checked the six that stand there, and no other voice.** If somebody changed one of them on its page, HomeDarts would refuse it. For every other voice, whoever shares it is responsible for what it says, so listen first. Nothing but sounds gets into your home: every file has to be one of a call of HomeDarts and a sound indeed, and anything else stays out. You hear and load only what you have seen: when the voice has changed since you looked at it, its card stands there once more.
- **A voice with sounds that an engine has spoken** gets in only where everybody may use that voice, such as a free one of Piper. HomeDarts refuses the others, as nobody may pass them on.
- **A voice without sounds** comes as a recipe: the engine, the voice and how it calls. **Record this voice** opens [your own recording](#a-better-voice) with all of that chosen. ElevenLabs then counts it to your account, within [your limit](#elevenlabs), and wants a paid plan for a voice from its library. The page says so before, and it says when ElevenLabs no longer has the voice, as far as HomeDarts knows that without asking.
- **The names of your players:** Where Home Assistant has the same voice, **Add the names of your players** records them into it, and nothing else. Every sound that came with the voice stays as it is, and only a call that has no sound at all comes later by itself, as long as the engine is one at home that costs nothing. Without this tap, no name goes anywhere, and the caller leaves the names out. An engine on the internet, or one that may cost, asks first and says how many characters it is about, and says nothing more without another tap.
- **A newer version:** Behind **More**, **Look for a newer version** asks GitHub: ten times at most, for the same voice alone, and never for an earlier version. Your own files and the names of your players stay. A call that was recorded here stays until the new version has one of its own. Where somebody else shares the voice now, or under another licence, you read that before you load it, and another engine or another speaker by the same name is a new voice beside yours. HomeDarts never looks by itself.
- **What GitHub learns:** the address of your internet connection, as from everybody who opens the page. HomeDarts sends no login, no name and nothing about your games.
- **Home Assistant has no way to the internet?** Open the page with another device, take `voice.zip` from its latest release and unpack it into a folder of its own in `homedarts/voices`, as [below voice packs](#voice-packs).

### Share a voice

Behind **More** beside a voice stands **Share this voice**. It makes a file with everything that a page on GitHub needs, and says before what goes with it:

| Where the voice comes from | What goes with it |
| --- | --- |
| A free voice of Piper: *thorsten_emotional*, *cori*, *ljspeech*, *davefx*, *siwis*, *pim* and *ronnie* | The sounds, with the licence and the people behind the voice |
| The other voices of Piper, those of Home Assistant Cloud, Google Gemini and Google Translate, and at ElevenLabs those that stand in its public library | The recipe alone. The terms of these services or of the voice don't allow you to pass the sounds on, and everybody can record the same voice with their own engine. For one from the library of ElevenLabs, they need a [paid plan](#elevenlabs) there |
| A voice that somebody has made of a person, and every other one of which HomeDarts can't tell that everybody has it | Nothing. Its name or its number at the service alone may say who it is |
| A *default voice* of ElevenLabs, which every account once had | Nothing: ElevenLabs [switches them off](#elevenlabs), and then nobody could record it |
| Files that you have put there, as MP3 or WAV | The sounds of the calls, once you say that they are yours to share, with the licence that you choose |

The names of your players, files of your own in a recorded voice, keys and the time of the recording never go into it. HomeDarts also takes out of each sound what programs write into it unseen, such as your name, a folder of your computer or the date, and leaves out a file of which it can't, such as OGG and FLAC. Everybody sees the name that you type as yours, so a nickname is enough.

1. Fill in the name of the voice and your own, and tap **Make the file**. The browser downloads it, and Home Assistant keeps a copy in the folder of your [exports](entities.md#export-training-data-homedartsexport).
2. Unpack it. Inside are `voice.json`, up to three samples and `voice.zip`, which stays packed.
3. Create a public repository [on GitHub](https://github.com/new), with a few words on the voice and its licence in the README.
4. In this repository, choose **Releases**, **Create a new release**, give it a tag such as `1`, drop the files of step 2 into it, and publish it.
5. Try it: paste the address of the repository under **Voices from others**.

A newer version is a new release with the files of a new download, whose tag has the next number, such as `2`. Everybody has it after **Look for a newer version**. Several voices fit into one repository: count each on its own, such as `kim-1` and `sam-1`, and `kim-2` for the next version of the first. HomeDarts then never takes one for the other.

**Never share the voice of somebody who hasn't agreed,** and none of a film, a TV show or a known caller. A voice belongs to the person who speaks it.

### Delete a voice

Each voice in the settings of the caller says how much space it takes, and administrators find **Delete** behind **More** beside it. Before anything goes, the settings say what goes with it: how many files of your own are in it, also in its folders, such as walk-on songs, on which dashboards it speaks, which boards have it for all screens on the page [Sound & show](#sound-and-show), and which automations and scripts use it. Of a voice that you pay for, they also say about how many characters recording it again would cost, or that you can't record it again: ElevenLabs [switches some voices off](#elevenlabs).

An automation that records the voice itself, with the action `homedarts.generate_voice_pack`, stands apart from the others. While the voice is there, its runs cost nothing, as they record only what is missing. After you have deleted the voice, the next run records all of it again, and an engine that costs something is paid for it a second time, within the limit that you have set.

- **Afterwards,** the browser's voice speaks on these screens at once, the [speakers](speakers.md) of your home with the engine that you chose for them, and the callers of your automations speak with their text-to-speech engine. Their settings keep the name of the voice, so everything is as before once it is back.
- **For 30 days,** the voice stands under **Deleted**, below the others, and **Bring back** puts it back with all its files, without the names of players whom you have deleted since. While a new voice has its name, delete that one first.
- **After that,** it is gone for good. Only days on which Home Assistant runs count, so a wrong clock or a long holiday takes no voice away. A deleted voice takes its space until then; **Delete for good** frees it at once.
- **If you go back to an older version of HomeDarts,** it doesn't know deleted voices: each stays in `homedarts/voices` as a hidden folder such as `.piper-en.deleted-1798365600`. Rename it to `piper-en` to have the voice back, or delete the folder.

A voice that is being recorded has no **Delete** until the recording ends, and one that an automation records right now stays, with the reason. A voice whose folder is only a link to a folder elsewhere stays: remove the link yourself. For an automation, there is the action [`homedarts.delete_voice_pack`](entities.md#delete-a-voice-pack-homedartsdelete_voice_pack).

## Between games: idle mode

When no game runs, or a match or training game is decided, and nobody throws or taps for `idle_after` seconds (3 minutes by default), the scoreboard shows its panels in turn: the table or bracket of a tournament, the leaderboard, the personal bests of the board, today's darts towards the daily goal, the last match and a clock.

<img src="images/en/scoreboard-idle.png" alt="Idle mode of the scoreboard: the leaderboard with Alex, Sam and Kim, their pictures, 3-dart averages and legs won" width="760">

A dart, a new game or a tap anywhere ends idle mode; a new game screen you had opened comes back as you left it. `idle_panels` chooses the panels and their order, `idle_interval` how long each one shows. On devices set to reduce motion, the panels change without fading. [All panels](cards.md#idle-mode).

## After an update

A screen that stays on gets the cards of a new version by itself. After the update and the restart of Home Assistant, every page with a card of HomeDarts notices that there are other cards than its own, and loads itself again once nobody misses it:

- **When:** as idle mode begins, with several cards of HomeDarts on the page on the last of them, or five minutes after the last tap and the last dart. A running game or tournament holds the page, unless nobody has gone on with it for six hours; so does everything that you edit, such as the dashboard, its settings while a voice is recorded, or a field that you type in, and a tab behind others.
- **How it comes back:** in idle mode, if it was in it, with the game and its scores, and in full screen: the scoreboard fills the page at once, without Home Assistant's header and sidebar, and takes the whole screen with the first tap, as browsers want one for it. The sound of the [caller](#the-caller) comes back as after every reload.
- **The same whenever Home Assistant puts the scoreboard on the page anew:** once the connection is back, however long a slow server takes for the dashboard, when you add or rename a device or an area and the automatic dashboard follows, and when Home Assistant loads the page again after an update of its own. A screen on the wall shows what it showed before, until somebody taps it or opens another page.
- **When the old cards come again,** from the cache of the browser or of a proxy in front of Home Assistant, the page tries it once and then says so to whoever taps it. Empty that cache and load the page again; in the Home Assistant app, use *Settings → Companion app → Debugging → Reset frontend cache*.

The TV of [Home Assistant Cast](#on-a-tv-with-home-assistant-cast) keeps its cards until you cast the dashboard again.

## Stream overlay

Stream your games: the scoreboard alone, without its card, lies over the picture of your stream in OBS Studio, Streamlabs or any other software with a browser source. It shows the game and its format, every player's score, the checkout route of the player at the board, the darts of the visit, the winner and the confetti of the big moments, and between games nothing at all.

<img src="images/en/scoreboard-overlay.png" alt="The stream overlay along the bottom of the picture of the board: 501 with three legs to win a set, Alex at the board with 84 left and the route T20 D12, Sam with 375, and beside them the visit with T20 and 60 points" width="760">

1. **A user for OBS.** In **Settings → People**, add a person with *Allow login*, without administrator rights and with *Can only log in from the local network*, so that OBS can't change your settings.
2. **The view.** The [automatic dashboard](cards.md#automatic-dashboard) has a *Stream overlay* view that its tabs leave out. Its address is the one of the dashboard with `/overlay` at its end, such as `http://homeassistant.local:8123/dashboard-homedarts/overlay`; with several boards `/overlay-1`, `/overlay-2` and so on.
3. **The browser source.** In OBS, add a source **Browser** with that address, a width of 1920 and a height of 1080, and turn off *Shutdown source when not visible*, so that it stays signed in. Right-click the source, choose **Interact** and sign in once as the user for OBS.
4. **Place it.** Put the source above the camera of your stream in the scene. The overlay is see-through: OBS shows your camera wherever the overlay shows nothing.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/stream-overlay-dark.png">
  <img src="images/en/stream-overlay-light.png" alt="How the scoreboard reaches a stream in OBS: a dart lands on the board, and Home Assistant shows it on the scoreboard card of the view whose address ends in /overlay. OBS opens that address as a browser source of 1920 by 1080 pixels, signed in as a user of its own. A see-through overlay goes straight into the scene; on a key colour, the chroma key filter of OBS takes the colour out first. The scene puts the overlay above the camera of the stream, which shows the score, the route and the visit" width="480">
</picture>

In the dashboard's settings, the section *Stream overlay view* chooses the rest:

- ***Overlay* (`overlay`):** `transparent`, see-through, for a browser source; or `chroma`, on a key colour, for software that can't show see-through pages, such as a capture of a window. Add the filter **Chroma Key** to the source in OBS, with *Key Color Type* *Custom* and the key colour.
- ***Place in the picture* (`overlay_layout`):** `lower_third`, the players side by side along the bottom with the visit beside them; `corner`, a box in the top-left corner with a line for each of up to four players; or `full`, the whole picture, for a scene of its own, with the [match summary](cards.md#match-summary) and the table or the bracket of a [tournament](#tournaments) between matches.
- ***Key colour* (`overlay_color`):** The colour under a `chroma` overlay, `#00FF00` by default. Take `#FF00FF` when your room is green.

<img src="images/en/scoreboard-overlay-corner.png" alt="The stream overlay in the top-left corner on the key colour, before the chroma key filter of OBS takes the green out: 501, Alex with 84 left and the route T20 D12, Sam with 375, and below them the visit with T20" width="760">

For a view of your own, put the [scoreboard card](cards.md#scoreboard-card) with `overlay` into a view in panel mode, ideally a subview, but never the first view of a dashboard: leaving the overlay goes back to the first view.

The card:

```yaml
type: custom:homedarts-scoreboard-card
overlay: chroma
overlay_layout: corner
overlay_color: "#FF00FF"
```

- **On the dashboard, the overlay takes the whole window** and hides Home Assistant around it, the header and the sidebar too. **Escape** or a double click leaves it, always for a page of Home Assistant: the page before it when you came from one, otherwise the dashboard's first view, also when the tab showed another site before or the overlay runs alone as in OBS. In the card editor and in the edit mode of a dashboard, the overlay shows inside the card, on its key colour or on a checkerboard for see-through.
- **Nobody taps a stream:** the overlay has no new game screen, no idle mode, no keypad and no corrections; start games at the board, on a phone or on the tablet at the board. Its caller stays silent; the [dart caller](automations.md#dart-caller) or the [practice caller](automations.md#practice-caller) calls the game through your speakers instead.
- **Its own colours:** the overlay keeps light text on dark plates over any picture and whatever the theme, in the accent colour of the card for the player at the board and in gold for the winner. On a key colour it leaves out the glow of a big moment, which a chroma key would leave as a fringe; the confetti stays.
- **Clips for your highlights:** with a *Clip camera*, the [highlight photo](automations.md#highlight-photo) also records each big moment as a clip, from a few seconds before the dart, which the [highlight gallery](automations.md#highlight-gallery) plays.

## Tips

- **Films at the big moments:** put a clip for the 180, the game shot or the match [onto the scoreboard](films.md), as at a bowling alley, and a TV beside the tablet can be [the stage](films.md#a-second-screen) for them.
- **Another look:** a [skin](skins.md) gives the scoreboard other colors or a picture of its own, such as the 3D hall of [Big Show](skins.md#big-show) or the LEDs of [Pixel](skins.md#pixel), and you can make one yourself.
- **The live card on a second screen:** a phone or a second tablet with the [live card](cards.md#live-card) shows the board with every dart where it landed, next to the scoreboard.
- **Pictures of the players:** [link the players to persons](statistics.md#players-and-persons) of Home Assistant; the scoreboard, the new game screen and idle mode show their pictures, and players who are at home come first. Or give a player [a photo](#a-photo-of-a-player).
- **Light and sound:** the [light show](automations.md#light-show) and the [practice caller](automations.md#practice-caller) react to the same game, with the lights and speakers of your home.
- **Several boards:** every board gets its own *Scoreboard* view in the automatic dashboard; choose the board in the card's editor for a view of your own.
- **Accessibility:** the scoreboard follows your theme with text that stays readable in its colors, announces the winner to screen readers, marks the player at the board, reads the Cricket marks as words and Killer's hearts as lives, keeps the focus on the button you pressed, and when the device asks for reduced motion, it fills the tournament bracket without sliding and changes the panels of idle mode without fading. [Accessibility](cards.md#accessibility).

## If something is off

- **Darts are not counted:** Detection is stopped: the status at the top right says *Detection stopped*. In a running game, a large band above the scores says so after three seconds, readable from the oche and with every [skin](skins.md), and has the button **Start detection**; the new game screen's start switches it on as well, and so do the [board status card](cards.md#board-status-card) and the live card. The band comes in red when the board is offline or [reports an error](troubleshooting.md#the-board-reports-an-error), or when a camera has a problem; if the darts count all the same, it goes with the next one. Also check that *Practice game* is not *Off* and that no [online match](online-matches.md) holds the board.
- ***Board unreachable* during a game:** The board PC or its network is away. The game keeps its scores and waits. To go on meanwhile, tap **Enter the darts by hand**: the keypad shows on this screen, and *Practice manual entry* is switched on. Once the board is back, its darts count again; **Keypad** at the top puts the keypad away.
- ***The board is still waiting for the takeout* during a game:** For 15 seconds the board has seen a hand or a takeout that doesn't end, and counts no dart. Pull all darts and step back from the board. If the band stays, tap **Restart detection**: that takes a few seconds, and the game keeps its scores. A visit that is still on the board ends with it. More in [Darts are not counted after a takeout](troubleshooting.md#darts-are-not-counted-after-a-takeout).
- **The screen goes dark during a game:** The scoreboard keeps the screen on only in full screen, so tap **Menu → Full screen** at the top right. Safari and every browser on an iPhone or iPad need an `https://` address for it too; elsewhere the scoreboard says so once. Otherwise switch off the screen timeout of the tablet, or the screen saver of a kiosk; see [full screen](#full-screen).
- **The caller stays silent:** Tap **Menu → Caller** once after every reload of the page: browsers play sound only after a tap. Check the volume of the device.
- **The caller speaks with the browser's voice despite a voice pack:** The name of the pack is the name of its folder in `homedarts/voices` of the media folder, in the same case. Calls the pack has no file for are always the browser's; see the [files of a pack](#voice-packs). Files copied after the caller was switched on count after the next tap on **Menu → Caller**.
- **A voice from others doesn't load:** Home Assistant itself has to reach `github.com` and `githubusercontent.com`, without a proxy. A firewall for devices of the smart home or a DNS filter may stop it. The message in the settings says what GitHub or the network answered. Without a way, [unpack the voice yourself](#voices-from-others).
- **The new game screen does not open:** It never opens in the preview of the card editor, and not with `lobby: false`.
- **The screen shows an old version of the card after an update:** It loads the new one by itself once nobody plays or taps, see [after an update](#after-an-update). Reload the page to have it at once. In the Home Assistant app, use *Settings → Companion app → Debugging → Reset frontend cache*.
- **Idle mode starts during a game:** Idle mode waits for `idle_after` seconds without darts and taps, and only when no game runs or the game is decided. Raise `idle_after`, or set `idle: false`.
- **A tap on a dart does nothing:** The dart belongs to the bot, the card has `corrections: false`, or it is the preview of the card editor.
- **The keypad does not show:** It never shows on the TV of [Home Assistant Cast](#on-a-tv-with-home-assistant-cast), where nobody taps. Elsewhere it needs the card's `keypad: true` (in the automatic dashboard: its settings, *Scoreboard view*) and *Practice manual entry* on, and it waits while the bot is at the board. On a [dartboard without Autodarts](without-autodarts.md) it shows unless the card sets `keypad: false`, and on one [over Bluetooth](bluetooth.md) once the card sets `keypad: true`. On a screen where **Keypad** at the top of the card hid it, a tap on **Keypad** shows it again.
- **OBS shows the sign-in page of Home Assistant:** Right-click the browser source, choose **Interact** and sign in as the user for OBS; keep *Shutdown source when not visible* off, so that it stays signed in.
- **The overlay shows on a green screen:** It is set to `chroma`: add the filter **Chroma Key** to the source in OBS with the key colour, or set it to `transparent`.
- **OBS shows Home Assistant around the overlay:** The browser source of OBS before version 31 is too old to put the overlay above the page, which then shows it inside the card: update OBS.
- **The overlay covers the dashboard, and *Edit dashboard* can't be reached:** Open the address of the view with `?edit=1` at its end, such as `http://homeassistant.local:8123/darts/overlay?edit=1`: in edit mode the overlay shows inside the card, which you can then edit or delete.
- **The overlay shows nothing:** No game runs: between games the overlay leaves the picture to the stream. Start a game, and the board shows.
- **No picture next to a name:** The player has no [photo](#a-photo-of-a-player) and is not linked to a person, or the person has no picture. See [players and persons](statistics.md#players-and-persons).

More help: [troubleshooting](troubleshooting.md).
