<div align="center">

<img src="https://raw.githubusercontent.com/Dennis-Otto/homedarts-for-autodarts/main/custom_components/homedarts/brand/icon.png" alt="The icon of the integration: a house with a dartboard" width="96" height="96">

# HomeDarts for Autodarts

**Your Autodarts board, live in Home Assistant: local, realtime and ready for automations.**

[![In the Home Assistant Marketplace](https://img.shields.io/badge/Marketplace-catalog-41BDF5.svg?logo=homeassistant&logoColor=white)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Dennis-Otto&repository=homedarts-for-autodarts&category=integration)
[![Latest release](https://img.shields.io/github/v/release/Dennis-Otto/homedarts-for-autodarts?label=release)](https://github.com/Dennis-Otto/homedarts-for-autodarts/releases)
[![Installations of HomeDarts that share their statistics with Home Assistant](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fanalytics.home-assistant.io%2Fcustom_integrations.json&query=%24.homedarts.total&label=active%20installations&color=41BDF5&logo=homeassistant&logoColor=white)](https://dennis-otto.github.io/homedarts-for-autodarts/roadmap.html#reach)
[![Home Assistant 2026.8 or newer](https://img.shields.io/badge/Home%20Assistant-2026.8%2B-41BDF5.svg?logo=homeassistant&logoColor=white)](https://www.home-assistant.io/)
[![Documentation](https://img.shields.io/badge/docs-website-526CFE.svg?logo=materialformkdocs&logoColor=white)](https://dennis-otto.github.io/homedarts-for-autodarts/)

[**Documentation**](https://dennis-otto.github.io/homedarts-for-autodarts/) · [**Try it live**](https://dennis-otto.github.io/homedarts-for-autodarts/demo/index.html) · [**Skins**](#make-it-yours) · [**Deutsche Anleitung**](https://dennis-otto.github.io/homedarts-for-autodarts/de/) · [Nederlands](https://dennis-otto.github.io/homedarts-for-autodarts/nl/) · [Français](https://dennis-otto.github.io/homedarts-for-autodarts/fr/) · [Español](https://dennis-otto.github.io/homedarts-for-autodarts/es/) · [Does it fit my board?](#does-it-fit-my-board) · [Quick start](#quick-start) · [Changelog](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/CHANGELOG.md) · [💛 Sponsor](https://github.com/sponsors/Dennis-Otto)

</div>

**HomeDarts for Autodarts** makes your dartboard part of your smart home. A tablet or TV at the board becomes the scoreboard, a caller announces the score, your lights flash for a 180, and every dart counts for your statistics. With a [skin](#make-it-yours), it all looks like a TV final, a machine of the eighties or whatever you make of it. X01, Cricket, party games, training, tournaments and a bot are included.

It runs in [Home Assistant](https://www.home-assistant.io/), the free software for a smart home, in your own network. HomeDarts itself needs no account and no cloud, and costs nothing.

<img src="https://raw.githubusercontent.com/Dennis-Otto/homedarts-for-autodarts/main/docs/images/en/hero.webp" alt="Animation: a 301 match on the live card and the scoreboard side by side. Alex throws three triple 20s, the beds light up and the scoreboard counts down to 121; Sam scores 85; Alex checks out 121 with T20, outer bull and D18 for the game shot" width="100%">

**[Try the cards live in your browser](https://dennis-otto.github.io/homedarts-for-autodarts/demo/index.html)**: a 501 against the bot, a Cricket game and a tournament, played by the integration at a simulated board and shown by its cards, on a phone too and in all five languages. Nothing to install.

HomeDarts for Autodarts is an unofficial community project, not affiliated with Autodarts. Up to version 1.18 it was called Autodarts; [From Autodarts to HomeDarts](https://dennis-otto.github.io/homedarts-for-autodarts/new-name.html) explains the new name and how HomeDarts takes over your boards.

## Make it yours

**Your board, your show.** A skin turns the scoreboard into something else entirely, with a stage, sounds and music of its own. Two are ready for you, both free, and you can make one yourself.

### Big Show

**A TV final for your dartboard:** a hall in 3D, a crowd that holds its breath, and your name in gold when you win.

<a href="https://github.com/user-attachments/assets/ec06927b-9c95-49b5-9c05-b1ef95676149"><img src="https://raw.githubusercontent.com/Dennis-Otto/homedarts-for-autodarts/main/docs/images/skins/big-show-en.webp" alt="The film of Big Show: Alex walks onto the stage of a hall in golden letters, three darts land in the treble 20, and a golden 180 stands between fire and paper. Tap to play it with sound" width="100%"></a>

Everybody walks on in letters of gold, the darts stick where yours really landed, and the closer the leg, the more of the band plays. One dart for the match, and the hall goes dark. You don't need a 180 for a show either: small surprises come for beginners as often as for strong players.

<img src="https://raw.githubusercontent.com/Dennis-Otto/homedarts-big-show/main/pictures/en/moments.jpg" alt="Four pictures of Big Show: the hall in the dark with a light on the bull and the words For the match, a golden 180 between fire and paper, the name Alex in gold, and the figures of the evening in a row in front of it, a dart with a crown in the middle" width="100%">

[![Open your Home Assistant instance and show Big Show in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Dennis-Otto&repository=homedarts-big-show&category=plugin)

**[Try Big Show in your browser](https://dennis-otto.github.io/homedarts-for-autodarts/playground/index.html?repo=Dennis-Otto/homedarts-big-show)**, before you install anything · [What it can do](https://github.com/Dennis-Otto/homedarts-big-show)

### Pixel

**The LED dart machine of the eighties:** every game on a wall of lamps, and a 180 that rolls in like a jackpot.

<a href="https://github.com/user-attachments/assets/d9af5944-a280-4c71-8e0d-be495440e593"><img src="https://raw.githubusercontent.com/Dennis-Otto/homedarts-for-autodarts/main/docs/images/skins/pixel-en.webp" alt="The film of Pixel: a 301 match on a wall of LEDs, a 180 that rolls in like a jackpot, with sparks, and Killer for eight. Tap to play it with sound" width="100%"></a>

[![Open your Home Assistant instance and show Pixel in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Dennis-Otto&repository=homedarts-pixel&category=plugin)

**[Try Pixel in your browser](https://dennis-otto.github.io/homedarts-for-autodarts/playground/index.html?repo=Dennis-Otto/homedarts-pixel)** · [What it can do](https://github.com/Dennis-Otto/homedarts-pixel)

Select **Install**, then choose the skin at the scoreboard under **Menu → Sound & show → Look**. [More about skins, also with HACS →](https://dennis-otto.github.io/homedarts-for-autodarts/skins.html)

### Make your own skin

In the **[playground](https://dennis-otto.github.io/homedarts-for-autodarts/playground/index.html)**, a skin is running already, right in your browser: change a color or a line, and you see it at once, in every game, on a TV, a tablet and a phone. *Check my skin* says what is wrong, and an AI helps if you like. Nothing to install.

<p align="center"><a href="https://dennis-otto.github.io/homedarts-for-autodarts/playground/index.html"><img src="https://raw.githubusercontent.com/Dennis-Otto/homedarts-for-autodarts/main/docs/images/en/first-skin.webp" alt="Animation in five steps. 1: in the playground, a skin is running on a scoreboard, beside its code. 2: another color is chosen, and the scoreboard has it. 3: two ideas are selected, and the scores get bigger and glow. 4: the skin shows on a TV, a tablet, a phone and in a column at once. 5: Check my skin says that there is nothing to complain about" width="600"></a></p>

[Your first skin in ten minutes →](https://dennis-otto.github.io/homedarts-for-autodarts/first-skin.html)

### And everything around it

- **The voice:** a caller with [the voice you like](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html#a-better-voice), from ElevenLabs, from Piper in your own home or [recorded by yourself](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html#your-own-voice), as nice or as cheeky as your evening can take, up to [Ragebait](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html#ragebait)
- **The players:** [photos](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html#a-photo-of-a-player), [nicknames](https://dennis-otto.github.io/homedarts-for-autodarts/tricks.html#nicknames) and [a caller for each player](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html#a-voice-for-each-player)
- **The big moments:** [films of your own](https://dennis-otto.github.io/homedarts-for-autodarts/films.html) for the 180, the game shot and the match
- **The evening:** [moods](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html#moods-and-party) from calm to party, and [house rules](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html#house-rules) of your own
- **The room:** a [light show](https://dennis-otto.github.io/homedarts-for-autodarts/automations.html#light-show) on your lamps, and the sound on [your speakers](https://dennis-otto.github.io/homedarts-for-autodarts/speakers.html)

## Does it fit my board?

- **An Autodarts board: yes.** Every dart arrives live from the Board Manager on the board PC. **Board Manager 2**, Autodarts 2 without a screen, is recommended and tested up to 2.1.0, and players run it on 3.0.1 and 3.0.2. The classic **Board Manager 1** works too, and players report that **Autodarts Desktop** does: 2.0.2 on Linux and 2.1.1 on Windows.
- **A dartboard with Bluetooth: many of them.** A real Unicorn Smartboard has passed every bed. A Granboard, a DARTSLIVE Home and the boards of the Smartness and SDBplay apps are *experimental*: nobody has checked them on a real board yet. [Dartboards over Bluetooth](https://dennis-otto.github.io/homedarts-for-autodarts/bluetooth.html)
- **Any other dartboard: yes.** You enter the darts on a keypad, on a tablet or your phone, or tell them to Assist. [Play without Autodarts](https://dennis-otto.github.io/homedarts-for-autodarts/without-autodarts.html)
- **Autodarts X by Winmau: yes, as a player reports.** It is connected over Wi-Fi, and Autodarts 3.0.2 without a screen runs in a virtual machine, so no PC stands beside the board. The other Winmau Autodarts devices have not been tested yet; a [compatibility report](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/new?template=board_compatibility.yml) helps, whether it works or not. Autodarts Lens has no Board Manager, so its darts are entered on the keypad.

You also need **Home Assistant 2026.8 or newer**. HomeDarts itself needs no Autodarts account, but [the software of an Autodarts board does](https://dennis-otto.github.io/homedarts-for-autodarts/faq.html#do-i-need-an-autodarts-account-or-a-subscription).

## Quick start

Once HomeDarts is installed, the rest takes under a minute:

<img src="https://raw.githubusercontent.com/Dennis-Otto/homedarts-for-autodarts/main/docs/images/en/setup.webp" alt="Animation: the setup in five steps with captions, at the screen of a phone. 1: Home Assistant shows the board that it found under Discovered in Devices & services. 2: Add, and Submit in the dialog Autodarts board found; the board is set up and its device page opens. 3: Settings, Dashboards, Add dashboard. 4: the search finds HomeDarts, the title HomeDarts, Create. 5: the new dashboard opens on its live view, then on its scoreboard, which counts three triple 20s up to 180" width="100%">

1. **Install it from the Marketplace.**

   [![Open your Home Assistant instance and show this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Dennis-Otto&repository=homedarts-for-autodarts&category=integration)

   Or open **Settings → Marketplace** in Home Assistant, search for **HomeDarts** and select **Install**. Restart Home Assistant if it asks you to. Up to Home Assistant 2026.10, [HACS](https://hacs.xyz) takes the place of the Marketplace, with **Download** in place of **Install**.

2. **Add your board.** With Board Manager 2, Home Assistant usually shows it under **Settings → Devices & services → Discovered** already. Otherwise:

   [![Open your Home Assistant instance and start setting up HomeDarts for Autodarts.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=homedarts)

   Choose **Search for boards on this network** or **Enter board address** and confirm. A dartboard with Bluetooth that is switched on shows up under **Discovered** as well, or choose **Dartboard over Bluetooth**. For any other one, choose **Dartboard without Autodarts**.

3. **Add the cards.** Create a complete dashboard in one step:

   [![Open your Home Assistant instance and show your dashboards.](https://my.home-assistant.io/badges/lovelace_dashboards.svg)](https://my.home-assistant.io/redirect/lovelace_dashboards/)

   The button opens **Settings → Dashboards**. There, select **Add dashboard** and, at the very bottom, **HomeDarts**, give it a title and select **Create**; you then find it in the sidebar. Or edit a dashboard, choose **Add card** and search for *HomeDarts*.

New to Home Assistant? [From zero to the scoreboard](https://dennis-otto.github.io/homedarts-for-autodarts/getting-started.html) takes you from nothing to the scoreboard next to your board. The [installation guide](https://dennis-otto.github.io/homedarts-for-autodarts/installation.html) covers manual installation, reconfiguration, updates and removal.

Coming from Autodarts Local, another integration for Autodarts or darts-caller? [Coming from another tool](https://dennis-otto.github.io/homedarts-for-autodarts/coming-from.html) shows what takes their place and how to switch. Short answers to the common questions are in the [FAQ](https://dennis-otto.github.io/homedarts-for-autodarts/faq.html).

## Why

- **Instant and local.** Darts appear in Home Assistant a fraction of a second after they land, straight from the Board Manager in your network. HomeDarts itself needs no account, no cloud and no client ID.
- **Your own show.** A skin such as [Big Show](#big-show) turns the scoreboard into a TV final, a caller has the voice and the humor that you choose, and what is missing you make yourself.
- **A whole darts evening.** X01 from 101 to 1001, six Cricket games, nine party games and nine training games, alone, as a match of up to four, a party game of up to eight or a tournament of up to 32, with a scoreboard for the tablet at the board.
- **Your progress in numbers.** Averages, heatmaps of the real dart positions, where to aim with your own spread, personal bests, badges, weekly trends, player profiles, a weekly report and a year of history, all kept in your home.
- **Your home plays along.** Lights for a 180, a caller on your speakers, the board light for the takeout, a photo of your best checkout.

## What players say

> Sweet! Combine two hobbies! The developer's/OP's support has been top notch!
>
> The blueprints it comes with are great! […] With the added benefit of being able to do everything local and keep my stats and play all the party games without having to pay a fee for it.
>
> *From a comment on Reddit, December 2026*

## Features

[Play](#play) · [Like a dart machine](#like-a-dart-machine) · [Train](#train) · [Analyze](#analyze) · [Screen at the board](#screen-at-the-board) · [Automate](#automate) · [Local and private](#local-and-private)

### Play

- X01 from 101 to 1001 with straight, double and master in and out, the 50/50 bull, a round limit and the checkout route after every dart
- Cricket, Cut-Throat Cricket, Tactics, Wild Mouse, Random Cricket and Hidden Cricket on a chalkboard
- Party games for up to eight: Shanghai, Halve-It, Killer, Golf, Baseball, Count-Up, Bermuda, Round the World and Gotcha
- Tournaments of three to 32 players: a round robin with a table, a knockout, a double elimination or groups with a knockout, with their brackets, at one board or on several boards at once, also as the best of a number of legs with draws and points of your own in the tables

<details>
<summary>Matches, the bot, corrections and more</summary>

- Matches of up to four players with legs and sets, two teams of two, handicap start scores and a bull-off, and a summary of every match
- A bot to play X01, Cricket and the party games with: one that adapts to you, or a player from *First time ever* to *Pro*
- A tap corrects a dart the board read wrong; a keypad enters darts by hand, also on an Autodarts board [without cameras yet](https://dennis-otto.github.io/homedarts-for-autodarts/faq.html#my-autodarts-board-has-no-cameras-yet-can-i-score-by-hand), and the last visit can be undone
- No Autodarts? Any dartboard plays along, with every dart entered on the keypad, or sent over [Bluetooth](https://dennis-otto.github.io/homedarts-for-autodarts/bluetooth.html) by a Unicorn Smartboard, a Granboard or another board with Bluetooth *(most of them experimental)*
- Setup hints where no checkout is possible, such as T20 T20 S17 to leave 32

</details>

<img src="https://raw.githubusercontent.com/Dennis-Otto/homedarts-for-autodarts/main/docs/images/en/tournament-bracket.webp" alt="Animation: the knockout bracket of five players on the scoreboard; the winners slide into the next round until Alex wins the final" width="100%">

[Games and rules →](https://dennis-otto.github.io/homedarts-for-autodarts/games.html)

### Like a dart machine

- Wild Mouse, also known as Minnesota Cricket, with doubles, triples and three in a bed
- Random Cricket with new numbers every leg, and Hidden Cricket, whose numbers show only once a dart finds them
- Aim hints on the chalkboard: green where a dart scores, amber what to close, and a dart that counted nothing struck through
- Confetti and a golden glow for a 180, a game shot and the match, a glow for a ton
- How to play every game on the new game screen, for guests who never played it, and party games for up to eight players

<img src="https://raw.githubusercontent.com/Dennis-Otto/homedarts-for-autodarts/main/docs/images/en/celebration.webp" alt="Animation: a 180 on the scoreboard. Alex throws three triple 20s, a golden glow lights up the scoreboard and confetti flies from its middle, then the scoreboard shows 321 as before" width="100%">

[Wild Mouse →](https://dennis-otto.github.io/homedarts-for-autodarts/games.html#wild-mouse)

### Train

- Training sessions that start with the first dart and keep your last 20 sessions
- Nine training games: Around the Clock, doubles training, checkout training, Bob's 27, the 121 checkout, Catch 40, the JDC Challenge, the singles training and 99 darts at the treble 20
- [Training plans](https://dennis-otto.github.io/homedarts-for-autodarts/games.html#training-plans) that play several training games in a row, with a plan of the day one tap away and plans of your own made in the training card
- An answer to *Are you getting better?* after two weeks, on one scale for scoring, numbers, doubles and checkouts, and one tap for [what to practise next](https://dennis-otto.github.io/homedarts-for-autodarts/statistics.html#are-you-getting-better)
- A daily goal, a training streak and personal bests with an event when you beat one

<img src="https://raw.githubusercontent.com/Dennis-Otto/homedarts-for-autodarts/main/docs/images/en/training-game.webp" alt="Animation: Around the Clock on the live card; every hit moves the target and outlines the beds of the next number" width="100%">

[Training games →](https://dennis-otto.github.io/homedarts-for-autodarts/games.html#training-games)

### Analyze

- 3-dart average, first 9 average, checkout and doubles rate
- A heatmap of every bed or of the real dart positions, with the grouping in millimeters
- An aim map: where each player scores the most points per dart with their own spread, the treble 20, the treble 19 or a spot near the bull
- Player profiles with badges in bronze, silver, gold and platinum, and a leaderboard; a profile is renamed with all its numbers, and two names of one player merge into one

<details>
<summary>Trends, reports, the calendar and exports</summary>

- Weekly trends, head-to-head records and the match history of every player
- A [rating](https://dennis-otto.github.io/homedarts-for-autodarts/statistics.html#rating) of who beats whom, and [fair start scores](https://dennis-otto.github.io/homedarts-for-autodarts/games.html#fair-start) from the averages, so nobody has to guess a handicap
- The hit rate of every double, a weekly report, a training calendar and exports to CSV or JSON
- A backup of every board before it is deleted, which a board added again restores, and the players of two boards merged into one
- Long-term statistics for graphs over weeks and months

</details>

<p align="center"><img src="https://raw.githubusercontent.com/Dennis-Otto/homedarts-for-autodarts/main/docs/images/en/heatmap-modes.webp" alt="Animation: the heatmap of the training card switches from beds to numbers and the real dart positions, then to one player's darts" width="520"></p>

[Statistics and players →](https://dennis-otto.github.io/homedarts-for-autodarts/statistics.html)

### Screen at the board

- A scoreboard for a tablet or TV, also through Chromecast, readable from the oche, with a [full-screen button](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html#full-screen) that keeps the screen on
- A new game screen to choose the game, the players and the format at the board, or to start a tournament, and a rematch with one tap
- A caller that calls the game through the screen's browser, stages the end of a match with silence, a crowd and a band, and has something to say besides the numbers, from nice to unfiltered and with a [second commentator](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html#the-second-commentator) who is impressed by nothing, also with the recorded voice packs of darts-caller or a voice you record with Piper, and for blind and low-vision players every dart, the checkout route and the next target
- [Sound & show](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html#sound-and-show), one page at the board for the volume, tonight's mood, the voice, the effects and the look, each with a sample
- Idle mode with a leaderboard, personal bests, today's darts and a clock
- [Films of your own](https://dennis-otto.github.io/homedarts-for-autodarts/films.html) for the 180, the game shot or the match, over the whole screen as at a bowling alley, and a second screen for them
- [Party fun](https://dennis-otto.github.io/homedarts-for-autodarts/tricks.html) for everybody: a small moving picture for three doubles, for 26 once more or for the best visit so far, as often for a beginner as for a strong player
- [Skins](#make-it-yours) that give the scoreboard another look, from the Marketplace or [made by yourself](#make-your-own-skin)
- A [stream overlay](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html#stream-overlay) for OBS: the score, the route and the visit over the picture of your stream, see-through or on a key colour

<p align="center"><img src="https://raw.githubusercontent.com/Dennis-Otto/homedarts-for-autodarts/main/docs/images/en/lobby.webp" alt="Animation: on the tablet, New game opens the game screen, Cricket and a second player are chosen and the game starts" width="600"></p>

[Scoreboard at the board →](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html)

### Automate

- Board events for every dart, visit, takeout, bust, won leg and match, the start and end of every game, personal best and more
- Seventeen blueprints: light show, walk-on music, score display, dart and practice callers, highlight photos, reports, a training reminder, alerts, routines, games started and darts entered by voice, and answers from Assist about your darts, which come with the integration and update with it ([see them](#blueprints))
- Start any game with one action, also by voice, tell Assist your darts, as at a dart machine, and ask it "What is my average today?"
- The socket and the light of a board as switches on its dashboard, named in the [options of the board](https://dennis-otto.github.io/homedarts-for-autodarts/cards.html#power-and-light)
- Online matches on play.autodarts.io through an optional bridge *(experimental)*

<img src="https://raw.githubusercontent.com/Dennis-Otto/homedarts-for-autodarts/main/docs/images/en/media-gallery.png" alt="The highlight gallery in the media browser of Home Assistant: photos of a checkout of 121, a 180 and a 140" width="100%">

[Automations →](https://dennis-otto.github.io/homedarts-for-autodarts/automations.html)

### Local and private

- Found automatically with Board Manager 2; Board Manager 1 works too
- Nothing leaves your network unless you use the board search or the online bridge; board secrets are never stored
- Seven dashboard cards and an automatic dashboard, in English, German, Dutch, French, Spanish and Polish ([languages](https://dennis-otto.github.io/homedarts-for-autodarts/#languages))
- Light on a Raspberry Pi: a message of the board updates only the entities that show what changed ([data updates](https://dennis-otto.github.io/homedarts-for-autodarts/how-it-works.html#data-updates))
- Every rule of the Home Assistant quality scale up to Platinum, 100 % test coverage

<p align="center"><img src="https://raw.githubusercontent.com/Dennis-Otto/homedarts-for-autodarts/main/docs/images/en/architecture-dark.png" alt="Architecture: the Board Manager on the board PC sends realtime events to HomeDarts in Home Assistant, which provides entities, board events, cards and automations" width="480"></p>

[How it works →](https://dennis-otto.github.io/homedarts-for-autodarts/how-it-works.html)

## How it compares

HomeDarts doesn't replace the Autodarts app: you go on playing online there, and HomeDarts sees the darts on your board. What it adds are games, statistics and automations that run in your own home. It can also stay next to darts-caller, darts-wled and the other Home Assistant integrations for Autodarts. [Coming from another tool](https://dennis-otto.github.io/homedarts-for-autodarts/coming-from.html) compares them all and shows how to switch.

<details>
<summary>The comparison, feature by feature</summary>

| Feature | HomeDarts | Autodarts app with [Tools for Autodarts](https://github.com/creazy231/tools-for-autodarts) | [darts-caller](https://github.com/Peschi90/darts-caller) and [darts-wled](https://github.com/Peschi90/darts-wled) | Other Home Assistant integrations |
| --- | --- | --- | --- | --- |
| **Runs without the cloud** | Yes, with the [local interface](https://dennis-otto.github.io/homedarts-for-autodarts/how-it-works.html#privacy) of the Board Manager | No, with an [Autodarts account](https://autodarts.com/) | No, darts-caller [signs in to Autodarts](https://github.com/Peschi90/darts-caller#autodarts-login) | Some of them ([details](https://dennis-otto.github.io/homedarts-for-autodarts/coming-from.html#can-it-stay)) |
| **Entities and events in Home Assistant** | Yes, an [event](https://dennis-otto.github.io/homedarts-for-autodarts/entities.html#board-events) for every dart, visit, takeout, bust, leg and match | No | No | Sensors of the current visit or game |
| **Blueprints** | [Seventeen blueprints](https://dennis-otto.github.io/homedarts-for-autodarts/automations.html#blueprints) | No | No | No |
| **Light show** | [Light show](https://dennis-otto.github.io/homedarts-for-autodarts/automations.html#light-show) blueprint, for WLED or any light | WLED, with Tools | WLED, with darts-wled | Your own automations |
| **Caller** | On the [scoreboard](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html#the-caller) or your [speakers](https://dennis-otto.github.io/homedarts-for-autodarts/automations.html#which-caller) | In the app, with a premium voice in [Plus](https://autodarts.com/); more with Tools | Voice packs, with darts-caller | No |
| **Statistics kept at home** | [Yes](https://dennis-otto.github.io/homedarts-for-autodarts/statistics.html): averages, heatmaps, profiles and a year of history | No, in the Autodarts account | No | No |
| **Without an Autodarts board** | Yes, on a [keypad](https://dennis-otto.github.io/homedarts-for-autodarts/without-autodarts.html) or a [dartboard over Bluetooth](https://dennis-otto.github.io/homedarts-for-autodarts/bluetooth.html), such as a Granboard or a Unicorn Smartboard *(experimental)* | Yes, on a keypad or with [Lens](https://autodarts.com/) | No | No |
| **Online matches** | Your darts, and the moments of the match through the [online bridge](https://dennis-otto.github.io/homedarts-for-autodarts/online-matches.html) *(experimental)* | Yes | Yes | Some of them, through the cloud |
| **License and cost** | [AGPL-3.0-or-later](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/LICENSE), free | Autodarts: a free plan and the paid [Plus](https://autodarts.com/); Tools: [CC BY-NC 4.0](https://github.com/creazy231/tools-for-autodarts/blob/main/LICENSE) | Free, no license stated | MIT, Apache 2.0 or no license file |

*As of October 2026, from the documentation and the code of each project. [Coming from another tool](https://dennis-otto.github.io/homedarts-for-autodarts/coming-from.html) has the details and the sources.*

</details>

## Blueprints

The integration brings every blueprint along and keeps those you haven't changed up to date with each of its updates. Choose one on the blueprints page of Home Assistant, select your board and you're done.

[![Open your Home Assistant instance and show your blueprints.](https://my.home-assistant.io/badges/blueprints.svg)](https://my.home-assistant.io/redirect/blueprints/)

The buttons below import a blueprint from GitHub, for example one you deleted.

- **Light show.** Your WLED presets or room lights for a 180, a high finish, a bust, a won leg or match, a personal best, an achievement, the winner of a tournament and more, and back to your normal light afterwards.

  [![Import the light show blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Flight_show.yaml)

- **Walk-on music.** The walk-on song of every player when a game starts, like on stage, until the first dart, and the song of the winner after the match.

  [![Import the walk-on music blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Fwalk_on.yaml)

- **Dart caller.** Every visit announced on your speakers, with a special call for 180, in the language of Home Assistant or with the recorded sounds of a voice pack.

  [![Import the dart caller blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Fdart_caller.yaml)

- **Highlight photo.** A picture of the board after a 180 or a checkout, on your phone and in a gallery of the media browser, and with a camera of the room a clip from a few seconds before the dart.

  [![Import the highlight photo blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Fhighlight_photo.yaml)

<details>
<summary>Twelve more: visit score, practice caller, score display, takeout, detection, routines, reports, alerts and voice</summary>

- **Celebrate a visit score.** Your actions for every 180, every ton, or any score you choose, the moment the third dart lands.

  [![Import the visit score blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Fvisit_score.yaml)

- **Practice caller.** Who needs what, busts, game shots and, if you like, the score of every visit of X01 on your speakers, in the language of Home Assistant.

  [![Import the practice caller blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Fpractice_caller.yaml)

- **Score display.** The score of the practice game after every dart, its checkout route, a 180 and the winner on an AWTRIX 3 or a PixelIt at the board.

  [![Import the score display blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Fscore_display.yaml)

- **Takeout actions.** Light up the board while you pull your darts.

  [![Import the takeout actions blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Ftakeout.yaml)

- **Start and stop detection automatically**, based on presence in the darts room.

  [![Import the automatic detection blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Fauto_detection.yaml)

- **Training session routine.** Light, detection and calibration follow your training sessions.

  [![Import the training session routine blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Ftraining_session.yaml)

- **Weekly report.** Your training week with the trend of your 3-dart average, as a notification in the language of Home Assistant.

  [![Import the weekly report blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Fweekly_report.yaml)

- **Training report.** Your daily summary with the 3-dart average, in the language of Home Assistant.

  [![Import the training report blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Ftraining_report.yaml)

- **Training reminder.** A nudge in the evening while today's daily goal is open or your streak would end tonight, in the language of Home Assistant.

  [![Import the training reminder blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Ftraining_reminder.yaml)

- **Board problem alert** when the board goes offline, a camera fails or the board loses its calibration, with an optional all-clear.

  [![Import the board problem alert blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Fboard_alert.yaml)

- **Start a game by voice.** Say "Start 501 for Alex and Sam" to Assist, in English, German, Spanish, French or Dutch.

  [![Import the start a game by voice blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Fstart_game_by_voice.yaml)

- **Enter darts by voice.** Say "Alex has 140", "Triple 20" or "next player" to Assist, as at a dart machine, in English, German, Spanish, French or Dutch.

  [![Import the enter darts by voice blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Fenter_darts_by_voice.yaml)

- **Ask Assist about your darts.** Ask "What is my average today?", "How many 180s this week?" or "Where should I aim?", in English, German, Spanish, French or Dutch, and the statistics of the board answer.

  [![Import the ask Assist about your darts blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FDennis-Otto%2Fhomedarts-for-autodarts%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fhomedarts%2Fask_about_darts.yaml)

</details>

## Documentation

Every guide is on the [documentation website](https://dennis-otto.github.io/homedarts-for-autodarts/), in English and [German](https://dennis-otto.github.io/homedarts-for-autodarts/de/), with a search. The start page, the quick start, the installation and the frequently asked questions are also in [Dutch](https://dennis-otto.github.io/homedarts-for-autodarts/nl/), [French](https://dennis-otto.github.io/homedarts-for-autodarts/fr/) and [Spanish](https://dennis-otto.github.io/homedarts-for-autodarts/es/).

<details>
<summary>Every guide, one line each</summary>

### Get started

- [From zero to the scoreboard](https://dennis-otto.github.io/homedarts-for-autodarts/getting-started.html): for Autodarts players without Home Assistant, from nothing to the first game on the scoreboard
- [Installation](https://dennis-otto.github.io/homedarts-for-autodarts/installation.html): requirements, the Marketplace and manual installation, the ways to add a board, updates and removal
- [Play without Autodarts](https://dennis-otto.github.io/homedarts-for-autodarts/without-autodarts.html): any dartboard with every game, the training and the statistics, its darts entered on a keypad
- [Dartboards over Bluetooth](https://dennis-otto.github.io/homedarts-for-autodarts/bluetooth.html): the darts of a Granboard, a Unicorn Smartboard, a DARTSLIVE Home and the boards of Smartness and SDBplay over Home Assistant's Bluetooth and ESPHome proxies, for every game *(experimental)*
- [Frequently asked questions](https://dennis-otto.github.io/homedarts-for-autodarts/faq.html): account, devices, online play, privacy, several boards, screens, languages, updates and switching, in short answers
- [Coming from another tool](https://dennis-otto.github.io/homedarts-for-autodarts/coming-from.html): Autodarts Local, the other integrations, MQTT bridges, darts-caller, darts-wled and Tools for Autodarts compared, and how to switch
- [From Autodarts to HomeDarts](https://dennis-otto.github.io/homedarts-for-autodarts/new-name.html): why the integration has a new name since version 2.0, and how HomeDarts takes over the boards you set up under the old one

### Guides

- [Games and rules](https://dennis-otto.github.io/homedarts-for-autodarts/games.html): how to start a game, matches, teams, handicaps, the bull-off, the match summary, tournaments and the rules of every game
- [Scoreboard at the board](https://dennis-otto.github.io/homedarts-for-autodarts/scoreboard.html): a tablet or TV at the board, the new game screen, tournaments, the caller and idle mode
- [A free voice for your caller](https://dennis-otto.github.io/homedarts-for-autodarts/free-voice.html): step by step to Piper at home, or to a showmaster of your own invention from ElevenLabs, which should work with a free account, though nobody has tried it yet
- [The sound on your speakers](https://dennis-otto.github.io/homedarts-for-autodarts/speakers.html): the caller, the crowd and the films from a HomePod, a Sonos or a Chromecast, and how late each of them is
- [Films for the big moments](https://dennis-otto.github.io/homedarts-for-autodarts/films.html): your own clips for the 180, the game shot or the match on the scoreboard, step by step
- [Party fun](https://dennis-otto.github.io/homedarts-for-autodarts/tricks.html): small surprises for everybody, such as three doubles, 26 once more or the best visit so far, and how often they come
- [Skins](https://dennis-otto.github.io/homedarts-for-autodarts/skins.html): another look for the scoreboard: choose one, install one, and everything that one of your own can do
- [Your first skin in ten minutes](https://dennis-otto.github.io/homedarts-for-autodarts/first-skin.html): make a look of your own, step by step from the browser to your scoreboard, by yourself or with an AI
- [Statistics and players](https://dennis-otto.github.io/homedarts-for-autodarts/statistics.html): sessions, personal bests, heatmaps and dart positions, where to aim, doubles, player profiles, the rating, achievements, trends, the leaderboard, reports, calendar, export and backups
- [Automations](https://dennis-otto.github.io/homedarts-for-autodarts/automations.html): seventeen blueprints, board events and ready-to-use examples
- [Online matches](https://dennis-otto.github.io/homedarts-for-autodarts/online-matches.html): moments of online matches on play.autodarts.io in Home Assistant *(experimental)*

### Reference

- [Dashboard cards](https://dennis-otto.github.io/homedarts-for-autodarts/cards.html): all seven cards, the automatic dashboard, every option and accessibility
- [Entities and events](https://dennis-otto.github.io/homedarts-for-autodarts/entities.html): every entity, event, attribute and action
- [How it works](https://dennis-otto.github.io/homedarts-for-autodarts/how-it-works.html): data flow, update intervals, connection behavior, stored data and privacy
- [Troubleshooting](https://dennis-otto.github.io/homedarts-for-autodarts/troubleshooting.html): messages, repairs, diagnostics and logs
- [Security design](https://dennis-otto.github.io/homedarts-for-autodarts/security.html): what is protected, trust boundaries, threats and countermeasures
- [Glossary](https://dennis-otto.github.io/homedarts-for-autodarts/glossary.html): the words of darts and of this integration, in English and German

### Project

- [Changelog](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/CHANGELOG.md) and [releases](https://github.com/Dennis-Otto/homedarts-for-autodarts/releases): what every version brought; the [roadmap](https://dennis-otto.github.io/homedarts-for-autodarts/roadmap.html) shows what comes next
- [Deutsche Dokumentation](https://dennis-otto.github.io/homedarts-for-autodarts/de/): die komplette Anleitung auf Deutsch
- [Nederlands](https://dennis-otto.github.io/homedarts-for-autodarts/nl/) · [Français](https://dennis-otto.github.io/homedarts-for-autodarts/fr/) · [Español](https://dennis-otto.github.io/homedarts-for-autodarts/es/): the start page, the quick start, the installation and the frequently asked questions in Dutch, French and Spanish

</details>

## Known limitations

- **No cloud match data.** Autodarts issues no client IDs to third-party integrations, so there is no cloud link; everything works with the Board Manager in your network.
- **Online matches through a browser extension.** Busts and game shots of online matches arrive only while the Autodarts page is open with Tools for Autodarts, a third-party extension. [Limitations](https://dennis-otto.github.io/homedarts-for-autodarts/online-matches.html#limitations).
- **Training sessions count darts, not games.** A session counts every dart the board detects, or [only those of your games in HomeDarts](https://dennis-otto.github.io/homedarts-for-autodarts/entities.html#what-counts); players, legs and checkouts belong to the practice game, which keeps its own statistics.
- **Board Manager updates are installed on the board PC.** The update entity reports new Board Manager 2 versions.
- **Live camera view with Board Manager 2 only.** With Board Manager 1, the camera entities show snapshots.

## Also for Autodarts

[**Player Switch for Autodarts**](https://dennis-otto.github.io/player-switch-for-autodarts/) is a Chrome extension for one shared display at the board, by the same author: everyone plays online on their own Autodarts account, and one tap on a tile switches players, with no signing in. It needs no Home Assistant.

## Support and contributing

- **Questions and ideas:** the [FAQ](https://dennis-otto.github.io/homedarts-for-autodarts/faq.html) answers the common ones; ask the rest in [GitHub Discussions](https://github.com/Dennis-Otto/homedarts-for-autodarts/discussions). **Bugs:** [issues](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/new/choose), with the diagnostics of your board. [SUPPORT.md](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/SUPPORT.md) explains where to ask what.
- **Tried it?** A [tester report](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/new?template=tester_report.yml) tells us what worked, what didn't and what you miss; short answers are fine.
- **Speak German, Dutch, French or Spanish?** The [translation issues](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues?q=is%3Aissue%20is%3Aopen%20label%3Atranslations) name the texts that are missing or outdated in your language, and how to fix them in the browser, no programming needed.
- **Security:** report vulnerabilities privately as described in [SECURITY.md](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/SECURITY.md).
- **Show your board:** post a photo of your board, the screen next to it and what Home Assistant does with it in [Show and tell](https://github.com/Dennis-Otto/homedarts-for-autodarts/discussions/new?category=show-and-tell). It gives others ideas and shows them that the integration runs at boards like theirs.
- **Show it:** for videos, articles and posts, the [creator kit](https://dennis-otto.github.io/homedarts-for-autodarts/creator-kit.html) has facts, ready-to-post texts, videos and pictures, free to use.
- **Contributing:** contributions are welcome; [CONTRIBUTING.md](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/CONTRIBUTING.md) explains the checks. Participation follows the [code of conduct](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/CODE_OF_CONDUCT.md) and the project's [governance](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/GOVERNANCE.md).

## Quality and security

[![CI](https://github.com/Dennis-Otto/homedarts-for-autodarts/actions/workflows/ci.yml/badge.svg)](https://github.com/Dennis-Otto/homedarts-for-autodarts/actions/workflows/ci.yml)
[![Coverage 100 %](https://img.shields.io/badge/coverage-100%25-brightgreen.svg)](https://dennis-otto.github.io/homedarts-for-autodarts/development.html#tests)
[![issues: triaged by issue assistant](https://img.shields.io/badge/issues-triaged%20by%20issue%20assistant-blue)](https://dennis-otto.github.io/issue-assistant/)
[![Docker end-to-end test](https://github.com/Dennis-Otto/homedarts-for-autodarts/actions/workflows/e2e.yml/badge.svg)](https://github.com/Dennis-Otto/homedarts-for-autodarts/actions/workflows/e2e.yml)
[![CodeQL](https://github.com/Dennis-Otto/homedarts-for-autodarts/actions/workflows/codeql.yml/badge.svg)](https://github.com/Dennis-Otto/homedarts-for-autodarts/actions/workflows/codeql.yml)
[![Secret scan and dependency review](https://github.com/Dennis-Otto/homedarts-for-autodarts/actions/workflows/quick-checks.yml/badge.svg)](https://github.com/Dennis-Otto/homedarts-for-autodarts/actions/workflows/quick-checks.yml)
[![SBOM](https://github.com/Dennis-Otto/homedarts-for-autodarts/actions/workflows/sbom.yml/badge.svg)](https://github.com/Dennis-Otto/homedarts-for-autodarts/actions/workflows/sbom.yml)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/Dennis-Otto/homedarts-for-autodarts/badge)](https://scorecard.dev/viewer/?uri=github.com/Dennis-Otto/homedarts-for-autodarts)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/14935/badge)](https://www.bestpractices.dev/projects/14935)

- Meets every rule of the [Home Assistant integration quality scale](https://developers.home-assistant.io/docs/core/integration-quality-scale/) up to Platinum ([self-assessment](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/custom_components/homedarts/quality_scale.yaml)), including strict typing.
- 100 % line and branch coverage of the integration, fuzzed cards, a Docker end-to-end test against both Board Manager generations and the oldest supported Home Assistant, a real browser test of every card, and weekly [mutation tests](https://dennis-otto.github.io/homedarts-for-autodarts/development.html#mutation-tests) of the game rules. [Development](https://dennis-otto.github.io/homedarts-for-autodarts/development.html).
- Signed release packages with SLSA provenance. [Releases](https://dennis-otto.github.io/homedarts-for-autodarts/releases.html#signed-release-packages).
- CI jobs that reach only the hosts they need: Harden-Runner blocks every other one, a job stops when it can't, the bots that may write reach GitHub alone, and the Home Assistant under test stays off the internet. [Development](https://dennis-otto.github.io/homedarts-for-autodarts/development.html#network-of-the-jobs).

## Credits and license

HomeDarts started as a fork of [Trkal/HACSAutodarts](https://github.com/Trkal/HACSAutodarts), a cloud-based prototype from April 2026. Since September 2026 it has been rewritten and is maintained independently by [@Dennis-Otto](https://github.com/Dennis-Otto): local realtime control for both Board Manager generations, games, training analytics, dashboard cards, blueprints, tests and documentation. Up to version 1.18 it was called Autodarts and shared the domain `autodarts` with the original; since 2.0 it has the domain `homedarts`, so both can be installed side by side, and the [installation guide](https://dennis-otto.github.io/homedarts-for-autodarts/installation.html#switch-from-the-original-integration) explains how to switch. Thanks to Trkal for the original work and to the Autodarts team for their open local API.

Licensed under the [GNU Affero General Public License v3.0 or later](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/LICENSE) (AGPL-3.0-or-later). The license covers the icon too. Releases up to 2.5.0 came under the MIT license, and the code contributed under it keeps its notice in [LICENSE-MIT](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/custom_components/homedarts/LICENSE-MIT). The names Autodarts and Winmau belong to their respective owners. HomeDarts for Autodarts is an unofficial community project, not affiliated with Autodarts.
