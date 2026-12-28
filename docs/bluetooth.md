---
description: "Play on a dartboard with Bluetooth in Home Assistant: a Granboard, a Unicorn Smartboard and more send their darts, through ESPHome proxies too."
---

# Dartboards over Bluetooth

[← Documentation](README.md) · [Deutsch](bluetooth.de.md)

Many electronic dartboards have Bluetooth. Home Assistant receives the darts of five makes over its own Bluetooth, through an adapter of the Home Assistant machine or an ESPHome Bluetooth proxy anywhere in the house, and plays every game, the training and the statistics with them, as on a [dartboard without Autodarts](without-autodarts.md). Nobody has to enter a dart, and no phone, browser or app of the maker has to stay connected to the board.

**Experimental, but for the Unicorn Smartboard.** The integration reads the frames of each make as open-source projects read them, and its tests replay them. A real Unicorn Smartboard has passed every bed and its button; the other makes have not met a real board yet. If a bed counts wrong, [check every bed](#check-every-bed) and report it; the label goes for a make once a real board of it has passed.

**On this page:** [The boards](#the-boards) · [What you need](#what-you-need) · [Set up](#set-up) · [Play](#play) · [The connection](#the-connection) · [Check every bed](#check-every-bed) · [Another board](#another-board) · [Troubleshooting](#troubleshooting) · [Where the frames come from](#where-the-frames-come-from)

## The boards

| Board | Home Assistant finds it as | Ends the visit | At a real board |
| --- | --- | --- | --- |
| **Granboard**, such as the Granboard 3s | its own Bluetooth service | the button beside the board | not yet *(experimental)* |
| **Unicorn Smartboard**, the steel-tip board with sensors | `joofunn Dartboard` | the button beside the board | every bed and the button |
| **DARTSLIVE Home** | `DARTSLIVE` and more | the CHANGE button | not yet *(experimental)* |
| **Boards of the Smartness app**, such as the Turbo Charger 4.0 of Carromco and the Smart Tec of Sunflex | `Smartness1` | the NEXT button | not yet *(experimental)* |
| **Boards of the SDBplay app**, such as the Canaveral ED 900 of Decathlon | `SDB-BT` | the button that ends the visit | not yet *(experimental)* |

Another board with Bluetooth, such as the DARTSLIVE-200S, a Viper Vtooth or a board of VDarts or DartsBeat, sends frames that no open project documents yet. [Another board](#another-board) says how to help.

## What you need

- **A board of the table above,** switched on.
- **Home Assistant's Bluetooth:** an adapter of the machine Home Assistant runs on, or an [ESPHome Bluetooth proxy](https://esphome.io/components/bluetooth_proxy.html) within reach of the board, with active connections, which is what the ready-made proxies have. Home Assistant 2026.8 or newer, as for the whole integration.
- **The board free:** a board takes one connection at a time, so close the app of its maker or a browser that is connected to it.

## Set up

[![Open your Home Assistant instance and start setting up HomeDarts for Autodarts.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=homedarts)

1. Switch the board on. Home Assistant finds it on its own and offers it under **Settings → Devices & services → Discovered**; select **Add**. If you dismissed that offer, select the button above, or open **Settings → Devices & services → Add integration → HomeDarts for Autodarts**, choose **Dartboard over Bluetooth** and the board.
2. Give the board a name, such as *Granboard* or *Pub*. A **Unicorn Smartboard** also asks for the **number beside the button**: the number of the ring next to the button of the board, 15 as it comes. Select **Submit**. The integration creates a device with this name and the make as its model, and the entities of the games, the training and the statistics, plus the diagnostic entity *Bluetooth connection*. A Granboard set up before version 2.7 keeps its *Granboard connection*.
3. Create the dashboard: **Settings → Dashboards → Add dashboard → HomeDarts**. If HomeDarts isn't offered there, [load the page again](troubleshooting.md#the-card-is-missing-or-outdated) first. Its *Live* and *Scoreboard* views show the darts as they hit the board.

**The ring of a Unicorn Smartboard turns,** so that the beds wear evenly. The board counts its numbers as if the 15 were beside the button, so after you turn the ring, open **Settings → Devices & services → HomeDarts for Autodarts**, select **Configure** at the board, and choose the number that is beside the button now. Every dart counts in its number again.

## Play

Start a game on the scoreboard, as on any board, and throw:

- **Every hit is a dart** of the player at the board, in its bed: single, double, treble, the outer bull or the bullseye. The inner and the outer single of a number count alike.
- **The button** of the board, as the [table](#the-boards) names it, ends the visit, as **Next player** does. Without a dart, it passes, where the game allows a pass.
- **A dart that misses the board** is one the board does not see: end the visit with the button, or show the keypad and tap **Miss**.
- **A dart in the wrong bed,** for a bounce or a stuck tip: tap it on the scoreboard and put it into another bed, as on every [dartboard without Autodarts](without-autodarts.md#enter-your-darts). The keypad, the actions and the voice blueprint keep working beside the board.
- **The keypad** stays hidden, since the board enters its own darts, and the scoreboard shows only the scores. **Keypad** at the top of the scoreboard, before its other buttons, shows it with a tap and hides it again; each screen keeps its own choice. With the card's `keypad: true`, it shows from the start.
- **A fourth dart** of a visit does not count, and neither do the darts while the [bot](games.md#playing-against-the-bot) throws; press the button first.

The board events, such as `visit_completed` or `leg_won`, come with `manual: true` and the source `manual`, as for every dart entered in Home Assistant, so the [blueprints](automations.md#blueprints) work as they are. A board does not report where in a bed a dart landed, so its darts do not count for the dart positions and their grouping; the heatmap of the beds counts them.

## The connection

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/bluetooth-dark.png">
  <img src="images/en/bluetooth-light.png" alt="How a dart of a board with Bluetooth reaches the games: For every hit, the board sends a short frame over Bluetooth LE, such as 3.4@ of a Granboard for the treble 20. A Bluetooth adapter of Home Assistant or an ESPHome Bluetooth proxy within reach passes it on. The integration reads the frame by the make of the board. A bed goes into the visit, as the action throw_dart does; the button ends the visit, as next_player does; a frame in the first two seconds after connecting is dropped, a frame of no dart, such as a hit the board sends twice, is counted, and an unknown one is kept for the diagnostics. The games, the training and the statistics follow the visit. When the board goes away, the integration connects again as soon as Home Assistant sees it, otherwise after 2, 4, 8 up to 300 seconds." width="560">
</picture>

- **Bluetooth connection,** a diagnostic entity of the board, is *Connected* while the board is; for a Granboard set up before version 2.7, *Granboard connection*.
- **A Unicorn Smartboard** starts to send its hits when the integration connects; the lights of its button turn green.
- **A board that goes away,** because it sleeps, is switched off or out of reach, connects again as soon as Home Assistant sees it once more. A connection that fails is tried again after 2, 4, 8 and up to 300 seconds.
- **The first two seconds** after the board connects, its frames are dropped, because a board may report its last hit again as the connection starts. A board may send a hit twice, a few milliseconds apart, and a dart may set off both singles of its number: a hit in the bed of the last one within 0.3 seconds counts once, and so does a press of the button. A board of SDBplay may also send a hit again later; the same frame within a second counts once.
- **Without Home Assistant's Bluetooth,** the log says so and the darts are entered on the keypad, which **Keypad** at the top of the card shows, until Bluetooth is set up and the integration reloaded.

## Check every bed

Help to take the *experimental* label off your make:

1. Open **Settings → Devices & services → HomeDarts for Autodarts**, the menu (⋮) → [**Enable debug logging**](troubleshooting.md#enable-debug-logging).
2. Press each bed with a dart or a finger, and the button. The log, under **Settings → System → Logs**, names every frame and its bed, such as `Granboard frame '3.4': T20` or `Unicorn Smartboard frame '14 03': T20`.
3. A frame that the integration does not know reads `unknown`. The [diagnostics](troubleshooting.md#download-diagnostics) of the board, **Download diagnostics** in the same menu, list the last ten under `connection → bluetooth_board → unknown_frames`, with the make under `model` and the counts of the connections, frames, darts, presses of the button, frames of no dart and hits sent twice (`repeats`).
4. Report a bed that counts wrong or a frame that is unknown in an [issue](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues), with the make, the frame and the bed you hit. The diagnostics leave out the Bluetooth address of the board.
5. Does every bed count right? A [compatibility report](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/new?template=board_compatibility.yml) with the make and the model says so, and the label goes for your make.

## Another board

A board with Bluetooth that is not in the [table](#the-boards) needs the frames that it sends for each bed. If you have one, open an [issue](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues) with:

- its name, as **Settings → Bluetooth** or an app such as nRF Connect shows it, and the UUIDs of its services;
- the frames of a few beds and of its button, as nRF Connect shows the notifications of the board, or a project that reads them.

A board whose frames are known joins the table in a release, and its owner checks every bed.

## Troubleshooting

| Symptom | What to do |
| --- | --- |
| No board found | Switch the board on, bring it within reach of an adapter or a proxy, and close any app that is connected to it. **Settings → Bluetooth** lists what Home Assistant sees. |
| *Bluetooth connection* stays off | A proxy connects to a few devices at a time; free one, or add a proxy near the board. The debug log names the reason of every failed attempt. |
| A Unicorn Smartboard counts the wrong numbers | The ring was turned: choose the number beside the button under **Configure** of the board. |
| A hit does not count | A fourth dart, the bot's turn and the first two seconds after connecting do not count. Otherwise [check the bed](#check-every-bed). |
| A bed counts wrong | [Check every bed](#check-every-bed) and report it. Correct the dart on the scoreboard meanwhile. |

## Where the frames come from

Each make has a module of its own in `custom_components/homedarts/bluetooth_boards/`, and the tests replay the frames of every make against a stand-in for Bleak and Home Assistant's Bluetooth.

- **Granboard:** a few ASCII characters per hit, the line and the pin of the switch under the bed, such as `3.4@`, and `BTN@` for the button, as the MIT-licensed apps [gran-app](https://github.com/sobassy/gran-app) by sobassy and [granboard-app](https://github.com/bastiennoel93/granboard-app) by bastiennoel93 read them. The lights of the board's ring stay off for now: no app documents how to set them reliably.
- **Unicorn Smartboard:** two bytes per hit, the number as the board counts it and the ring, as the [kcapp](https://github.com/kcapp/smartboard) project documents them; [pydarts](https://github.com/sufio/pydarts) reads them alike.
- **DARTSLIVE Home:** five bytes per hit with a code for each bed, as [dartboard-connector](https://github.com/minimalcorp/dartboard-connector) by minimalcorp and dartslive-scorer by drfletcher2k, which has gone from GitHub since, read them.
- **Boards of Smartness:** one byte per hit, with the codes of the DARTSLIVE Home, as [online-dart](https://github.com/GittiMcHub/online-dart) by GittiMcHub documents them.
- **Boards of SDBplay:** ten bytes per hit with a checksum, as [dartpunk](https://github.com/aassif/dartpunk) by aassif and [smart-dartboard](https://github.com/gamma/smart-dartboard) by gamma read them.

The projects of the last four makes give no license to reuse their code, so the integration takes only the facts of the protocols from them, in code of its own. [Decision 0024](decisions/0024-granboard-over-home-assistant-bluetooth.md) explains the choices for the Granboard, [decision 0906](decisions/0906-more-dartboards-over-bluetooth.md) those for the other makes.
