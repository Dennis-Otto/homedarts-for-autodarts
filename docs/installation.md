---
description: "Install HomeDarts for Autodarts from the Marketplace, add your board by its address and set it up. No Autodarts login, password or API key needed."
---

# Installation and setup

[← Documentation](README.md) · [Deutsch](installation.de.md) · [Nederlands](installation.nl.md) · [Français](installation.fr.md) · [Español](installation.es.md)

## Requirements

- **Home Assistant:** **2026.8** or newer ([why 2026.8](decisions/0022-home-assistant-2026-8-as-the-oldest-release.md))
- **Autodarts board:** Set up and working in the Autodarts Board Manager: **Board Manager 2**, Autodarts 2 without a screen (headless, recommended, tested up to 2.1.0; players run it on 3.0.1 and 3.0.2), or the classic **Board Manager 1**. Players report that **Autodarts Desktop** works too: 2.0.2 on Linux and 2.1.1 on Windows. **Autodarts X** by Winmau works as well, as a player reports: over Wi-Fi, with Autodarts 3.0.2 without a screen on another computer or in a virtual machine. The other Winmau Autodarts devices have not been tested yet; please [report](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/new?template=board_compatibility.yml) how it works with yours. **Autodarts Lens** has no Board Manager, so its darts are entered by hand, as without Autodarts
- **Network:** Home Assistant reaches the board PC on the local network, TCP port **3180** by default
- **Dartboard with Bluetooth:** A Unicorn Smartboard, or *(experimental)* a Granboard, a DARTSLIVE Home or a board of the Smartness or SDBplay app, within reach of Home Assistant's Bluetooth, see [Dartboards over Bluetooth](bluetooth.md)
- **Without Autodarts:** Any dartboard: you enter the darts on a keypad, see [Play without Autodarts](without-autodarts.md); it needs neither a board PC nor a network to the board

The integration needs **no Autodarts login, password or API key**. It never changes your board's registration with Autodarts. It has no link to the Autodarts cloud either: Autodarts issues no client IDs to third-party integrations ([decision 0025](decisions/0025-no-cloud-link.md)).

