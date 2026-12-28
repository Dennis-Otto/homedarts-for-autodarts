---
description: "From no Home Assistant to the scoreboard on a tablet at your Autodarts board in about an hour: Home Assistant, the integration and the dashboard."
---

# From zero to the scoreboard

[← Documentation](README.md) · [Deutsch](getting-started.de.md) · [Nederlands](getting-started.nl.md) · [Français](getting-started.fr.md) · [Español](getting-started.es.md)

You play on an Autodarts board and have never used Home Assistant? This guide takes you from nothing to the scoreboard on a tablet next to your board. Home Assistant and the integration are free. Plan about an hour; most of it is setting up Home Assistant itself.

<img src="images/en/scoreboard-lobby.png" alt="The new game screen on a landscape tablet: the games by group with 501 chosen, Alex and Sam with their pictures, Sam starting from 301, three legs to win a set, double out and the start button" width="760">

**On this page:** [What you need](#what-you-need) · [1. Install Home Assistant](#1-install-home-assistant) · [2. Open the Marketplace](#2-open-the-marketplace) · [3. Install the integration](#3-install-the-integration) · [4. Add your board](#4-add-your-board) · [5. Create the dashboard](#5-create-the-dashboard) · [6. Put the scoreboard next to the board](#6-put-the-scoreboard-next-to-the-board) · [7. Play your first game](#7-play-your-first-game) · [What next](#what-next) · [If something doesn't work](#if-something-doesnt-work)

## What you need

- **Your Autodarts board,** set up and working. [Supported devices](README.md#supported-devices) lists the tested setups. No cameras yet? [Enter the darts by hand](faq.md#my-autodarts-board-has-no-cameras-yet-can-i-score-by-hand) on the board itself. No Autodarts? [Play without Autodarts](without-autodarts.md) on any dartboard, entering your darts on a keypad.
- **A device for Home Assistant** that stays on, in the same network as the board: a Raspberry Pi 4 or 5, a mini PC, or a virtual machine on a computer that runs all the time. Home Assistant also sells ready-made devices. Use a device of its own: the board PC needs its power for the detection.
- **A screen for the scoreboard,** if you want one: a tablet, a TV with a browser or an old phone, with [a recent browser](scoreboard.md#browsers).

## 1. Install Home Assistant

Follow the official [installation guide](https://www.home-assistant.io/installation/) for your device; it shows every step with pictures. On a Raspberry Pi, choose **Home Assistant OS** ([guide for the Raspberry Pi](https://www.home-assistant.io/installation/raspberrypi)).

At the end, open Home Assistant in a browser, usually at `http://homeassistant.local:8123`, and create your account. The [onboarding guide](https://www.home-assistant.io/getting-started/onboarding/) explains the questions.

## 2. Open the Marketplace

The Marketplace is the store for integrations and cards from the community, like this one, and it comes with Home Assistant. Open **Settings → Marketplace** and read its warning: everything there is made by the community, not by the Home Assistant project. Accept it once, and the Marketplace can install. You need no GitHub account for it.

## 3. Install the integration

[![Open your Home Assistant instance and show this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Dennis-Otto&repository=homedarts-for-autodarts&category=integration)

1. Select the button above and confirm your Home Assistant address. The Marketplace opens this integration. Without the button: open **Settings → Marketplace**, search for **HomeDarts** and open it.
2. Select **Install**, and **Install** again in the dialog.
3. The setup of the next step may open by itself. If Home Assistant asks for a restart, restart it: **Settings → System**, the power button at the top right, **Restart Home Assistant**.

## 4. Add your board

[![Open your Home Assistant instance and start setting up HomeDarts for Autodarts.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=homedarts)

With Board Manager 2, Home Assistant usually finds the board by itself: **Settings → Devices & services** shows **Autodarts Board** with its address under *Discovered*. Select **Add** and confirm *Autodarts board found*. The animation shows the way from here to the scoreboard, in under a minute.

<img src="images/en/setup.webp" alt="Animation: the setup in five steps with captions, at the screen of a phone. 1: Home Assistant shows the board that it found under Discovered in Devices & services. 2: Add, and Submit in the dialog Autodarts board found; the board is set up and its device page opens. 3: Settings, Dashboards, Add dashboard. 4: the search finds HomeDarts, the title HomeDarts, Create. 5: the new dashboard opens on its live view, then on its scoreboard, which counts three triple 20s up to 180" width="100%">

Otherwise, select the button above and choose **Search for boards on this network**, or **Enter board address** with the IP address of the board PC. HomeDarts itself needs no Autodarts account.

<img src="images/en/setup-menu.png" alt="The setup menu of HomeDarts: search for boards on this network, enter a board address, a dartboard over Bluetooth, or a dartboard without Autodarts" width="580">

The [installation guide](installation.md#add-your-board) explains the ways in detail. Without Autodarts, choose **Dartboard without Autodarts** and give the board a name; [Play without Autodarts](without-autodarts.md) shows the rest.

## 5. Create the dashboard

[![Open your Home Assistant instance and show your dashboards.](https://my.home-assistant.io/badges/lovelace_dashboards.svg)](https://my.home-assistant.io/redirect/lovelace_dashboards/)

The button opens **Settings → Dashboards**. There, select **Add dashboard** and, at the very bottom, **HomeDarts**, give it a title and select **Create**; you then find it in the sidebar. It is a complete dashboard for your board, with views for the live game, the scoreboard, training, the players and the board. It updates itself when you add a board or a later version brings new views.

<img src="images/en/dashboard-strategy.png" alt="The training view of the automatic dashboard" width="760">

## 6. Put the scoreboard next to the board

1. On the tablet, open Home Assistant in the browser or in the [Home Assistant app](https://companion.home-assistant.io/) and sign in. A user of its own without administrator rights keeps the screen from changing your settings.
2. Open the HomeDarts dashboard and its *Scoreboard* view.
3. Tap **Menu → Full screen** at the top right of the scoreboard: it fills the screen and keeps it on. Where the browser can't keep it on, such as Safari at an address with `http://`, switch off the screen timeout of the tablet; see [full screen](scoreboard.md#full-screen).
4. Tap **Menu → Caller** if the screen should call the scores and the winners. It stays silent until you do.

The [scoreboard guide](scoreboard.md#set-up-the-screen) has the details and the options.

## 7. Play your first game

Tap **New game** on the *Live* view or on the scoreboard. Choose 501, add yourself, add the **bot** with **+ Bot** if you play alone, and tap **Start 501**. Throw your darts: the scoreboard counts, shows your checkout route and passes the turn after every visit.

If the board misreads a dart, tap it in the visit and correct it. There you also delete one that does not count, such as one thrown before its player's turn. The [games guide](games.md#start-a-game) shows every game and the other ways to start one.

## What next

- **Light and sound:** the [blueprints](automations.md#blueprints) flash your lights on a 180, call the scores or take a photo of a highlight. They come with the integration and wait on the blueprints page of Home Assistant.
- **Your progress:** personal bests, a heatmap of your darts, trends and achievements are in the [statistics guide](statistics.md).
- **Friends over:** teams, handicaps and tournaments for up to 32 players are in the [games guide](games.md).

## If something doesn't work

- The [troubleshooting guide](troubleshooting.md) explains every message of the setup and every repair notice.
- Ask in [GitHub Discussions](https://github.com/Dennis-Otto/homedarts-for-autodarts/discussions/categories/q-a). Questions are answered there, so every answer helps the next player too. English and German are welcome.
- If your setup is not in the list of [supported devices](README.md#supported-devices), a [compatibility report](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/new?template=board_compatibility.yml) helps, whether it works or not.
