---
description: "The seven dashboard cards: live board, training, board status, scoreboard, doubles, players and leaderboard, the automatic dashboard and the card editor."
---

# Dashboard cards

[← Documentation](README.md) · [Deutsch](cards.de.md)

The integration includes seven cards. Home Assistant loads them automatically, so no dashboard resource and no separate download from the Marketplace are needed, and a page without a darts card loads less than 20 KB of them: the cards themselves come with the first card on a page; for [Home Assistant Cast](#home-assistant-cast), the integration keeps its small module in the dashboard resources itself. Each card:

- has a visual editor and follows your theme (light or dark) and [language](README.md#languages) (English, German, Dutch, French or Spanish);
- adapts to its width, from a phone to a wall tablet;
- finds your board by itself. With several boards, choose one in the editor.

**[Try them live](https://dennis-otto.github.io/homedarts-for-autodarts/demo/index.html)**: the scoreboard, the live, training and players cards play a 501 against the bot, a Cricket game and a tournament in your browser, without Home Assistant.

To add one, edit a dashboard, select **Add card** and search for **HomeDarts**. The card picker names the cards **HomeDarts**, **HomeDarts training**, **HomeDarts board status**, **HomeDarts scoreboard**, **HomeDarts players**, **HomeDarts doubles** and **HomeDarts leaderboard**, in your language, and links each one to its section below.

**On this page:** [Live card](#live-card) · [Training card](#training-card) · [Board status card](#board-status-card) · [Scoreboard card](#scoreboard-card) · [Doubles card](#doubles-card) · [Players card](#players-card) · [Leaderboard card](#leaderboard-card) · [Automatic dashboard](#automatic-dashboard) · [Home Assistant Cast](#home-assistant-cast) · [Card editor](#card-editor) · [Accessibility](#accessibility) · [Tips](#tips)

The guides show the cards at work: [games and rules](games.md), [scoreboard at the board](scoreboard.md) and [statistics and players](statistics.md).

## Live card

`custom:homedarts-card` shows the current visit, dart by dart, on a board drawn with the geometry of the Autodarts Board Manager.

<picture>
  <source media="(prefers-color-scheme: light)" srcset="images/en/card-light.png">
  <img src="images/en/card.png" alt="Live card with visit score, dart slots, the board with blinking beds, statistics, connection chips and controls" width="760">
</picture>

- **Visit:** score, the three dart slots and a progress indicator. The latest dart is outlined. A dart with a pencil at its top right corrects with a tap: the [pad of the scoreboard](#correcting-and-entering-darts) opens below the slots, with its keys, its board, the loupe and the zoom. The bot's darts, and darts that older integrations report without their number, have no pencil.
- **Last visits:** the scores of your last five visits, colored like the training card's chart. Hover one for its darts.
- **New game:** between games, the card of the [automatic dashboard](#automatic-dashboard) has a button above the darts that opens the [new game screen](#new-game-screen) of the scoreboard. The option `scoreboard_path` gives a card on a dashboard of your own the same button.
- **Practice game:** while a [practice game](games.md) runs, it shows above the dart slots, and the board outlines the bed to aim at next. The live card and the [scoreboard](#scoreboard-card) share how they show a game, so both always tell the same.
    - **X01:** the remaining score, the checkout route and busts. Where no checkout exists, the [setup](entities.md#setup-hints) takes its place, for example *T20 T20 S17 leaves 32*, and the board outlines its first dart. "No checkout possible" appears only when no setup exists for a score that could be finished in one visit: up to 170 with double out, up to 180 without.
    - **A match:** every player with the remaining score, legs, sets and average, the player at the board highlighted; [start scores](games.md#start-scores-handicap) of their own beside the names, the two teams of a team match, and the [bot](entities.md#bot) as *Bot*. A won match shows its result in large type, for example 2 : 1, and the [match summary](#match-summary) instead of the list.
    - **[Cricket games](games.md#cricket-games):** a chalkboard with the marks of every player or team on the numbers of the game, the points and the marks per round. It dims the numbers everybody has closed, and the board outlines the next open one. Screen readers read the marks as words.
    - **[Party games](games.md#party-games):** the round or hole, the target and every player's points or, in Killer, their number and lives, and who is out.
    - **[Training games](games.md#training-games):** the target, the progress, darts and hit rate. Bob's 27 has points and round instead; the checkout training and 121 checkout the route, or the [setup](entities.md#setup-hints) with the score it leaves, and the checkout rate; Catch 40, the JDC Challenge, the singles training and 99 at treble 20 the round or part and the points, the last also the average.
    - **A bull-off:** the bed and the distance of every dart, who leads, and when a tie throws again.
    - **The bull** of Around the Clock and Halve-It, where the outer bull counts too, reads *Bull (25/50)*, and both bull beds are outlined.
- **Board:**
    - Hit beds blink in the highlight color.
    - Numbered markers show where each dart landed.
    - The board glows in the detection status color of your theme: green (success) when ready, amber during a takeout, orange (warning) when stopped, purple while calibrating, red (error) when offline, when a camera has a problem or when the board reports an error, and gray while the board reports a status that the integration doesn't know. The words beside it name the status; after a failed calibration they say *Calibration failed*, see [the board reports an error](troubleshooting.md#the-board-reports-an-error).
- **Training statistics:** darts, 3-dart average, triples, bulls and 180s of the session.
- **Connections:** Board Manager, realtime and cameras, with the marks of the [status card](#connections): a filled green dot while a link is up, a ring while it is down, a dash while it is unavailable. A screen reader says the state, such as *Cameras: Running*. Tap a chip for details.
- **Controls:** start or stop detection, reset detection and calibrate. Resetting and calibrating need a second tap to confirm. Boards without a detection switch get the start or stop button that fits the board status.
- **Keypad:** on a [dartboard without Autodarts](without-autodarts.md), the keypad of the [scoreboard](#correcting-and-entering-darts) sits below the darts, and the connections and controls are left out. Its *Undo last visit* keeps its place and waits while no visit can be undone. With `keypad: true`, a board with Autodarts gets it too while *Practice manual entry* is on. On a dartboard without Autodarts, **Keypad** beside the status hides it and shows it again, as on the scoreboard.

The board shows the visit; nothing on it reacts to a tap. Numbers, dates and times follow your [profile settings](https://www.home-assistant.io/docs/configuration/user-configuration/): number format, 12- or 24-hour clock and the time zone of the server or the browser.

<img src="images/en/card-visit.webp" alt="Animation: three darts land, their beds blink and the score adds up; the takeout empties the board" width="620">

<img src="images/en/correct-live.webp" alt="Animation: the live card shows T20 and S20 for 80; a tap on the second dart with its pencil opens the pad below the darts, a tap on T and on 20 corrects it, and the visit reads 120" width="620">

<img src="images/en/practice-checkout.webp" alt="Animation: a 141 checkout in a 501 leg. After each dart the remaining score, the route and the outlined bed change: T20 T19 D12, then game shot and a new leg" width="620">

<img src="images/en/card-match.png" alt="Live card during a 501 match of Alex and Sam: Alex at the board with 81 left and the route T19 D12, Sam with 361 left" width="760">

On a phone, the live card stacks the visit, the board, the statistics and the controls:

<img src="images/en/card-mobile.png" alt="The live card on a phone: the visit of T20, S5 and Bull for 115 points, the last visits, the board with the three darts, the training statistics and the controls" width="320">

<img src="images/en/cricket.webp" alt="Animation: Cricket between Alex and Sam. Alex closes the 20, scores 60 and hits a 19; after the takeout Sam closes the 19, scores 57 and hits a double 18" width="620">

<img src="images/en/training-game.webp" alt="Animation: Around the Clock. Each hit moves the target from 1 to 6 and outlines every bed of the next number on the board" width="620">

### Options

| Option | Values | Default | Description |
| --- | --- | --- | --- |
| `device_id` | device | first board | The board to show |
| `title` | text | board name | Card title |
| `layout` | `auto`, `horizontal`, `vertical`, `board` | `auto` | Board on the right, board below, or board only. `auto` switches to vertical on narrow cards |
| `board_style` | `classic`, `flat` | `classic` | Classic board with wires, or the flat look (*Flat* in the editor) |
| `highlight` | `visit`, `last`, `none` | `visit` | Highlight all darts of the visit, only the last one, or none |
| `blink` | boolean | `true` | Blink the hit beds |
| `show_markers` | boolean | `true` | Show dart positions |
| `show_numbers` | boolean | `true` | Show the numbers around the board |
| `show_stats` | boolean | `true` | Show the training statistics |
| `show_recent` | boolean | `true` | Show the last visits |
| `show_practice` | boolean | `true` | Show the practice game and the bed to aim at |
| `show_summary` | boolean | `true` | Show the [match summary](#match-summary) when an X01 or Cricket match ends |
| `summary_seconds` | 0–600 | `0` | How long the summary stays, in seconds; `0` keeps it until the next game starts |
| `scoreboard_path` | path | none | The view with your [scoreboard](#scoreboard-card), such as `/homedarts/scoreboard`, or only `scoreboard` for a view of the same dashboard: between games, **New game** opens the new game screen there |
| `corrections` | boolean | `true` | Correct or delete a dart of the visit with a tap on it |
| `keypad` | boolean | `false` | Show the [keypad](#correcting-and-entering-darts) for darts entered by hand while *Practice manual entry* is on |
| `show_connection` | boolean | `true` | Show the connection chips |
| `show_controls` | boolean | `true` | Show the controls |
| `accent_color` | [color](#colors) | theme primary color | Labels and main button |
| `highlight_color` | [color](#colors) | `#ffd60a` (gold) | Hit beds and the latest dart |

In detail:

- **`keypad`:** On a [dartboard without Autodarts](without-autodarts.md) it shows unless `false` is set, and on one [over Bluetooth](bluetooth.md) it starts hidden unless `true` is set.

With `layout: vertical` and `board_style: flat`, the board sits below the visit, in the flat look:

<img src="images/en/card-flat-style.png" alt="The live card in the vertical layout with the flat board style: the visit of T20, S5 and Bull for 115 points above the board, the training session and the controls below it" width="400">

With `layout: board`, the card shows the board alone:

<img src="images/en/card-board-only.png" alt="The live card in the board layout: only the board, with the three darts of the visit and the beds they hit lit up" width="400">

```yaml
type: custom:homedarts-card
layout: vertical
board_style: flat
highlight: last
highlight_color: "#00e5ff"
```

## Training card

`custom:homedarts-training-card` turns the local [training session](entities.md#training-session) into a dashboard you'll want to look at after every session.

<picture>
  <source media="(prefers-color-scheme: light)" srcset="images/en/training-card-light.png">
  <img src="images/en/training-card.png" alt="Training card with 3-dart average, heatmap, statistics tiles, most hit beds, personal bests and recent visits" width="760">
</picture>

- **3-dart average**, the number of darts and visits, and when the session started.
- **Streak and daily goal:** the [training streak](entities.md#personal-bests-streak-and-daily-goal) in days and today's darts, with a bar towards the daily goal that turns green when you reach it.
- **Are you getting better?** Whether your scoring, hitting a number, your doubles and your checkouts get better, all four on the scale of the 3-dart average, and what to practise next: *Start* begins the [training](games.md#training-plans) for it, with a second tap while a game is on the board. [What counts](statistics.md#are-you-getting-better).
- **Heatmap:**
    - Every bed is colored by how often you hit it, from a dark blue violet (rarely) through teal and green to a light yellow (most often). The colors get lighter with the hits, so they also read for color-blind players and in gray, and the legend below the board shows the counts at both ends. `heatmap_palette: thermal` brings back the former rainbow.
    - Hover or tap a bed for its count and share. Screen readers get the counts of all hit beds as a list, the most hit first.
    - In `numbers` mode, the heatmap sums each number's singles, doubles and triples instead.
    - In `positions` mode, it shows where the darts landed, from the positions the board reports: a smoothed density from blue violet (few darts) to yellow (many), with the newest 300 darts as dots. For the session, the darts of the current visit show the moment they land, as blue pins, and join the logged darts when you pull them. Below the board, the [grouping](how-it-works.md#grouping) at up to three beds aimed at, for example *T20: grouping 38 mm · 80 % within 61 mm · 6 mm left of center*, with *4 mm tighter* when the newer darts group closer.
    - In `aim` mode, it shows where the player scores the most points per dart with their own spread, from 30 darts aimed at a treble: every aim point colored by its points per dart, a ring at the best aim, and below the board the best aim against the treble 20, the treble 19 and the bull, for example *T19: best aim · 18.3 points per dart* and *T20: 17.3 points per dart -1.0*. With fewer darts, the card says how many are missing. [Where to aim](statistics.md#where-to-aim).
    - The switches above the board choose the mode and whose darts it shows: the session, or a named player with all their hits and the positions of their last 1000 darts. The most hit beds follow the choice. [How positions are kept](how-it-works.md#dart-positions).
- **Statistics:** highest visit, 100+, 140+ and 180 visits, triple rate, doubles, bulls and misses. 180s light up in gold. The 100+, 140+ and 180 counts grow when you pull the darts, once the visit is complete. *Details ›* below the tiles opens the details of the session's darts. Screen readers read every tile.
- **Most hit beds:** the top five, with count and share: of the session's darts, or of the hits a player's profile counted.
- **Personal bests:** every [personal best](entities.md#personal-bests-streak-and-daily-goal) that has a value: highest visit and checkout, the fewest darts for every start score, the best Cricket marks per round, the best session average, Around the Clock, the doubles training, Bob's 27, the 121 checkout, Catch 40, the JDC Challenge, the singles training, 99 at treble 20 and the longest training streak. The section appears with the first record.
- **Recent visits:** a bar chart of your last visits with the session average as a dashed line.
    - Bars are colored gray below 60, accent color from 60, green for 100+, orange for 140+ and gold for 180.
    - The visits come from the recorder, so the chart survives page reloads, and every visit shows, also when the turn passes at the same moment, as it does in a practice game.
    - An [undone visit](entities.md#undo-a-visit-homedartsundo_visit) leaves the chart; corrected, it comes back as a new visit. The bot's visits are left out, as they count for nobody.
- **Past sessions:** end time, duration, darts, 3-dart average and highest visit of your last five finished sessions.
- **Session controls:**
    - *Start session* and *End session* switch the [training session](entities.md#training-session) on and off. Ending needs a second tap to confirm.
    - *New session* ends the running session and starts the next one, also after a second tap.
    - The line next to the buttons tells whether a session is running or when the last one ended.
- **Training plans:** for administrators, *Training plans* in the header opens the editor of the board's own [training plans](games.md#training-plans): names, the weekdays of the plan of the day, and steps of training games with their limits. It saves them to the options of the board, where YAML still finds them.

### Options

| Option | Values | Default | Description |
| --- | --- | --- | --- |
| `device_id` | device | first board | The board to show |
| `title` | text | *Training · board name* | Card title |
| `mode` | `beds`, `numbers`, `positions`, `aim` | `beds` | Heatmap per bed, per number, of the dart positions or of where to aim |
| `player` | text | the session | A player name: the heatmap starts with that player's darts. The editor lists the named players and takes any other name |
| `board_style` | `muted`, `classic`, `flat` | `muted` | The muted board lets the heatmap stand out |
| `heatmap_palette` | `accessible`, `thermal` | `accessible` | The colors of the heatmap and the most hit beds: `accessible`, lighter with the hits, or `thermal`, the former rainbow |
| `history_size` | 5–60 | `20` | Visits in the chart; labels are shown up to 30 |
| `show_form` | boolean | `true` | Show whether you get better and what to practise next |
| `scoreboard_path` | path | none | The view with your [scoreboard](#scoreboard-card), which *Start* opens with the training; the automatic dashboard names its own |
| `show_heatmap` | boolean | `true` | Show the heatmap |
| `show_heatmap_controls` | boolean | `true` | Show the switches of the mode and of whose darts the heatmap shows |
| `show_stats` | boolean | `true` | Show the statistics tiles |
| `show_bests` | boolean | `true` | Show the personal bests |
| `show_top` | boolean | `true` | Show the most hit beds |
| `show_history` | boolean | `true` | Show the recent visits |
| `show_sessions` | boolean | `true` | Show the past sessions |
| `show_reset` | boolean | `true` | Show the session controls |
| `accent_color` | [color](#colors) | theme primary color | Labels and 60+ visits |

In detail:

- **`heatmap_palette`:** `accessible` reads for every eye and in gray; `thermal` goes from blue to red, at equal lightness.

```yaml
type: custom:homedarts-training-card
mode: numbers
history_size: 40
show_reset: false
```

On a phone, the training card stacks its sections, from the average down to the session controls:

<img src="images/en/training-card-mobile.png" alt="The training card on a phone: the 3-dart average with the streak and today's darts, the heatmap, the statistics tiles, the most hit beds, the personal bests, the recent visits, the past sessions and the session controls" width="320">

With `mode: positions` and `player: Alex`, the heatmap shows where Alex's darts landed, and below the board the grouping at each bed aimed at:

<img src="images/en/training-positions.png" alt="The heatmap in positions mode with Alex's darts: a density around the treble 20, the doubles 16 and 8 and the bull, and below the board the grouping at each bed aimed at" width="440">

The switches above the board choose the mode and whose darts the heatmap shows:

<img src="images/en/heatmap-modes.webp" alt="Animation: the heatmap switches from beds to numbers and positions of the session, then to Alex's positions and beds" width="400">

## Board status card

`custom:homedarts-status-card` shows the health of the board and gathers the maintenance actions in one place.

<picture>
  <source media="(prefers-color-scheme: light)" srcset="images/en/status-card-light.png">
  <img src="images/en/status-card.png" alt="Board status card with detection switch, Board Manager version and update, connections, CPU load, cameras and maintenance buttons" width="760">
</picture>

- **Detection:** a switch with the current status, tinted in the status color. Boards without a detection switch start and stop detection with its buttons; the switch then follows the board status.
- **Board Manager:** the installed version and, with Board Manager 2, a badge for an available update, *Update to 2.0.2 ›*. Tap it for its details.
- **Connections:** a chip for each connection of the board, with a filled green dot while it is up. [Connections](#connections) says what each one shows.
- **Board PC** (Board Manager 2): CPU and memory load, the detection frame rate and the share of darts the board corrected, each if you enabled its sensor. A value with an arrow opens its history, and so does the system line. The tile stays hidden while it has nothing to show.
- **Cameras:** a tile for every camera with its status and frame rate (if the frame-rate sensor is enabled) and its own calibration. Its name with an arrow opens the camera. A camera with a problem turns red. The keyboard focus stays on a calibration button while it asks for confirmation.
- **Maintenance:** calibrate all cameras, reset detection and restart Board Manager. Each needs a second tap to confirm.

A [dartboard without Autodarts](without-autodarts.md) has none of these; the card says so in a sentence below its status.

### Connections

The tile *Connections* has a chip for each connection. A chip shows a filled green dot while its entity is on, a gray ring while it is off, and a gray dash while it is unavailable or unknown, so its state reads without the color too, also in gray. Tap a chip to open its entity with its history, which shows when the connection changed. Hold the pointer over a chip, and its tooltip says in one sentence what it measures. A screen reader says the chip's label and its state in the words that Home Assistant shows for the entity, such as *Realtime: Disconnected* or *Board cloud: Unavailable*, and then the sentence of the tooltip.

| Chip | Entity | Filled green dot | Gray ring |
| --- | --- | --- | --- |
| **Board Manager** | [*Local connection*](entities.md#health-and-connections) | Home Assistant reaches the Board Manager in your network and reads its state. | Its reads keep failing while no realtime events arrive either, such as while the board PC is off or out of the network. |
| **Realtime** | [*Realtime connection*](entities.md#health-and-connections) | The connection for realtime events between Home Assistant and the Board Manager is open. | That connection is closed. Home Assistant then keeps reading the board, every 2 seconds while it answers. |
| **Board cloud** | [*Cloud link*](entities.md#health-and-connections), a binary sensor on Board Manager 2 and a [switch](entities.md#controls) on Board Manager 1 | The Board Manager reports its own link to Autodarts as connected. | The board reports its link in any other state. While it reports none, or Home Assistant doesn't reach the board, the entity is unavailable, and the chip shows a dash. |

In detail:

- **Board Manager:** One or two missed reads, a few seconds, keep it green.

**Only on Board Manager 1 can Home Assistant switch the board's link.** There, *Cloud link* is a switch: turning it off asks the board to end its link to Autodarts, turning it on to connect again. On Board Manager 2.0 and 2.1 it is a binary sensor, which only shows what the board reports.

**The last chip, *Board cloud*, is the board's own link to Autodarts,** as the Board Manager reports it. Its entity keeps the name *Cloud link*. HomeDarts doesn't use that link: it talks to the Board Manager in your network, and none of its local features depends on the link. Only an [online match](online-matches.md) on play.autodarts.io, and with it the online bridge, needs the board linked to Autodarts. The chip says nothing about whether you are signed in to Autodarts. Whether the board keeps its link after you sign out, and whether it works without it, is up to the Autodarts software on the board PC, such as Autodarts Desktop, not to HomeDarts. One player found that Autodarts Desktop 2.0.2 on Linux waits after every start until it has reached the Autodarts server once ([From Autodarts 1.x to 2.x](troubleshooting.md#from-autodarts-1x-to-2x)). [What leaves my network?](faq.md#what-leaves-my-network) lists what HomeDarts itself sends.

Don't mix up the entity *Cloud link*, the board's own link, with the [cloud link](online-matches.md#the-cloud-link) that HomeDarts doesn't have: HomeDarts itself has no link to the Autodarts cloud.

### Options

| Option | Values | Default | Description |
| --- | --- | --- | --- |
| `device_id` | device | first board | The board to show |
| `title` | text | board name | Card title |
| `show_connection` | boolean | `true` | Show the connections |
| `show_system` | boolean | `true` | Show the board PC load |
| `show_cameras` | boolean | `true` | Show the cameras |
| `show_controls` | boolean | `true` | Show the maintenance buttons |
| `accent_color` | [color](#colors) | theme primary color | Labels and the detection switch |

```yaml
type: custom:homedarts-status-card
show_system: false
```

## Scoreboard card

`custom:homedarts-scoreboard-card` is made for a tablet or TV next to the board: large enough to read from the oche, and it always shows what is being played.

<img src="images/en/scoreboard.webp" alt="Animation: the scoreboard during a 501 match. The turn passes between Alex and Sam after every visit, and Alex checks out 141 with T20 T19 D12 to win the match" width="760">

- **Training plans:** with no game on the board, the [plan of the day](games.md#training-plans) waits behind one tap, or first the training for your weakest skill, once it is known. During a plan, the header says the step, such as *Step 2 of 4: Bob's 27*, with *Skip* and *Stop*, and after it the scoreboard shows [what the plan brought](games.md#training-plans): each step with its number, your best before it and every new record. The live card shows the same step and buttons.
- **X01:** a tile for every player with the remaining score, legs, sets and average. The player at the board is outlined and gets the checkout route, a bust or the game shot; where no checkout exists, the [setup](entities.md#setup-hints) with the score it leaves, such as *T20 T20 S17 leaves 32*. Players with a [start score](games.md#start-scores-handicap) of their own show it beside the name, and the [bot](entities.md#bot) its level.
- **Teams:** in a team match, two team tiles such as *Alex & Kim* against *Sam & Lea*, with the shared score, the average of each partner and the partner at the board in bold. The banner names the winning team.
- **Cricket:** a large chalkboard with the marks of every player, the points and the marks per round; the next open number is shown in its top-left corner, above the numbers, and in a match the column of the player at the board frames where a dart scores in green and what to close in amber. Tactics fills it from 20 down to 10 in smaller type, Wild Mouse adds rows for doubles, triples and 3 in a bed, Cut-Throat Cricket reminds that the fewest points win, Random Cricket shows the numbers the leg drew, Hidden Cricket a question mark for every number no dart has found yet, and a team match has a column per team.
- **Party games:** the round and the target, every player's points, or in Killer their number and lives in red hearts. Golf and Baseball add a scorecard of every hole or inning with the total; after a tie, the extra rounds show as a play-off and the players out of it are dimmed. Where a leg of Killer, Round the World or Gotcha has a [last round](games.md#the-last-round), a banner counts the last three down.
- **Bull-off:** the bed of every player's dart and its distance from the center, if the board measured it. Once two darts are in, the one that leads is marked. A tie shows the banner *Tie – throw again*. Each player has one dart, as the tile of the player at the board says: a further one is grey and counts for nobody, and the tile says *The first dart counts*. The large number at the top is the distance of the dart that counts, not points; where nobody measured it, its bed stands there.
- **Training games:** the target in large type, with the progress, darts and hit rate (Bob's 27: points and round; checkout training and 121 checkout: the score, the route, or where the darts left cannot finish it the setup with the score it leaves, the checkout rate and the best score reached; Catch 40: the number, the visit and the points; the JDC Challenge: the part and the points; singles training: the round and the points; 99 at treble 20: the round, the points and the average).
- **Between games:** the title (the board name unless you set `title`) and the score of the current visit together with darts, 3-dart average, highest visit and 180s of the training session, the training streak and today's darts towards the daily goal.
- **Winner:** a banner names the winner of the match with the result, for example *Alex wins the match 3 : 2!*, until the next dart. The result counts legs, or sets in a match of sets; a match of one leg has none.
- **Match summary:** when an X01 or Cricket match ends, the [match summary](#match-summary) takes the place of the players.
- **Tournaments:** the round of the match, and between the matches the table or the bracket; see [tournaments](#tournaments).
- **Pictures:** players [linked to a person](entities.md#link-a-player-to-a-person-homedartslink_player) show the person's picture next to their name, and players with [a photo](scoreboard.md#a-photo-of-a-player) that one.
- **Visit:** the three darts of the current visit along the bottom, and beside them what the visit is worth in the game: points in X01, *6 marks* in Cricket, *1 stroke* in Golf, *2 runs* in Baseball, *1 life* in Killer. [What the visit says in each game](#what-the-visit-is-worth). While the board is empty, and between games where the big number is the visit, that tile shows the last visit instead, which two taps take back. A tap on a dart corrects it; see [correcting and entering darts](#correcting-and-entering-darts). Nothing on the card changes its height during a game: the lines for a route, a note and the details keep their room while empty, and a narrow tile keeps two lines for a long route from the start.
- **Caller:** with `caller: true`, as a dashboard that you add has it from the start, the screen at the board calls the game itself in the language of Home Assistant: English, German, Dutch, French or Spanish (other languages hear English). It calls only what counts:
    - X01: the points a visit scored, "No score" for a bust or a visit before the opening double, "you require 81" whenever the remaining score can be finished (up to 170 with double out, 180 without), "leave yourself 32" when only a [setup](entities.md#setup-hints) is possible, the game shot of a leg and the match, and a crowd that cheers after a 180 that counted. The bot is called by its first name, such as "Nora".
    - Every match: who throws first, the number of each leg that is won, and between two players the score in legs.
    - Cricket games: the marks of a visit, such as "5 marks". Shanghai, Halve-It and Bermuda: the points on the target; Count-Up and Round the World: the points of the visit; Gotcha: the points of the visit, or "No score" for a visit that went too far; Baseball: the runs, such as "3 runs". Killer, Golf, where the last dart counts, and the training games get no score calls.
    - Checkout training, 121 checkout and Catch 40: what the next attempt or visit requires, such as "You require 121".
    - Darts thrown after a bust or a game shot are not called.

    It uses the speech output of the browser, so nothing needs to be set up in Home Assistant. Browsers play sound only after a tap: tap *Menu → Caller* on the scoreboard once to switch it on, and again to mute it. The screen remembers it: after a reload, the sound comes back by itself or with the first tap on the scoreboard. The button keeps its name; its pressed state and the speaker on the button of the menu show whether the caller is on.

    An X01 visit counts from the score the integration says it started from, so a moment the screen missed, such as a takeout while a tablet woke up, never adds two visits up. A scoreboard that was away, on another view or without its connection to Home Assistant, calls and celebrates nothing that happened meanwhile: it follows the game again from the states it finds when it is back. Two scoreboards of one board in a view call each call once.

<img src="images/en/bot-match.webp" alt="Animation: a 301 match against the bot on the scoreboard. Alex throws and pulls the darts, the bot's three darts land one by one, and Alex is at the board again" width="760">

<img src="images/en/scoreboard-bot.png" alt="Scoreboard of a 301 match against the bot: Alex, who plays from a start score of 169, has 169 left, and instead of a checkout the card shows T20 T20 S17 leaves 32; the bot's tile reads Nora (Bot) Level 80" width="760">

<img src="images/en/killer.webp" alt="Animation: Killer for Alex, Sam and Kim on the scoreboard. Everybody throws for a number, Alex becomes a killer and takes Sam's lives, Kim becomes a killer too, and Alex takes the last life to win" width="760">

<img src="images/en/scoreboard-cricket.png" alt="Scoreboard in Cricket between Alex and Sam: the chalkboard with marks, points and marks per round, and T19 as the next target" width="760">

<img src="images/en/golf.webp" alt="Animation: Golf for Alex and Sam on the scoreboard. After every visit the scorecard fills: Alex plays 2, 3 and 1, Sam 4, 5 and 5, and the fourth hole is under way" width="760">

<img src="images/en/scoreboard-teams.png" alt="Scoreboard of a 501 team match: Alex and Kim with 45 left against Sam and Lea with 216, Sam at the board in bold with his average" width="760">

The [automatic dashboard](#automatic-dashboard) has a *Scoreboard* view that shows the card across the whole screen. With `full_height`, the scoreboard is exactly one screen high: every tile and table fills the room the banner, the visit and the keypad leave, with the score, the name, the route and the average in type for the oche, so nothing has to be scrolled, from an 800 × 480 display to a TV. A portrait tablet shows two players one above the other, three or four two by two. On a phone, the full-height scoreboard leaves room for the browser's address bar. The full-screen button at the top right puts the scoreboard alone on the screen, without the bars of the browser and Home Assistant's header and sidebar, and keeps the screen on meanwhile; see [full screen](scoreboard.md#full-screen). The guide [scoreboard at the board](scoreboard.md) shows how to set up a tablet or TV, the caller and idle mode step by step.

### New game screen

Choose the next game at the board, without a phone: tap **New game** below the score between games, or at the top right during a game. After a match, **Rematch** beside the result starts it once more with one tap, and the next player begins. A few seconds after a training game or a party game ends, or after the [match summary](#match-summary), the screen also opens by itself, with the last choice ready; a dart thrown instead closes it again, unless [only games in HomeDarts count](entities.md#what-counts), where no dart starts one. `lobby_after` sets how many seconds that takes, and `0` keeps the result on the screen instead.

<img src="images/en/lobby.webp" alt="Animation: on the tablet, New game opens the screen, Cricket is chosen, Sam joins Alex, the legs to win a set go up to three and the game starts on the scoreboard" width="760">

- **On the board now:** while a game or a tournament runs, the top of the screen says what is played, with what else can happen to it:
    - **Take a player out** is for somebody who stops playing, with a second tap: in a [match of three or more players](games.md#a-player-leaves) the others play on from where they are, and in a tournament the opponents get the matches still to come.
    - **A player comes late** brings somebody into the tournament, and **A player comes back** whoever left a tournament by mistake. [The rules](games.md#a-player-comes-late-or-comes-back).
    - **End game** or **Stop tournament** ends it, with a second tap.
- **Game:** every game of *Practice game*, grouped into X01, Cricket, party games and training games. `lobby_games` limits the choice.
- **Players:** up to four, in a party game up to eight, in throwing order.
    - **Choosing:** Tap a name to add the player, ▲ and ▼ to move them, which wait behind ⇅ on a narrow phone, and ✕ to remove them. The names come from the player profiles and the player name fields; players [linked to a person](entities.md#link-a-player-to-a-person-homedartslink_player) who is at home come first, with their picture and ⌂.
    - **A new name or a guest:** Type a new name, or add a guest without one; a typed name goes in as the integration keeps it, without curly brackets, percent or number signs (*Tom #2* plays as *Tom 2*), and once in any upper and lower case (*WEISS* is *Weiß*). A name that is in the list already stays in the field, with the reason above the start. With nobody chosen, one player without a name throws.
    - **A dart of their own:** A tap on the small dart beside a name, or beside a guest, [dresses it](tricks.md#your-own-dart).
    - **A nickname:** It stands below the name. A tap opens it, for one of your own, and the die beside it [rolls another one](tricks.md#nicknames). The same dialog has [a photo](scoreboard.md#a-photo-of-a-player) above it, and a [voice of the player's own](scoreboard.md#a-voice-for-each-player) and a [birthday](scoreboard.md#a-birthday) with the switch *Celebrate today* below.
    - **The bot:** In X01, the Cricket and the party games, *+ Bot* seats the [bot](entities.md#bot) after the players, and ✕ sends it home. Below the players you choose who it is: one that [adapts to you](games.md#playing-against-the-bot), with its mood, or a player from *First time ever* to *Pro*. *Set the average yourself* opens its level as a number, with − and + in steps of 10, and of 5 below 20. With the bot, up to three players play, and up to seven in a party game; where you take every seat, it sits the game out, a line says so, and it is back for the next one. The bot of the last game is there again when the screen opens, also for a party game: ✕ plays without it.
    - **By game:** Killer needs two players; training games take the first player only.
    - **Who plays with whom:** *Shuffle* draws the order and says who starts. With four players of X01 or a Cricket game, the bot included, *Two teams* plays 1 and 3 against 2 and 4, and the screen says who plays against whom and what both teams score on average. *New partners* and *Even teams* [change the teams](games.md#teams).
- **Format:** legs to win a set and sets to win, for a match of several players, with a sentence that says what they mean. For a tournament, a sentence says how the chosen format is played, and how many matches it has with these players.
- **The rule of the game:** below the chosen game stands what most depends on it, as the last game had it: the out mode of X01 and Gotcha, *Straight*, *Double* or *Master*, the target of Gotcha, the holes of Golf, the rounds of Count-Up, the order of Round the World, the halving of Bermuda and three in a bed of Wild Mouse.
- **Options:** one line says which of the other rules aren't as usual, and a tap opens them: for X01 the in mode, the bull mode *25/50* or *50/50* and *Max rounds* in steps up to 50, *With a last round* for Killer, Round the World and Gotcha without the bot, so that they end [in time](games.md#the-last-round), and the bull-off for a match, with bull-off by distance where the board offers it. A tournament opens and ends straight or double alone. In X01, *Different start scores* shows − and + for every player, which set a [start score](games.md#start-scores-handicap) of their own in steps of 100, from 101 to 1001, and *Fair start* works the [start scores](games.md#fair-start) out from the averages.
- **What it means:** below each rule, half a sentence says what the chosen value means, for somebody who has never played darts.
- **Start:** starts the game with [`homedarts.start_game`](entities.md#start-a-practice-game-homedartsstart_game), and the scoreboard shows it as soon as the integration started it. If the integration refuses the start, the screen stays with its players and shows why above the button. If detection is stopped, the start switches it on once the game started, because no dart counts without it; the screen says so above the button, as it does while the board reports an error. The start stays at the bottom of the screen while the page scrolls. On a phone, where the players are below all the games, it says who plays, and a tap on the names goes there. While a game is being played, it says that the start ends it.

The screen never opens in the preview of the card editor.

<img src="images/en/lobby-bot.png" alt="The new game screen with 501 chosen: Alex and the bot, and below them who the bot is: one that adapts, chosen and with its three moods, and the players from First time ever to Pro, each with a picture and a line" width="760">

<img src="images/en/scoreboard-lobby.png" alt="The new game screen on a landscape tablet: the games by group with 501 chosen, Alex and Sam with their pictures, Sam starting from 301, three legs to win a set, double out and the start button" width="760">

### What the visit is worth

The beds of three darts say little in many games: T18, S18 and Bull are 122 points on the board, but six marks in Cricket and a missed hole in Golf. So the tile *Visit* beside the darts says what the visit is worth in the game, *Last* says the same of the visit before, and below each dart stands what that dart counts.

| Game | What it says |
| --- | --- |
| X01, Count-Up, Gotcha | The points that count: 0 after a bust, and in X01 before the double that opens a leg with double in |
| All six [Cricket games](games.md#cricket-games) | The marks that close a number or score, such as *6 marks*; three darts on numbers that nobody needs any more are 0 |
| Golf | The strokes of the last dart, such as *1 stroke* |
| Baseball | The runs, such as *2 runs* |
| Killer | First the number that you picked, then *Killer* for the dart that makes you one, and from then on the lives that you took, such as *1 life*. With a minus, *−1 life*, it was your own |
| Shanghai, Halve-It, Bermuda | The points on the target, and what a visit without a hit costs, such as −20 |
| Round the World, Around the Clock, doubles training | The targets you hit, such as *2 hits* |
| Bob's 27, singles training, JDC Challenge, 99 at treble 20 | The points of the training game; in Bob's 27, a visit without a hit costs the double |
| Checkout training, 121 checkout, Catch 40 | What comes off the score |

Where a tile is too narrow for the words, the number stands alone, and in Cricket the sign of a chalkboard: /, X or Ⓧ. A screen reader says the words all the same.

### Correcting and entering darts

The darts of the visit along the bottom are buttons while `corrections` is on, which it is by default.

<img src="images/en/correct-dart.webp" alt="Animation: the scoreboard shows T20, S20 and T20 for 140; a tap on the second dart opens the pad, a tap on T and on 20 corrects it, and the visit reads 180" width="760">

- **Correct a dart:** tap a dart the board read wrong. A pad opens with S, D and T, the numbers 1 to 20, 25, Bull and Miss; S, D or T is set to the dart's bed. Tap the multiplier, then the number, or 25, Bull or Miss, and [`homedarts.correct_dart`](entities.md#correct-a-dart-homedartscorrect_dart) puts the dart there. The remaining score and the visit follow at once. A second tap on the dart, or *Cancel*, closes the pad. The bot's darts cannot be corrected.
- **Delete a dart:** *Delete dart* at the bottom of the pad takes away one that does not count, such as one thrown before its player's turn, with [`homedarts.remove_dart`](entities.md#delete-a-dart-homedartsremove_dart). A faint tile with a curved arrow keeps its place, and a tap on it brings the dart back until the visit ends or another dart lands. Once the darts are pulled, a line over the scores says how many darts are left and for whom, with the button of the next player beside it; on the live card, it stands below the darts. A visit entered as its score has no darts to delete.
- **Where the dart is:** *Keys | Board* at the top of the pad switches from the keys to the board. Tap the spot where the dart is: the bed follows from it, and the dart is logged there in the [dart positions](how-it-works.md#dart-positions). The dashed ring shows where the board saw the dart. A dart corrected with the keys has no position, because the board misread the spot as well. The board stays the pad's view until *Keys* is chosen, and the keypad uses it too.

    <img src="images/en/correct-dart-board.webp" alt="Animation: the board read the second dart as T20 for 180; a tap on it opens the pad, Board shows the board with a dashed ring where the board saw the dart, and a tap on the single 20 above it corrects the visit to 140" width="760">

- **Small screens:** on a card narrower than 600 pixels or a screen lower than that, such as on a phone upright or on its side, the board of a correction opens two and a half times larger around where the board saw the dart; a dart without a position and the keypad open the whole board.
    - A round magnifier switches between the two on every screen, on a phone from the board's corner as on a map: with its plus it zooms in around the dart being corrected or else the last dart with a position, with its minus it shows the whole board.
    - A finger held on the board shows a loupe above it, or beside it near the top edge, with the spot under the finger enlarged and a cross on it; the dart goes where the finger lets go.
    - Two fingers zoom up to five times and move the board, and set no dart. The loupe and the fingers work on every touch screen, also a large monitor; a mouse clicks as before.

    <img src="images/en/correct-dart-loupe.webp" alt="Animation on a phone: the board read the second dart as T20 for 180; a tap on it and on Board opens the board zoomed in around the dashed ring where the board saw it; a finger slides up from the ring, the loupe above it shows the single 20 under a cross, and where the finger lets go the visit becomes 140" width="360">

- **Keypad:** with `keypad: true`, a keypad shows while *Practice manual entry* is on, for darts the board missed or a player without cameras; on a [dartboard without Autodarts](without-autodarts.md) it shows unless the card sets `keypad: false`, for example on a TV without touch, and on one [over Bluetooth](bluetooth.md), which enters its own darts, it starts hidden unless the card sets `keypad: true`.
    - On a dartboard without Autodarts, **Keypad** at the top of the card hides the keypad and shows it again; each browser keeps its choice for the board, so the tablet at the board and a phone each keep their own. On a board with Autodarts, *Practice manual entry* switches it.
    - Every tap on a bed enters a dart with [`homedarts.throw_dart`](entities.md#enter-a-dart-homedartsthrow_dart), and the next dart starts from S again. After three darts, or once the visit is over before that, such as with *Game shot!*, the keys and the board turn grey, and the button that ends the visit stands out.
    - *Next: Sam*, with the name and the picture of whoever throws next, ends the visit without a takeout. Once the visit is over, after three darts, a bust or the dart that wins the leg, one tap is enough, before that it needs a second one. In Golf the last dart counts, so one tap keeps an early dart as well. Where that isn't decided yet, it says *Next player*. When you play alone, the button says *Next turn*, and after the dart that wins a leg *Continue*. Once the match is over, it goes.
    - While the bot is at the board, the keypad waits. Once the bot has won, it is free again, to undo the last visit or to begin the next match.
- **Score:** in X01, *Keys | Board | Score* has a third view, the score of a visit: its digits in as many rows as the numbers of the keys, the score typed and what it leaves in the head, and **OK**, which sends [`homedarts.enter_visit`](entities.md#enter-a-visits-score-homedartsenter_visit).
    - A score that no visit makes from where the player stands, such as 179, or 180 before the opening double with double in, says so, and **OK** waits for another.
    - **Questions:** A checkout asks for its darts where it could take fewer than three, and for the darts at a double where they can differ; a visit that leaves a double in reach asks for the darts at it. The answers keep the rows of the digits, so the pad keeps its height, and *Cancel* goes back to the score.
    - **With a keyboard:** A keyboard types the score too: when the score view opens, the pad takes the focus; digits type the score, Backspace takes back a digit, and Enter sends it, also while a digit of the pad has the focus. During a question, the digits of its answers answer it, and Escape or Backspace go back to the score. The pad keeps the focus after a score went in, so the next one can be typed at once, and while the bot throws, the keys wait as the pad does.
    - On a narrow pad, such as on a 360 pixel phone, the three views show icons, the dots of a keypad, the rings of the board and a sum, so they keep the line of S, D and T; their names stay their labels for screen readers.
- **On a small phone,** upright or on its side, *Keypad* and *New game* show their icons alone while the keys are open, so that the scores keep their room. On its side, the title and the buttons share one row where the screen is high enough for it, and the keys take the height below them. Where they still don't all fit, as with a party of eight, the player at the board comes into sight with the turn, and a finger scrolls to the others.
- **Undo:** the tile *Last* beside the darts shows the last visit with a curved arrow while [`homedarts.undo_visit`](entities.md#undo-a-visit-homedartsundo_visit) can take it back, for a wrong reading noticed after the darts were pulled or a typo on the keypad. A tap turns it red and asks *Undo?*, a second tap takes the visit back; it comes back to correct its darts, and the keypad's *Next player* or [`homedarts.next_player`](entities.md#pass-the-turn-homedartsnext_player) ends it again. The tile of such a visit keeps the arrow, for the visit before it. With the keypad too, the tile is the undo, so the keypad keeps the same keys after every visit.
- **Marks:** a dart that a tap corrects has a frame and a pencil at its top right; one entered or corrected by hand has a dashed frame, and the bot's darts are tinted in the accent color. On a dartboard without Autodarts, where every dart is entered by hand, only corrected darts get the dashed frame.
- **After a bust,** the keypad takes no further dart and no score: *Next player* ends the visit, and a wrong dart can still be corrected. *Visit* and then *Last* say 0, as before the double that opens a leg with double in.

On a full-height scoreboard in landscape, the pad and the keypad sit beside the scores, so the players, the visit and the pad fit the screen together. The pad and the keypad make room for the new game screen, idle mode, the match summary and a tournament's table, and never react in the preview of the card editor.

<img src="images/en/scoreboard-keypad.png" alt="The scoreboard with the keypad: Alex has entered T20 and S19 by hand, marked with dashed frames; below, S, D and T, the numbers 1 to 20, 25, Bull, Miss and Next player" width="760">

### Tournaments

During a [tournament](entities.md#tournaments), the scoreboard follows it:

- **During a match:** the title line names the round and the match, for example *Tournament · Semi-final · Match 5 of 7*.
- **Between the matches:** the [summary](#match-summary) of a match stays for *Tournament summary duration* (8 seconds), then, during *Tournament pause*, the table of a round robin, the tables of the groups, side by side with the places that go on marked, or the bracket shows, a double elimination's losers' bracket below its winners' bracket, with the next match, its round, a countdown to its start and the expected end of the tournament. Brackets of 16 and 32 places have smaller boxes. *Start now* starts it at once. During a tournament, the new game screen does not open by itself.
- **Table:** the position, matches played, won and lost, with [draws](games.md#best-of-and-draws) also drawn, legs won and lost, the leg difference, the 3-dart average (Cricket: MPR) and the points, whose title names the points of a win, a draw and a loss. The players of the next match are marked, the winner of the tournament gets 🏆. A drawn match ends with "The match is a draw, 2 : 2!", and the history lists it as a draw.
- **A player who left:** the table marks the player as *left*, and the bracket shows *w/o* instead of a score where the opponent went on without a match. *Take a player out* in the menu and on the [new game screen](#new-game-screen) lists everybody who may still have a match, and *A player comes back* everybody who left.
- **Undo the result,** between the matches and after the last one, takes the visit back that decided a match, with a second tap, while [`undo`](entities.md#undo-a-visit-homedartsundo_visit) of *Practice remaining score* allows it and `corrections` is on.
- **Bracket:** a column for every round, with the match for third place below the final; byes, open places and results; the next match is outlined. A player who goes on slides into the next round; on devices set to reduce motion, the places fill without moving.
- **Winner:** after the last match, a banner names the winner of the tournament, and the table or the bracket stays until a new match begins.
- **Caller:** with the caller on and `call_results`, it announces every match as it starts, "Next match: Alex against Sam", a drawn match, "Game shot, and the leg! The match is a draw.", and the winner of the tournament.
- **New game screen:** *Tournament* switches the screen to a tournament of named players. *Start tournament* starts it with [`homedarts.start_tournament`](entities.md#start-a-tournament-homedartsstart_tournament).
    - **Players and game:** up to eight players in a round robin and 32 in the other formats, for X01, with start scores for a handicap, or a Cricket game.
    - **Format:** round robin, knockout, double elimination or groups and knockout. With groups, you choose their number (*Auto* lets the board choose) and how many of each go on; both start from *Tournament groups* and *Tournament qualifiers per group*.
    - **Matches:** legs and sets or *Best of* a number of legs, the rules, the match for third place and a random draw; with a table, the points of a win, a draw and a loss.
    - **A tournament being played:** *Stop tournament* ends it and its game after a second tap. Starting a new one stops it first: the screen says so, and the start needs a second tap. The integration checks the new tournament before anything stops, so a tournament it refuses, such as one whose players don't fit into the groups, leaves the one being played alone and the screen with its players and the reason.
- **Several boards:** in a [tournament on several boards](games.md#a-tournament-on-several-boards), the scoreboard of every board plays its own match. Above the table or the bracket, a box for every board shows the players of its match, or when its next match starts, with the box of the card's own board outlined, and below the boxes the expected end of the tournament.
- **Idle mode:** the panel `tournament` shows the table or the bracket of the tournament being played or just finished, with its expected end, on several boards with the boxes of the boards.

<img src="images/en/tournament-table.png" alt="The round robin of four players on the scoreboard between two matches: next up Lea against Sam with a countdown, and the table with Alex first on 4 points" width="760">

<img src="images/en/tournament-groups.png" alt="32 players in eight groups of four on the scoreboard after two rounds: next up Tim against Alex in group A with a countdown, and the tables of groups A to H side by side, the first two places of every group marked as going on" width="760">

<img src="images/en/tournament-double.png" alt="A double elimination of 32 players on the scoreboard after the first round of each bracket: next up Alex against Tim in winners round 2 with a countdown, the winners' bracket up to the grand final, and below it the losers' bracket up to the losers' final, its first round played" width="760">

<img src="images/en/tournament-lobby.png" alt="The new game screen in tournament mode: X01 and the Cricket games, six players, knockout with the match for third place, and the start button" width="760">

### Idle mode

When no game runs, or a match or training game is decided, and nobody throws or taps for `idle_after` seconds (3 minutes), the scoreboard shows these panels in turn, one every `idle_interval` seconds:

| Panel | Shows |
| --- | --- |
| `tournament` | The table or the bracket of the tournament being played or just finished |
| `leaderboard` | The five best players by 3-dart average, then by legs won, with their pictures |
| `records` | The personal bests of the board and the longest training streak |
| `today` | Today's darts towards the daily goal, the 3-dart average, highest visit and 180s of the session, and the streak |
| `last_match` | The last match of several players: the game, when it ended, everybody's legs or sets and average, with a trophy for the winner |
| `clock` | The time and the date |

In detail:

- **`last_match`:** A match of sets shows its sets. In a team match, both partners of the winning team get the trophy.

Panels with nothing to show are skipped. A dart, a new game or a tap anywhere ends idle mode; a new game screen you opened by hand comes back as you left it, with the game and the players chosen. The screen changes only when the next panel is due or the clock's minute ends. On devices set to reduce motion, the panels change without fading.

<img src="images/en/scoreboard-idle.png" alt="Idle mode of the scoreboard: the leaderboard with Alex, Sam and Kim, their pictures, 3-dart averages and legs won" width="760">

### Options

| Option | Values | Default | Description |
| --- | --- | --- | --- |
| `device_id` | device | first board | The board to show |
| `title` | text | board name | Title between games; during a game the title names the game |
| `full_height` | boolean | `false` | Fill the height of the screen, for a view in panel mode |
| `show_visit` | boolean | `true` | Show the darts of the current visit |
| `show_status` | boolean | `true` | Show the board status |
| `fullscreen_button` | boolean | `true` | Show the [full-screen button](scoreboard.md#full-screen) in the menu, where the browser offers full screen or can fill the page: the scoreboard alone on the screen, without the browser's bars and Home Assistant's header and sidebar |
| `menu` | boolean | `true` | [One *Menu* button](scoreboard.md#the-menu-at-the-top) at the top right: it holds *Caller*, *Sound & show* and *Full screen*, and says how the running game is played. *New game* and the keypad stay beside it, one tap away. `false` brings each button back to the top |
| `keep_awake` | boolean | `true` | Keep the screen on while the scoreboard is in full screen, where the browser allows it: Chrome, Edge and Firefox at every address, Safari only at an `https://` address, see [full screen](scoreboard.md#full-screen) |
| `sound_button` | boolean | `true` | Show the button [Sound & show](scoreboard.md#sound-and-show) in the menu: one page for the caller, the volume, the mood of the evening, the voice, the sayings, the effects and the look |
| `caller` | boolean | `false` | Switch the caller on: the screen announces visits, what a player requires, busts and game shots |
| `call_scores` | boolean | `true` | Call the score of every visit (Cricket: its marks) |
| `call_checkouts` | boolean | `true` | Call what the next player requires when a checkout is possible |
| `call_results` | boolean | `true` | Call busts and game shots |
| `call_match` | boolean | `true` | Call who throws first, the number of a leg and the score in legs |
| `call_turn` | boolean | `false` | Call who throws next, by the name alone, in every game with two or more players, unless another call has the name already |
| `call_sayings` | boolean | `true` | Say something besides the numbers, as the board has it in its [settings](scoreboard.md#more-than-numbers-sayings) |
| `call_show` | boolean | `true` | Make a show of the match: everybody [walks on](scoreboard.md#before-a-match-everybody-walks-on), and it ends with [silence and victory](scoreboard.md#the-end-of-a-match-silence-and-victory), with music under the last third and a band for whoever wins. It needs `call_results` |
| `call_sentences` | boolean | `false` | Keep [whole sentences](scoreboard.md#the-end-of-a-match-silence-and-victory) to the end of a match, "Alex, you require 40" instead of "Alex, 40" and then only "40", with the walk-on, the music and the victory of `call_show` |
| `call_sounds` | boolean | `true` | Let a crowd cheer after a 180, and laugh, groan or clap with what the caller says |
| `call_darts` | `off`, `score`, `bed` | `off` | Call [every dart](scoreboard.md#for-blind-and-low-vision-players) as it lands: by its points, such as 60, or by its bed, such as Treble 20 or Single 8 |
| `call_route` | boolean | `false` | Call the route of a checkout, and after each dart that leaves another one the bed that comes next |
| `call_target` | boolean | `false` | Call the next target of a training or party game, such as Double 16 |
| `caller_voice` | text | empty | A [voice pack](scoreboard.md#voice-packs): the name of a folder of `/media/homedarts/voices` with recorded calls, such as a pack of darts-caller or [a voice that you recorded](scoreboard.md#a-better-voice); empty is the browser's voice |
| `caller_volume` | number, 0–100 | `100` | How loud the caller and the cheer are, in percent, beside the volume of the device |
| `lobby` | boolean | `true` | Offer the [new game screen](#new-game-screen) and the [plan of the day](games.md#training-plans) |
| `lobby_games` | list of games | every game | The games the new game screen offers, for example `["501", cricket, killer]`; the plan of the day is offered only if all its games are among them |
| `lobby_after` | seconds, 0–600 | `8` | How long the result of a game stays before the new game screen opens by itself, that of a training plan at least a minute; `0` keeps it until you tap **New game** |
| `idle` | boolean | `true` | Switch [idle mode](#idle-mode) on |
| `idle_after` | seconds, 10–3600 | `180` | Time without darts and taps before idle mode starts |
| `idle_interval` | seconds, 3–120 | `10` | Time each panel shows |
| `idle_panels` | list of panels | every panel | The panels of idle mode, in this order: `tournament`, `leaderboard`, `records`, `today`, `last_match`, `clock` |
| `show_summary` | boolean | `true` | Show the [match summary](#match-summary) when an X01 or Cricket match ends |
| `summary_seconds` | 0–600 | `0` | How long the summary stays, in seconds; `0` keeps it until the next game starts |
| `moments` | `full`, `light`, `off` | `full` | What a 180, a visit of 100 or more, in Cricket one of five marks or more, a game shot and the match show: your own [films](films.md) where there are some, otherwise a glow and confetti; `light` leaves out the films, and `off` everything |
| `moment_rules` | object | none | How much each [kind of moment](films.md#settings) may show at most: `big`, `small` and `fails`, each `full`, `light` or `off` |
| `tricks` | `party`, `normal`, `rare`, `off` | `normal` | How often [party fun](tricks.md#how-often) comes: a small surprise for darts that anybody throws. Over a stream it comes only where it is set for the overlay, in the layout `full` |
| `teasing` | boolean | `true` | Whether it may [tease about darts that went wrong](tricks.md#teasing) |
| `party_meter` | boolean | `true` | With `tricks: party`: the [party meter](tricks.md#the-party-meter), its fever and the bow after a match |
| `moments_screen` | boolean | `true` | Play the films on the whole screen, `false` only over the card |
| `moments_sound` | boolean | `true` | Play the films with their sound, after the tap that browsers want |
| `music` | boolean | as `moments_sound` | Play the [music of the skin](skins.md#music), where it has some |
| `music_volume` | number, 0–100 | `70` | How loud that is, in percent; `70` is as its author meant it |
| `tension` | boolean | `false` | The edge of the scoreboard beats like a heart [before a dart that can win](films.md#heartbeat-before-the-last-dart) the leg, the set or the match |
| `replay` | boolean | `false` | Play the clip that a camera makes of a highlight [once more in the next break](films.md#a-replay-from-a-camera) |
| `show_only` | boolean | `false` | Nothing but the big moments, for a [second screen](films.md#a-second-screen) |
| `corrections` | boolean | `true` | A tap on a dart of the visit [corrects it](#correcting-and-entering-darts); two taps on the last visit beside the darts take it back while possible |
| `keypad` | boolean | `false` | Show the [keypad](#correcting-and-entering-darts) for darts entered by hand while *Practice manual entry* is on |
| `overlay` | `off`, `transparent`, `chroma` | `off` | The [stream overlay](scoreboard.md#stream-overlay) for a browser source of OBS: the scoreboard alone over a stream's picture, see-through or on a key color; on a dashboard it takes the whole window |
| `overlay_layout` | `lower_third`, `corner`, `full` | `lower_third` | Where the overlay lies in the picture: the players side by side along the bottom, a box in the top-left corner, or the whole picture |
| `overlay_color` | color | `#00FF00` | The key colour under a `chroma` overlay, which the chroma key filter of OBS takes out |
| `details` | `normal`, `large`, `very_large` | `normal` | How large the average, the legs, the checkout route and the marks stand beside the big numbers, see [large details](scoreboard.md#large-details) |
| `skin` | text | `standard` | The [look](skins.md) of the scoreboard: the name of a skin that you have installed, such as `chalk` |
| `skin_…` | settings | the skin's | The settings of that skin, under its name, such as `skin_chalk` |
| `accent_color` | [color](#colors) | theme primary color | The player at the board, routes and the visit score |

In detail:

- **`keypad`:** On a [dartboard without Autodarts](without-autodarts.md) it shows unless `false` is set, and on one [over Bluetooth](bluetooth.md) it starts hidden unless `true` is set.

In the editor, the options of the caller, `call_…`, `caller_voice` and `caller_volume`, wait in the collapsed section *Caller options*, with the [speakers of your home](speakers.md) that the board keeps for all its cards; the new game screen, idle mode, correcting and entering darts, the big moments, and the stream overlay have collapsed sections of their own. The option `celebrations: false` of earlier releases still means `moments: off`. An overlay leaves out the status, the caller, the new game screen, idle mode, the keypad and the corrections, which nobody taps on a stream, and the match summary unless it takes the whole picture.

```yaml
type: custom:homedarts-scoreboard-card
full_height: true
caller: true
lobby_games: ["301", "501", cricket, killer]
idle_after: 300
idle_panels: [leaderboard, today, clock]
summary_seconds: 60
```

### Match summary

When an X01 or Cricket match of several players ends, the scoreboard and the live card sum it up: a column for every player, the winner's highlighted, with the result in the first row.

<img src="images/en/match-summary.png" alt="Scoreboard after Alex beat Sam 2 : 1 in 301: the match summary with legs, 3-dart average, first 9, checkout rate, highest checkout, 180s, 140+, 100+, best leg, darts at a double and darts of both players" width="760">

- **X01:** legs (and sets), 3-dart average, first-9 average, checkout rate with the legs checked out and the darts at a double, highest checkout, 180s, 140+ and 100+ visits, best leg in darts, darts at a double and all darts. Without double out, the checkout rate and the darts at a double are left out.
- **Cricket:** legs (and sets), marks per round, marks, best leg in darts and all darts.
- **How long:** until the first dart of the next game, or `summary_seconds` after the card first showed it. Then the players and the result come back, and on the scoreboard the [new game screen](#new-game-screen) opens a few seconds later. While the summary shows, the new game screen opens only with a tap, and [idle mode](#idle-mode) can take over after its idle time. `show_summary: false` switches the summary off. Between the matches of a [tournament](#tournaments), the table or the bracket follows after *Tournament summary*.

Party games keep their scores on screen. The numbers come from the `summary` attribute of the [practice remaining score](entities.md#practice-game); [how they are counted](how-it-works.md#match-summary).

## Doubles card

`custom:homedarts-doubles-card` shows the [doubles analysis](entities.md#doubles-analysis): every double hit on the double ring of the board, colored by its hit rate in the colors of the heatmap, from a dark blue violet (rarely hit) to a light yellow (about every second dart), where darts were aimed at it, and in the accent color by how often it was hit where not. The list below shows every double, the best rate first, with how often it was hit by any dart, the hits and darts aimed at it, and its hit rate; a legend below it shows the colors of the rates. The favorite double is filled. With `player`, it shows the doubles of one named player instead of everybody's; a name without a profile gets a hint to check its spelling.

<img src="images/en/doubles-card.png" alt="Doubles card: the double ring colored by hit rate from blue violet to yellow, and a list of the doubles with hits, darts and hit rate, the best first" width="760">

### Options

| Option | Values | Default | Description |
| --- | --- | --- | --- |
| `device_id` | device | first board | The board to show |
| `title` | text | *Doubles* | Card title |
| `player` | text | everybody | A player name, for that player's doubles. The editor lists the named players and takes any other name |
| `heatmap_palette` | `accessible`, `thermal` | `accessible` | The colors of the hit rates: `accessible`, lighter with the rate, like the heatmap, or `thermal`, the former scale |
| `accent_color` | [color](#colors) | theme primary color | Labels |

In detail:

- **`heatmap_palette`:** `accessible` reads for every eye and in gray; `thermal` goes from red to green, at equal lightness.

## Players card

`custom:homedarts-players-card` shows the [player profiles](entities.md#player-profiles). Two to four players stand side by side in one table, with the best value of every row marked, on a phone too; one player alone, or more than four, have a tile each. Both show the legs and matches won, the [rating](statistics.md#rating), 3-dart average, first 9, checkout rate, marks per round and the best marks per round of a Cricket leg, highest visit and checkout and the fewest darts per start score. Players [linked to a person](entities.md#link-a-player-to-a-person-homedartslink_player) show the person's picture. Below, the head-to-head records with a balance bar and the recent matches with their result and the winner in bold: the legs every player won, or the sets in a match of sets, such as *Cricket · Sets*. The card lists the latest ten matches and the rest of the last 50 behind *All 50 matches*. A tap on a match opens its [match summary](games.md#match-summary) below it, as the scoreboard showed it at the end of the match, and a second tap closes it. On request, an *Export* button downloads everything as a file; only administrators see it, as the export is an action for administrators.

**Dress a dart:** the small dart beside a name opens the editor of [the dart of this player](tricks.md#your-own-dart), for everybody.

**Manage profiles:** for administrators, the ⋮ button of a profile opens its menu: *Edit profile*, *Rename*, *Merge into …* and *Delete*. The first one opens the [photo](scoreboard.md#a-photo-of-a-player), the [nickname](tricks.md#nicknames), the [voice](scoreboard.md#a-voice-for-each-player) and the [birthday](scoreboard.md#a-birthday) of the player; each of the others asks first in a dialog and says what it does: *Rename* takes the new name, and says when another profile has it, as the two then become one, and when another [birthday](scoreboard.md#a-birthday) is saved for it, which then stays; *Merge into …* offers the other players; *Delete* says what goes for good. Where a board isn't loaded, all three say so, as a [birthday](scoreboard.md#a-birthday) that it has stays there. Where somebody has [spoken the name themselves](scoreboard.md#your-own-voice), *Delete* and *Merge into …* say as well that this recording stays, and *Rename* that the caller goes on saying the old name, with the microphone for the new one. A refusal, such as for a player of the tournament being played, shows its reason in the dialog. The arrows move through the menu, Escape and Tab close it, and the keyboard comes back to the ⋮ button after the dialog. What the actions keep and add up: [`homedarts.rename_player`](entities.md#rename-or-merge-players-homedartsrename_player) and [`homedarts.delete_player`](entities.md#delete-a-player-profile-homedartsdelete_player).

<img src="images/en/players-card.png" alt="Players card with the profiles of Alex, Sam and Kim with their pictures, their averages and personal bests, the head-to-head records of the players, and the recent matches" width="760">

- **Badges:** every player's [achievements](entities.md#achievements). An earned badge shows its tier in bronze, silver, gold or platinum, the next goal and how far the player has come; a locked badge is grayed out, with its progress where it can be counted. A player's gallery shows the badges earned and the three goals closest to being earned; *All 17 badges ▾* opens the rest, and *Show fewer* closes them again.
- **Trends:** for every player who practiced in at least two of the weeks shown, a tile per figure: 3-dart average, first 9, checkout rate, doubles rate and darts over the weeks, a line of the weekly values, and an arrow that compares the newer half of the weeks with the older half (↗ better, ↘ worse, → about the same). For the darts it compares the darts per week of the complete weeks, a week without practice with none, so the current week, which has only begun, and an odd number of weeks never tip it. Weeks without practice are a dashed stretch of the line; without both halves to compare, the tile shows no arrow.
- **Grouping:** where each player's darts land around the beds they aimed at most, in millimeters, with the change of the newer darts. [How the grouping is measured](how-it-works.md#grouping).
- **Dates:** a match or a badge of the last half year shows its day and time, such as *09/26, 8:00 PM*, and an older one its day with the year, such as *09/26/2025*.

<img src="images/en/players-badges.png" alt="Badges of Alex: earned tiers in bronze, silver and gold, each with the next goal, the progress towards it and a progress bar" width="620">

<img src="images/en/players-trends.png" alt="Trends of Alex, Sam and Kim with the 3-dart average, first 9, checkout rate, doubles rate and darts per week, and the grouping of each player at the treble 20, the bull and the double 8" width="620">

### Options

| Option | Values | Default | Description |
| --- | --- | --- | --- |
| `device_id` | device | first board | The board to show |
| `title` | text | *Players* | Card title |
| `show_evening` | boolean | `true` | Show [what the evening has brought](statistics.md#the-evening) |
| `show_head_to_head` | boolean | `true` | Show the head-to-head records |
| `show_matches` | boolean | `true` | Show the recent matches |
| `show_badges` | boolean | `true` | Show the badges |
| `show_locked` | boolean | `true` | Show the next goals and, on demand, every locked badge; without them, players without a badge are left out |
| `show_trends` | boolean | `true` | Show the trends |
| `trend_weeks` | 4–12 | `12` | Weeks in the trends |
| `show_spread` | boolean | `true` | Show the groupings |
| `export` | boolean | `false` | Show an *Export* button. It exports the sessions, matches and profiles with [`homedarts.export`](entities.md#export-training-data-homedartsexport) to `homedarts/exports` in the media folder and downloads the file through Home Assistant with your login. |
| `export_format` | `auto`, `csv`, `csv_semicolon`, `json` | `auto` | Format of the export. `auto` takes the CSV that fits the number format of your profile: `csv_semicolon` with a decimal comma, which Excel opens in columns in German, French, Spanish and Dutch, else `csv`. CSV comes as a ZIP file with one table each |
| `accent_color` | [color](#colors) | theme primary color | Labels, the balance bars, progress and trend lines |

In detail:

- **`export`:** Exports contain player names, so only administrators can export and download; for other users, such as the one of a wall tablet, the export fails.

## Leaderboard card

`custom:homedarts-leaderboard-card` ranks the records of all named players, the [rating](statistics.md#rating) first. The leader of each record gets the crown, the next places follow.

<img src="images/en/leaderboard-card.png" alt="Leaderboard card with the period switch and the records highest rating, best average, highest checkout, most 180s, fewest darts in 501, best Cricket MPR, longest streak, most badges and most darts, each with the leader and two more places" width="760">

| Record | All time | Last 4 weeks, this week |
| --- | --- | --- |
| Best average | The player's 3-dart average in X01 | The average of the X01 legs that ended in the period |
| Highest checkout | The highest checkout with double out | The same, in the period |
| Most 180s | X01 visits that scored 180 | The same, in the period |
| Fewest darts, 501 | The fewest darts of a won 501 leg with double out | The same, in the period |
| Best Cricket MPR | The best marks per round of a won Cricket leg | The same, in the period |
| Longest streak | The longest run of days with darts | – |
| Most badges | Achievement tiers unlocked | Tiers unlocked in the period |
| Most darts | Darts thrown in practice and training games | The same, in the period |

A period covers whole weeks from Monday: *This week* the current week, *Last 4 weeks* the current week and the three before. Players share a place when their values are equal. The switch at the top changes the period until the card's configuration changes.

### Options

| Option | Values | Default | Description |
| --- | --- | --- | --- |
| `device_id` | device | first board | The board to show |
| `title` | text | *Leaderboard* | Card title |
| `period` | `all`, `month`, `week` | `all` | All time, the last four weeks or this week |
| `show_period` | boolean | `true` | Show the period switch |
| `limit` | 1–5 | `3` | Places shown per record |
| `accent_color` | [color](#colors) | theme primary color | Labels and the period switch |

```yaml
type: custom:homedarts-leaderboard-card
period: month
limit: 5
```

## Automatic dashboard

Instead of arranging the cards yourself, let the integration build a whole dashboard:

1. Go to **Settings → Dashboards → Add dashboard**.
2. Choose **HomeDarts**.

For every board, the dashboard gets up to six views in its tabs, the stream overlay and the view of the big moments, which update themselves when you add a board or enable entities. Home Assistant shows each tab by its icon alone, without the name of its view, as in the pictures below. So the tab with the heart and its pulse line is the **Board** view, the state of the board, with the board status card and, headed *Board settings*, the settings of the board.

| View | Tab | Contents |
| --- | --- | --- |
| **Live** | Bullseye with an arrow, `mdi:bullseye-arrow` | The live card across the full width, so the board and the game stay in sight on a phone too; between games, **New game** leads to the new game screen of the scoreboard |
| **Scoreboard** | Scoreboard, `mdi:scoreboard-outline` | The [scoreboard card](#scoreboard-card) across the whole screen, for a tablet or TV at the board |
| **Training** | Chart in a box, `mdi:chart-box-outline` | The training card, the [doubles card](#doubles-card), the daily goal, the streak and the last personal best, graphs of your darts and averages, and the training settings |
| **Players** | Group of people, `mdi:account-group` | The [players card](#players-card) and the [leaderboard](#leaderboard-card); before the first game, they say how players get there |
| **Game settings** | Sliders, `mdi:tune-variant` | The way to a new game, and what the next one starts with: the game and its players, the rules of X01, the next [tournament](entities.md#tournaments), the rules of single games, the bot and the keypad |
| **Board** | Heart with a pulse line, `mdi:heart-pulse` | The [power and the light](#power-and-light) of the board, the board status card, the board settings, the Board Manager update and how well the board detects |
| **Stream overlay** | None | The scoreboard as the [stream overlay](scoreboard.md#stream-overlay) of a browser source in OBS, see-through along the bottom of the picture |
| **Big moments** | None | A [second screen](films.md#a-second-screen), such as a TV beside the tablet: nothing but the big moments, with your films |

In detail:

- **Training:** The graphs show the darts per day of the last 30 days (from long-term statistics, which Home Assistant compiles hourly), the 3-dart average of the last 7 days, the practice legs per day, and the first 9 average, checkout rate and doubles rate of the practice game. The settings say [what counts](entities.md#what-counts), every dart or only your games in HomeDarts, start sessions automatically and end them after a pause.
- **Game settings:** Every setting of the games is here, also those that the new game screen sets for the next game. The names and the start scores show for as many players as the next game has, and the settings of a tournament those that its format uses.
- **Board:** The power and the light show once the options of the board name them. How well the board detects is the share of darts it corrected and, on Board Manager 2, its *Calibration problem* and *Calibration error*. A [dartboard without Autodarts](without-autodarts.md) has only the power and the light here, and no such view without them.
- **Stream overlay and Big moments:** The tabs leave them out; their addresses are the one of the dashboard with `/overlay` and `/show` at its end.

The **Live** view:

<img src="images/en/dashboard-live.png" alt="The Live view of the automatic dashboard: the live card with the current visit, its three darts, the last visits, the training session and the board" width="760">

The **Scoreboard** view:

<img src="images/en/dashboard-scoreboard.png" alt="The Scoreboard view: the scoreboard across the screen with the current visit in large digits, the session figures and the button for a new game" width="760">

The **Training** view:

<img src="images/en/dashboard-training.png" alt="The Training view: the training card with the daily goal, the 3-dart average, the hit map and the statistics" width="760">

The **Players** view:

<img src="images/en/dashboard-players.png" alt="The Players view: the profiles of five players with their averages and personal bests, and their head-to-head records" width="760">

The **Game settings** view:

<img src="images/en/dashboard-games.png" alt="The Game settings view: the way to a new game, the game with its players and their names, and beside them the rules of X01" width="760">

The **Board** view:

<img src="images/en/dashboard-board.png" alt="The Board view: the dartboard socket and the board light, each with its toggle, above the board status card with the detection, the Board Manager, the connections and the cameras, beside the board settings, the software update, the correction rate and, on Board Manager 2, the calibration problem and the calibration error" width="760">

The game settings also have *Bull-off by distance* among the practice rules and *Tournament summary duration* among the tournament settings. Most games need none of them: the scoreboard's [new game screen](#new-game-screen) sets the game, the players and the rules.

The scoreboard of a dashboard that you add has the button of the [caller](scoreboard.md#the-caller) in its menu from the start, who stays silent until somebody taps it. A dashboard from before stays as it is: to have the button there, open its settings, the pencil at the top right, on a phone the menu (⋮) → **Edit dashboard**, and switch on **Caller** in the section *Scoreboard view*.

In YAML, the whole dashboard is one line; `device_id`, `title`, `theme`, `scoreboard` and `overlay_view` are optional. `theme` names a theme of Home Assistant for the views of this dashboard alone; the bar with the tabs, the stream overlay and everything else keep their look. A theme of two modes is light or dark as your Home Assistant is, so one that only has a dark mode does nothing while Home Assistant is light. `scoreboard` sets options of the scoreboard view's card: `caller`, `keypad`, `corrections`, `idle`, `lobby_games`, `idle_panels`, `fullscreen_button`, `keep_awake`, `details`, `moments`, `moment_rules`, `tricks`, `party_meter`, `teasing`, `moments_screen`, `moments_sound`, `tension`, `replay`, and `skin` with the settings of a [skin](skins.md), as described for the [scoreboard card](#scoreboard-card). `overlay_view` sets `overlay`, `overlay_layout` and `overlay_color` of the stream overlay. Options you leave out keep the card's defaults; the stream overlay is see-through. The type `custom:homedarts-dashboard`, which *Add dashboard* takes, is the same with `caller: true` where you say nothing else.

```yaml
strategy:
  type: custom:homedarts
  device_id: 0123456789abcdef   # only this board
  title: Darts
  theme: Midnight   # one of your themes
  scoreboard:
    caller: true
    keypad: true
    lobby_games: ["501", cricket, killer]
    idle_panels: [leaderboard, clock]
  overlay_view:
    overlay_layout: corner
```

To choose the board, the title, the theme or the scoreboard's options later, select the pencil at the top right of the dashboard, on a phone its menu (⋮) → **Edit dashboard**. Home Assistant shows the dashboard's own editor, with the scoreboard's options in the section *Scoreboard view* and those of the stream overlay in *Stream overlay view*:

<img src="images/en/strategy-editor.png" alt="The editor of the automatic dashboard with the board and the title" width="608">

If the chosen board is removed from Home Assistant, the dashboard says so instead of showing empty views; choose another board or clear the choice to show every board. To customize the views themselves, choose **Take control** in the menu (⋮) of that editor. Home Assistant then turns the generated views into a normal dashboard that you can edit; it no longer gets the views of later releases, so prefer the dashboard's own settings where they are enough. The power and the light of the board need no **Take control**: the [options of the board](#power-and-light) name them.

### Power and light

The Board view switches the socket that powers your whole setup and the light of the board, once the options of the board name them:

1. Go to **Settings → Devices & services → HomeDarts for Autodarts** and open **Configure** (the cog) of your board.
2. Choose the socket's switch under **Power**: a switch, or a toggle helper. Choose the light under **Light**: a light, or the switch of its socket.
3. Submit.

The Board view of that board then shows each as a tile with its toggle, above the board status card, the power first; the next time the dashboard loads, it has them. Either one is optional, and a dartboard without Autodarts gets a Board view with these tiles alone. Empty a field to take its tile away again. An entity that you remove from Home Assistant later shows no tile, and its tile comes back with it.

The integration never switches them by itself, and the board behaves as before: saving only the power or the light doesn't restart the board. To switch them with the board, such as the light when the detection starts, use an automation, see [Start and stop detection automatically](automations.md#start-and-stop-detection-automatically). A light ring that you switch on while the detection runs can keep the board from seeing darts: [Restart the detection after the light](automations.md#restart-the-detection-after-the-light) is the fix.

## Home Assistant Cast

[Home Assistant Cast](https://www.home-assistant.io/integrations/cast/#home-assistant-cast) shows a dashboard on a TV through a Chromecast, or on a Google Nest Hub, without a browser on the device. The cards and the automatic dashboard work there too: Cast loads the dashboard resources of Home Assistant, and the integration keeps its small module there, `homedarts-strategy.js`, in the folder of its version under `/homedarts/`, such as `/homedarts/2.8.2-0123abcd/homedarts-strategy.js`. That module brings the cards along as soon as the dashboard shows one. The integration brings it up to date with every start of Home Assistant and removes it with its last board; a resource for `homedarts-card.js` from an earlier release goes by itself. *Settings → Dashboards → ⋮ → Resources* lists the module when advanced mode is on in your user profile. Browsers stay as they are: they load it once, as a resource and as part of Home Assistant.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/cast-dark.png">
  <img src="images/en/cast-light.png" alt="How the cards reach a TV through Home Assistant Cast: a phone at cast.home-assistant.io or the action cast.show_lovelace_view casts a dashboard. The Chromecast opens the receiver of Home Assistant Cast, which signs in to Home Assistant over HTTPS and reads the dashboard and its resources. The integration keeps its small module there, at the address of its version, from every start of Home Assistant until its last board is deleted. The receiver loads the module from Home Assistant, which brings the cards along for the first card of the dashboard, and the TV shows the dashboard with the scoreboard." width="560">
</picture>

- **Resources in YAML:** if your configuration keeps the resources in YAML (`resource_mode: yaml`, or the older `mode: yaml`, under `lovelace:`), the integration can't add any. Add the lines yourself and restart Home Assistant:

    ```yaml
    lovelace:
      resource_mode: yaml
      resources:
        - url: /homedarts/homedarts-strategy.js
          type: module
    ```

    Without a version in the address, browsers ask on every load whether the module changed, so they never keep an old one. They load the module a second time at this address, so add the lines only if you cast. Lines for `homedarts-card.js` from an earlier release can go: they load all the cards on every dashboard.

- **After an update,** restart Home Assistant and cast the dashboard again.

The guide [scoreboard at the board](scoreboard.md#on-a-tv-with-home-assistant-cast) shows how to cast the scoreboard to the TV next to the board.

## Card editor

All options can be set in the visual editor. It is a form of Home Assistant, so it looks and works like the editors of the built-in cards:

- The device picker offers only the boards of HomeDarts.
- Switches show their default until you change them; lists name their default below the field.
- The caller options, the new game screen and idle mode of the scoreboard wait in collapsed sections; the doubles card offers the named players.
- *Look* of the scoreboard lists the [skins](skins.md) that you have installed, with the settings of the chosen one below.
- An option the form cannot show, such as a mistyped `layout`, sends the editor to the code view with a message that names it.

<img src="images/en/card-editor.png" alt="The visual editor of the live card" width="608">

### Colors

`accent_color` and `highlight_color` use Home Assistant's color picker. Choose a theme color such as *Primary*, *Accent* or *Red*, which follows your theme, or type any CSS color, for example `#00e5ff`, `rgb(0 229 255)` or `var(--accent-color)`. A theme variable counts without a fallback only, as `var(--name)`. An empty field, or a value that is not a color, uses the default.

Text in the accent color is mixed with your theme's text color, and buttons filled with it are darkened, so both stay readable with the light primary colors of Home Assistant's default themes.

## Accessibility

The cards work with a keyboard, with a screen reader and without animations:

- **Keyboard:** every control is a button with a visible focus ring in the accent color. The statistics of the training card open their details with a button of their own; the board of the live card only shows the visit, so the keyboard passes it. The calibration buttons of the status card keep the focus while they ask for confirmation. On the new game screen and the pad of the scoreboard, a button keeps the focus after it is pressed, and the score view of the pad takes the focus itself where its keys come and go, so the digits and Enter of a keyboard always reach it; and a name being typed keeps its text and caret while the screen updates; Enter adds the name you typed. When the scores of a full-height scoreboard scroll, on a phone with the pad open, the keyboard reaches and scrolls them too.
- **Screen readers:** buttons without a text have a label, for example "Move Alex up" on the new game screen.
    - The live board reads the darts of the visit, such as "Dartboard with the current visit: T20, S5, Bull", the chart of recent visits reads their scores, a dart of the scoreboard's visit its bed, points and what a tap does, Cricket marks read as words and Killer's hearts as lives.
    - The player at the board is marked as the current one and the winner is named, not only colored.
    - The status of the board and the winner of a match are announced when they change, and only then; the new game screen reads out a new stepper value and what holds the start back.
    - The detection toggle of the status card is a switch, and the caller button and the options of the new game screen say whether they are on.
- **Reduced motion:** when the device asks for reduced motion, hit beds stop blinking and the latest dart stops pulsing; both stay highlighted. The panels of idle mode change without fading, and the places of a tournament bracket fill without sliding.
- **Color and contrast:** the cards take their colors from your theme, light or dark, and never rely on color alone: the board status comes with a text, the colors of the heatmap and of the doubles card get lighter with the hits, so they also read for color-blind players and in gray, with the numbers at both ends of the legend and the count of a bed on hover or tap, the Cricket marks are symbols, and a connection chip shows a filled dot, a ring or a dash and says its state to a screen reader.
    - Text in the accent color, gray text on tinted tiles and the colors of the doubles card are mixed for a contrast of at least 4.5:1; players who are out are faded by color, not transparency.
    - In Windows' high contrast mode, pressed buttons get an outline, and the chips keep their marks.
    - Choose an `accent_color` and a `highlight_color` with enough contrast to your theme, or use a high-contrast theme, which the cards follow.
- **Touch:** on a touch screen, the small buttons, such as *New game*, the caller, the period switch and *Export*, are at least 40 pixels high.
- **Hints on a tap:** what a mouse shows as a tooltip, a tap with a finger or a pen shows in a small bubble over the card, without moving anything: the darts of a last visit on the live card, a visit in the training chart and its average line, a trend arrow on the players card, the column names of a tournament's table, a double on the doubles card, a camera's dot on the status card and the hint of a setup. Another tap, Escape or five seconds close it. Controls such as the caller do what they do; their tooltip stays for the mouse.
- **Blind and low-vision players:** the caller of the scoreboard calls every dart, the route of a checkout and the next target of a training or party game, so the board can be played without seeing it ([for blind and low-vision players](scoreboard.md#for-blind-and-low-vision-players)).
- **Language:** the cards follow the language of your Home Assistant profile, and numbers, dates and times its formats.
- **Checked with every change:** [axe-core](https://github.com/dequelabs/axe-core) checks every card in a real browser against WCAG 2.1 at levels A and AA, on a laptop and a phone, in the light and the dark theme ([accessibility check](development.md#accessibility-check)).

## Tips

- **Wall tablet:** the live card with `layout: vertical` fills a portrait screen. The board scales with the card. For a landscape screen at the board, use the [scoreboard](#scoreboard-card).
- **Combine:** put the live card and the training card next to each other in a sections view with two columns.
- **Several boards:** add one card per board and choose the board in each card's editor.
- **Cached old version:** after an update, the card URL changes automatically, and an open page [loads the new cards by itself](scoreboard.md#after-an-update) once nobody misses it. If a browser still shows an old card, reload the page. In the companion app, use *Settings → Companion app → Debugging → Reset frontend cache*.
- **Dashboards from version 1.x:** up to version 1.18, the cards were called `custom:autodarts-card` and so on, and the flat look was `board_style: autodarts`. The takeover renames them in the dashboards that Home Assistant keeps; in a dashboard in YAML, replace `custom:autodarts` with `custom:homedarts` and `board_style: autodarts` with `board_style: flat` ([what you change yourself](new-name.md#what-you-change-yourself)).
- **Download size:** all cards come in one module and their texts in a small file per language, compressed to about 180 KB together. A browser downloads it on its first visit and after an update and keeps it until the next one, so only the first load of a dashboard waits for it on a slow connection.