The Autodarts software on the board PC does need an **Autodarts account**: you sign in, or enter a board ID and an API key, when you set up the board there. The FAQ says [what works without the internet](faq.md#does-it-work-without-the-internet).

## Install

### From the Marketplace (recommended)

[![Open your Home Assistant instance and show this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Dennis-Otto&repository=homedarts-for-autodarts&category=integration)

1. Select the button above, or open **Settings → Marketplace** in Home Assistant, search for **HomeDarts** and open it.
2. Select **Install**, and **Install** again in the dialog.
3. Restart Home Assistant if it asks you to: a repair under **Settings → System → Repairs** reminds you and can restart it for you.

Home Assistant 2026.10 and older have no Marketplace yet. There, install [HACS](https://hacs.xyz) and take the same steps in it, with **Download** in place of **Install**. When you update Home Assistant to a release with the Marketplace, it takes over what HACS installed, with its updates.

The Marketplace shows new versions as an update in **Settings → Updates**. The update dialog shows the release notes, and after the update a repair asks you to restart Home Assistant. The Marketplace installs the signed release package `homedarts.zip`, the same file as a [manual installation](#manually).

The integration has been in the catalog since 20 October 2026 ([hacs/default#11306](https://github.com/hacs/default/pull/11306)). If you added it from a link before, as a custom repository, there is nothing to do: it counts as a repository of the catalog and keeps your installation and its updates.

#### Betas for testers

Every change for users becomes a beta of the next release a few minutes after it reaches `main`, such as `2.4.0-beta.2`. To test them, open **HomeDarts for Autodarts** in the Marketplace, then its menu (⋮) → **Include pre-releases**. The Marketplace then offers every beta as an update, with its notes; select **Exclude pre-releases** in the same menu, and the next release brings you back. A beta may have faults that the release won't: please report them in a [tester report](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/new?template=tester_report.yml).

### Manually

1. Download `homedarts.zip` of the latest release from [GitHub](https://github.com/Dennis-Otto/homedarts-for-autodarts/releases). It holds the files of the integration, without a folder around them.
2. Create the folder `custom_components/homedarts` in your Home Assistant configuration and unpack the file there. The result is `config/custom_components/homedarts/manifest.json`.
3. Restart Home Assistant.

The release workflow signs every package: `gh attestation verify homedarts.zip --repo Dennis-Otto/homedarts-for-autodarts` checks with the GitHub CLI that it was built from this repository, see [signed release packages](releases.md#signed-release-packages).

## Add your board

[![Open your Home Assistant instance and start setting up HomeDarts for Autodarts.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=homedarts)

There are three ways to add an Autodarts board. All of them end with the same, fully local board. A [dartboard without Autodarts](#4-a-dartboard-without-autodarts) and a [dartboard over Bluetooth](#5-a-dartboard-over-bluetooth) have a way of their own.

Which way fits your board:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/add-board-dark.png">
  <img src="images/en/add-board-light.png" alt="Which way to add a board: a dartboard without Autodarts gets the fourth way, Dartboard without Autodarts, and its darts are entered on the keypad; one with Bluetooth, such as a Granboard, gets the fifth, Dartboard over Bluetooth, and sends its darts itself. An Autodarts board with Board Manager 2 usually appears by itself as Autodarts board found under Discovered: select Add and confirm. Otherwise, enter the address of the board PC if you know it, or search for boards on this network, which opens the address form when it finds no board. Every way with Autodarts ends with the same local board, one device with all its entities" width="480">
</picture>

<img src="images/en/setup-menu.png" alt="The setup menu of HomeDarts: search for boards on this network, enter a board address, a dartboard over Bluetooth, or a dartboard without Autodarts" width="580">

### 1. Automatic discovery (Board Manager 2)

Board Manager 2 announces itself on the network (mDNS, `_autodarts-board._tcp`). Home Assistant then shows **Autodarts Board** with its address under **Settings → Devices & services → Discovered**. Select **Add** and confirm *Autodarts board found*. The dialog names the address, the Board Manager version and the number of cameras.

If the board later gets a new IP address, a repair, *Autodarts board found at a new address*, offers it: confirm it, and the board connects there. Home Assistant asks first, because any device in your network can announce a board.

### 2. Search for boards on this network

Choose **Search for boards on this network**. The integration asks the public Autodarts discovery service, which the Board Manager app uses as well, which boards are registered from your internet connection. Pick your board, and the integration connects to it locally. The entry and the device take the name the board has in Autodarts.

> The discovery service sees your public IP address, like any website. Nothing else is sent. If the service is unavailable or finds no new board, the address form opens instead.

### 3. Enter the board address

Choose **Enter board address** and enter the IP address or host name of the board PC, for example `192.0.2.10` or `autodarts.local`. The address that your browser shows for the Board Manager, such as `http://192.0.2.10:3180`, works as well. The port is normally **3180**.

<img src="images/en/setup-local.png" alt="The form to enter the Board Manager address and port" width="580">

The integration reads the board ID from the Board Manager. It rejects addresses that are not reachable or that have no board set up yet.

> **Tip:** give the board PC a fixed IP address in your router. With Board Manager 2, a repair offers the new address when it changes.

### 4. A dartboard without Autodarts

Choose **Dartboard without Autodarts** and give the board a name, such as *Garage*. You enter its darts on the keypad of the live card and the scoreboard, and the games, the training and the statistics work as with Autodarts; [Play without Autodarts](without-autodarts.md) explains it all. A home may have several of them, beside Autodarts boards, and each can [get its Autodarts board later](without-autodarts.md#autodarts-later).

<img src="images/en/setup-manual.png" alt="The setup form for a dartboard without Autodarts, with the name Dartboard filled in" width="580">

### 5. A dartboard over Bluetooth

Switch the board on. Home Assistant finds it by itself and offers it under **Settings → Devices & services → Discovered**: select **Add**. Otherwise choose **Dartboard over Bluetooth** and then the board. Home Assistant needs a Bluetooth adapter or an ESPHome Bluetooth proxy within reach of it, and the app of the maker must not be connected to the board. [Dartboards over Bluetooth](bluetooth.md) names the boards and shows the rest.

### After setup

Home Assistant creates one device, named after your board, with all [entities](entities.md). For a dashboard with everything, go to **Settings → Dashboards → Add dashboard → HomeDarts**, as the dialog at the end of the setup says: the [automatic dashboard](cards.md#automatic-dashboard) builds its views from your boards. If HomeDarts isn't offered there, [load the page again](troubleshooting.md#the-card-is-missing-or-outdated) first. Where Home Assistant is open on another screen, such as a tablet at the board, load the page there again once as well. On a dashboard of your own, **Add card** finds the cards when you search for *HomeDarts*; see the [card guide](cards.md).

## Reconfigure

Open **Settings → Devices & services → HomeDarts for Autodarts**, select the board's menu (⋮) → **Reconfigure**. You can:

- search for the board again or enter a new address, for example after a network change;
- connect the Autodarts board that a [dartboard without Autodarts](without-autodarts.md#autodarts-later) got, which keeps its games and statistics.

The board, its entities, their history and your dashboards stay as they are. The integration refuses an address that belongs to a different board.

## Options

Open **Settings → Devices & services → HomeDarts for Autodarts** and **Configure** (the cog) of your board. Every field is optional:

- **Power** and **Light:** the switch of the socket that powers your whole setup, and the light of the board. The Board view of the [automatic dashboard](cards.md#power-and-light) shows them as tiles to switch them; the integration never switches them by itself. Saving only these two doesn't restart the board.
- **Receive online matches from Tools for Autodarts:** the [bridge for online matches](online-matches.md), for a board in your local network; a dartboard without Autodarts doesn't have it.
- **Own training plans:** your [training plans](games.md#training-plans) in YAML, which the training card edits too.

## Update from Board Manager 1 to Board Manager 2

Autodarts replaces the classic Board Manager with the headless **Board Manager 2** and will turn the old one off once most players have migrated. Home Assistant shows a **repair notice** as long as a board runs Board Manager 1.

1. Install Board Manager 2 on the board PC as described by Autodarts.
2. Keep the integration as it is. It detects the new generation on the next read, reloads itself and adds the new entities: the cloud link, CPU and memory, the operating system, processor and detection software of the board PC, and the Board Manager update. Enabled camera entities switch from snapshots to the live stream.
3. Entities that only Board Manager 1 has, the cloud link switch and its connect and disconnect buttons, are removed automatically.

Your training session, entity IDs and dashboards are kept. What a player noticed on the board PC itself on the way, such as cameras to choose again, is under [From Autodarts 1.x to 2.x](troubleshooting.md#from-autodarts-1x-to-2x).

## Update from version 1.x

Up to version 1.18 this integration was called Autodarts, with the domain `autodarts`; since 2.0 it is HomeDarts for Autodarts, with the domain `homedarts`. Update it in the Marketplace or in HACS as usual and restart Home Assistant; if HACS says *No manifest.json file found*, restart Home Assistant first and update again ([HACS cannot update to 2.0](troubleshooting.md#hacs-cannot-update-to-20)). Then add **HomeDarts for Autodarts**, or select **Add** on the discovered board, and choose **Take over the boards of the integration Autodarts**: your boards keep their settings, entities, history, statistics and dashboards. A repair then asks for one more restart. With a manual installation, unpack the new version into `config/custom_components/homedarts`; the takeover removes the old folder.

[From Autodarts to HomeDarts](new-name.md) explains every step, what the takeover keeps and what you change yourself, such as automations that call `autodarts.start_game`.

## Switch from the original integration

[Trkal/HACSAutodarts](https://github.com/Trkal/HACSAutodarts), the prototype that HomeDarts started from, has the domain `autodarts`, HomeDarts the domain `homedarts`. So both can be installed side by side, and nothing has to be removed first. HomeDarts doesn't take over the entries of the original, so you add your board to HomeDarts.

1. Install HomeDarts as described under [Install](#from-the-marketplace-recommended), and [add your board](#add-your-board). The original keeps running.
2. Move your automations to the entities and events of HomeDarts. [Coming from another tool](coming-from.md#the-original-integration) names what takes the place of each sensor of the original.
3. When nothing uses the original any more, delete its entry in **Settings → Devices & services**: it holds the login of your Autodarts account.
4. In **Settings → Marketplace**, open the original integration, then its menu (⋮) → **Uninstall**. To take `Trkal/HACSAutodarts` off the list as well, select **Add from link** and remove it there. Restart Home Assistant.

## Remove

1. **Settings → Devices & services → HomeDarts for Autodarts**, open the board's menu (⋮) and select **Delete**. This also deletes everything the integration stored for the board: the training sessions, the practice game, the personal bests, the player profiles with their match history and doubles, the weekly report, the training calendar and the repair notices; with the last board, the [names](scoreboard.md#names-and-words) that the voices know ahead of time go as well. First, HomeDarts writes a [backup](statistics.md#backups) of it to `homedarts/backups` in the media folder, `/media/homedarts/backups` on Home Assistant OS: add the board again, and a repair offers to restore it. Highlight photos, recorded voices, exports and backups stay where they are.
2. To uninstall the code: in **Settings → Marketplace**, open **HomeDarts for Autodarts**, then its menu (⋮) → **Uninstall**. When you delete the last board in step 1, Home Assistant asks right away whether to uninstall it as well. For a manual installation, delete `config/custom_components/homedarts`.
3. Restart Home Assistant. The dashboard cards disappear with the integration. Remove dashboard cards and automations that use them.

The integration changes nothing on the board, so the board keeps working as before.
