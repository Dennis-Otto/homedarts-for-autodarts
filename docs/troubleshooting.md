---
description: "Fix common problems of HomeDarts: setup, repairs, a board that is missing or does not update, the switch from its old name, the move to Autodarts 2, and logs."
---

# Troubleshooting

[← Documentation](README.md) · [Deutsch](troubleshooting.de.md)

Start with the quick checks. Below them are the messages of the setup, the repairs, what can go wrong while you play, and how to get the logs for a bug report.

**On this page:** [Quick checks](#quick-checks) · [Setup](#setup) · [Repairs](#repairs) · [Operation](#operation) · [From Autodarts 1.x to 2.x](#from-autodarts-1x-to-2x) · [Diagnostics and logs](#diagnostics-and-logs)

## Quick checks

1. **Is the Board Manager running?** Open `http://<board-ip>:3180` in a browser on a device in the same network. Board Manager 1 shows its app; Board Manager 2 answers on `http://<board-ip>:3180/api/state`.
2. **Is the entity *Local connection* on?** If not, Home Assistant cannot reach the board. Check the address, the port and the network between them (VLANs, firewall, Docker networking).
3. **Is the entity *Realtime connection* on?** If not, updates still arrive every 2 seconds, but not instantly. See [realtime connection](#no-realtime-updates).

## Setup

- *Enter an IP address or hostname only*: The text is no address of a board, for example because of a space in it or `https://` before it. Enter the IP address or host name, or paste the address that the browser shows for the Board Manager, which starts with `http://`.
- *No Board Manager answers at this address.*: Wrong address or port, the Board Manager is not running, or something else answers on that port. Open the address in a browser, as step 1 above says, and correct it in the form, which keeps what you entered.
- *The board refused access (HTTP 401 or 403)*: The Board Manager itself needs no login, so something in front of port 3180 blocks Home Assistant, for example a reverse proxy, a firewall or a login page. Let Home Assistant reach the board directly, or enter the board's own address.
- *No board ID is configured in Board Manager*: The board has not been set up with Autodarts yet. Finish the setup in the Board Manager, then try again.
- *No new boards were found automatically*: The search only finds boards that registered from your internet connection and that are not set up yet. Enter the address instead.
- *The board search is unavailable right now*: The Autodarts discovery service is unreachable. Enter the address instead.
- *This Autodarts board is already configured*: The board is already set up. Use **Reconfigure** to change its address.
- *This address belongs to a different board*: **Reconfigure** found another board at the new address. Enter the address of the board this entry belongs to, or add the other board as a new entry.
- *The board announced on your network does not answer*: A discovered board did not answer at the address it announced, for example because the Board Manager stopped meanwhile. Start the Board Manager and add the board again, or enter its address.
- *Setup of this board is already in progress*: Another setup of the same board is open, as when the board announces itself while you set it up. Finish or close that setup. A discovered board that waits for its confirmation stops neither **Search for boards on this network** nor **Enter board address**: once the board is set up, its discovered card goes away.
- *No board of the integration Autodarts is left to take over*: Every board set up under the former name of HomeDarts is taken over already. HomeDarts takes over only its own boards, not those of other integrations named Autodarts: add such a board as a new one ([coming from another tool](coming-from.md)).
- **The board is not discovered automatically:** Automatic discovery needs Board Manager 2 and mDNS in your network. Home Assistant in Docker needs `network_mode: host`, and mDNS does not cross VLANs without a repeater. Use the search or the address instead.

## Repairs

Home Assistant shows these notices under **Settings → Repairs**:

- **Autodarts board address points to a different board:** The configured address answers with a different board ID, for example because IP addresses were swapped. The entities stay unavailable so that they never show another board's data. Open the integration, choose **Reconfigure** and select the correct board. The notice disappears by itself.
- **Calibrate the Autodarts board:** At least 20 % of the last 100 darts, and at least 50 darts in all, needed a correction, by the board, on the scoreboard or with `homedarts.correct_dart`, see *Detection correction rate*. Remove all darts, open the notice and confirm: the integration calibrates all cameras and counts again from zero. The notice also disappears once the rate falls below 10 %. It also comes when a calibration ended in an error, and on Board Manager 2 when the board reports no calibration, see [below](#the-board-reports-a-calibration-problem).
- **Update the board to the new Autodarts Board Manager:** The board still runs the classic Board Manager 1, which Autodarts will switch off. Install Board Manager 2 on the board PC. The integration switches over by itself and the notice disappears.
- **Autodarts board sees a hand all the time:** The board reports a hand that doesn't move and detects no darts, see [below](#darts-are-not-counted-while-the-board-sees-a-hand). Confirm the notice to restart the detection.
- **Autodarts board found at a new address:** The board no longer answers with its board ID at its configured address, but it answers at another one, where Board Manager 2 announced it (mDNS), for example after a DHCP change. Open the notice and confirm only if it is your board: the integration checks the address once more, switches to it and reloads. Entities, training and settings are kept. See [address changes](how-it-works.md#address-changes).
- **Autodarts board refuses access:** The board answers with HTTP 401 or 403. The Board Manager needs no login, so a reverse proxy, a firewall or a login in front of port 3180 blocks Home Assistant. Let Home Assistant reach the board; the notice disappears with the next successful read.
- **Autodarts board answers in an unknown format:** A required read (state, settings or `/api/system`) answered three times in a row in a format this version does not understand, typically after a Board Manager update. Update the integration. If the notice stays, [report it](#report-a-bug) with the diagnostics; the log names the affected reads.
- **A backup of … is available:** A board was added again with the same board ID and nothing stored yet, and there is a backup of it, such as the one written when it was deleted. The notice asks first: **Restore the backup** reloads the board with the backup, once you confirm, and replaces what the board stored since it was added, which it backs up first; **Keep the new start** changes nothing. See [Backups](statistics.md#backups).
- **A backup of … is available for …:** The same for a [dartboard without Autodarts](installation.md#4-a-dartboard-without-autodarts), which gets a new board ID with every setup: the backup is the newest one with player data of a deleted dartboard without Autodarts, named after it. **Restore the backup** also makes its backups those of the new board; **Keep the new start** changes nothing.
- **Blueprint not updated: …:** You changed a blueprint of HomeDarts, or imported it from a newer state of the repository, so the update of the integration left your file as it is. The notice asks first: **Replace my file** takes the version of the integration, once you confirm, and the automations made from it keep their settings and reload; **Keep my file** changes nothing. A later release that changes the blueprint asks again. See [Updates of the blueprints](automations.md#updates-of-the-blueprints).
- **The HomeDarts board … blocks the takeover of the Autodarts board …:** A board was set up anew while the integration under its old name still holds it, so the switch to HomeDarts can't take the old board over. The notice asks first: **Take the board over** deletes the new board, once you confirm, keeping what it recorded as a backup, and takes the old one over with its entities, statistics and training; **Leave both** changes nothing. See [the new name](new-name.md#questions).
- **Some automations, scripts or dashboards still use the old name:** HomeDarts took over your boards, but the automations, scripts and YAML dashboards it lists still call actions such as `autodarts.start_game` or use cards such as `custom:autodarts-card`. Replace `autodarts.` with `homedarts.` in their actions and `custom:autodarts` with `custom:homedarts` in the types of their cards. At each start of Home Assistant the repair looks again, and it goes once nothing is left. See [automations stop after the switch](#automations-stop-after-the-switch-to-homedarts).
- **A voice of … is recorded without a limit:** An automation or a script records a voice pack with an engine whose provider may charge for it, and nobody has said how much it may be. Set the field `limit` of [`homedarts.generate_voice_pack`](entities.md#record-a-voice-pack-homedartsgenerate_voice_pack), or a limit beside the voice in the [settings of the caller](scoreboard.md#elevenlabs). The notice disappears by itself.
- **The voice … is gone at ElevenLabs** and **ElevenLabs refuses the voice …:** A voice that speaks on one of your dashboards, on all screens of a board through its page [Sound & show](scoreboard.md#sound-and-show), or in an automation or a script, was recorded with a voice that ElevenLabs no longer has, or doesn't let your account use. The caller goes on with everything that is recorded, but learns no new names, calls and sentences. The notice lists where the voice speaks: record another one and choose it there, or tap **Try again** beside the voice in the [settings of the caller](scoreboard.md#elevenlabs) once you have changed your plan. The notice disappears by itself, once another voice speaks there or this one works again.
- **ElevenLabs switches the voice … off on December 31, 2026:** The same for a voice that was recorded with one of the default voices of ElevenLabs, before that day. Until then, record what is still missing, also the names of people who may play one day. The notice disappears by itself once another voice speaks there, and after that day **ElevenLabs has switched the voice … off** takes its place: The caller goes on with everything that is recorded, and HomeDarts asks for nothing more with it by itself, as ElevenLabs may answer with another voice.
- **ElevenLabs has the voice … only until …:** Whoever shares the voice from the library with which yours was recorded takes it back. Until that day, record what is still missing, also the names of people who may play one day. Everything that is recorded goes on speaking after it. The notice disappears by itself once another voice speaks there.
- **ElevenLabs switches …, the voice of your speakers, off on December 31, 2026**, **ElevenLabs has …, the voice of your speakers, only until …** and **ElevenLabs refuses …, the voice of your speakers:** What has no recording, such as a new name, comes from your [speakers](speakers.md#voice-volume-and-quiet-hours) in the voice that stands in the options of ElevenLabs in Home Assistant. That one ends on this day, because it is a default voice or because whoever shares it takes it back, or ElevenLabs refuses it already, such as without a paid plan. Follow the link in the notice to these options and choose another voice. The notice names the one that ElevenLabs suggests in its place, or leads to the page with all of them. It disappears by itself once you have chosen. After December 31, HomeDarts goes on asking for the voice, and there is a notice again only when ElevenLabs refuses it.
- **Restart Home Assistant to finish the switch to HomeDarts:** The takeover removed the files of the integration under its former name, which stays loaded until Home Assistant restarts. Open the notice and confirm to restart.

**Keep the new start**, **Keep my file** and **Leave both** move their notice to the ignored repairs, which the menu ⋮ of **Settings → Repairs** shows. Home Assistant offers no **Ignore** for a notice that opens a dialog of its own, so these options are the way to put it away. Opened from the ignored repairs, the notice asks again, so you can still restore, replace or take over later.

## Operation

### Entities are unavailable

- **All board entities unavailable:** the Board Manager has not answered three reads in a row; one or two missed reads, a few seconds, keep the last values. The entities recover by themselves within seconds after the board is back. Training, practice game, personal bests and the board events stay available, also when the board is switched off while Home Assistant starts.
- **Settings and camera entities unavailable, the rest works:** the board has not reported its configuration yet. This resolves with the next read, at the latest after 30 seconds.
- **Unavailable after a Board Manager update:** the integration reloads itself when the generation changes. Wait a few seconds.

### Messages on the board's entry

**Settings → Devices & services → HomeDarts for Autodarts** shows why a board is not loaded or its entities are unavailable:

- *Board Manager does not answer*: The board is offline or unreachable. Check that the board PC and the Board Manager run; the entities recover by themselves.
- *Enter the local Board Manager address: open the menu of this entry and select Reconfigure*: The entry has no local address, for example an old cloud entry. Open the entry's menu (⋮) → **Reconfigure** and enter the address.
- *Board Manager answers in a format this version of the integration does not understand*: Usually after a Board Manager update. Update the integration; see **Autodarts board answers in an unknown format** under [repairs](#repairs).
- *Board Manager refused access*: See **Autodarts board refuses access** under [repairs](#repairs).
- *The stored training of this board comes from a newer version of the integration*: The integration was downgraded after a newer version had saved the training, the practice game and the statistics. Install that version again, or restore a backup of Home Assistant from before the update. The board does not load until then, and the stored data stays unchanged.
- *The stored training of this board cannot be read right now*: Home Assistant could not read its `.storage` folder, for example because the disk is full or the permissions changed. Check the free space and the permissions of `.storage`; Home Assistant tries again by itself and overwrites nothing in the meantime.
- *The stored training of this board cannot be restored*: The stored data does not fit what this version expects. [Report a bug](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/new/choose) with the log and the diagnostics; the stored data stays unchanged.

### An action fails

- *The board did not accept the action*: The board rejected the command or did not answer. Check the connection and try again.
- *This board does not support the action*: The Board Manager has no such command, for example the camera streams on Board Manager 1.
- *Board Manager refused access*: See **Autodarts board refuses access** under [repairs](#repairs).
- *No Autodarts board with a local connection is loaded*: Every `homedarts` action needs a board that is connected locally and loaded. Check the entry under **Settings → Devices & services**.
- *Unauthorized*: `homedarts.delete_player`, `homedarts.rename_player`, `homedarts.export`, `homedarts.backup`, `homedarts.restore`, `homedarts.link_player` and `homedarts.unlink_player` delete, write out or replace the players' data, and `homedarts.save_highlight`, `homedarts.generate_voice_pack` and `homedarts.delete_voice_pack` write or delete files, so only administrators may run them, for example not the user of the screen at the board. Automations run them, too.
- *Several Autodarts boards are set up. Choose the board.*: With more than one board, choose the board in the action, the `config_entry_id` field in YAML.
- *Config entry … was not found*, *… does not belong to integration homedarts* or *… is not loaded*: The board chosen in the action was deleted, is another integration's entry or is not loaded. Choose the board again; a board that does not load shows why on its entry.
- *… is on the list of players more than once*: Every player needs a name of their own. Players without a name may appear more than once.
- *A player name cannot contain curly brackets, …*: Home Assistant would read these characters as the start of a template. Leave out `{`, `}`, `%`, `#` and control characters.
- *Killer needs at least two players*: Name two to eight players in the action, or set *Practice players* to 2 or more.
- *There is no player profile named …*: Check the spelling; upper and lower case do not matter. The *Player profiles* sensor lists every profile.
- *There is no person … in Home Assistant*: `homedarts.link_player` needs a person entity, such as `person.alex`. Create the person under **Settings → People** first.
- *Teams need four players*: Teams play 1 and 3 against 2 and 4: name four players, or set *Practice players* to 4.
- *Teams play X01 and the Cricket games*: Switch *Teams* off for party and training games.
- *A start score is 0, for the game's start score, or 2 to 1001*: Correct `start_scores` in the action or the *Practice start score player N* setting.
- *The start scores name … values, but only … players play*: `start_scores` has at most one value per player, in throwing order; with the bot, its seat counts, too. Leave out the extra values.
- *A start score of 3 cannot be checked out with double or master in and double or master out, …*: The only darts that open it, D1 and T1, leave 1 or end on a triple. Choose another start score, or other in and out modes: only master in with master out can win it.
- *… is not a bed of the board*: `segment` of `homedarts.correct_dart` or `homedarts.throw_dart` takes S1 to S20, D1 to D20, T1 to T20, 25 for the outer bull, BULL for the bullseye or MISS.
- *Name the bed with segment, or where the dart is with x and y*: `homedarts.correct_dart` and `homedarts.throw_dart` need the bed, the position, or both.
- *Give the position with both x and y …*: A position needs `x` and `y`, each from -3 to 3: 0 is the center, 1 the outer edge of the double ring, and `y` points to the 20.
- *The position given is in …, not in …*: The bed follows from the position. Leave out `segment`, or give the bed at that spot.
- *The current visit has no dart …*: `homedarts.correct_dart` and `homedarts.remove_dart` take dart 1, 2 or 3 of the current visit once it is on the board. A visit whose darts were pulled comes back with `homedarts.undo_visit`.
- *The bot's darts cannot be corrected or deleted*: They come from Home Assistant, not from the board. Only the darts of a player can be corrected or deleted.
- *A visit that was entered as its score has no darts of its own to delete*: Take the visit back with `homedarts.undo_visit`, and enter its score again.
- *Nobody has deleted a dart of the current visit*: `homedarts.bring_back_dart` brings a dart back until its visit ends. After that, `homedarts.undo_visit` takes the visit back, without the deleted dart.
- *Manual entry is off*: `homedarts.throw_dart` enters darts only while the *Practice manual entry* switch is on. Switch it on first.
- *The bot is at the board*: The bot is throwing its visit. Wait for it, or end it with `homedarts.next_player`.
- *The visit already has three darts*: Pass the turn with `homedarts.next_player`, or pull the darts, before you enter the next dart.
- *The visit has no darts to end*: Without darts, `homedarts.next_player` passes the turn only where a player may pass: in X01, the Cricket and the party games, but not in the training games, in a bull-off or while the Killer numbers are chosen.
- *There is no visit to undo*: `homedarts.undo_visit` takes back the last completed visit, while the current visit has no dart and neither the game nor the training session has changed since. Pull the darts first, or delete those that do not count with `homedarts.remove_dart`; the darts of the current visit are corrected with `homedarts.correct_dart`.
- *The bot level is 0, for no bot, or a 3-dart average of 5 to 120*: Correct `bot_level` in the action or the *Practice bot level* setting.
- *The export folder … must not be hidden, and Home Assistant must allow writing to it*: Leave the folder empty for `homedarts/exports` of the media folder, or choose a folder that does not start with a dot in `www`, in a media folder or in a folder listed in `allowlist_external_dirs`.
- *The export could not be written*: The folder is not writable or the disk is full; the message names the reason.
- *… exports were written in the last hour*: The integration writes a limited number of exports per hour. Try again later.
- *This tournament format takes … to … players*: Name as many players as the format takes, each with a name of their own: three to eight in a round robin, six to 32 with groups, three to 32 otherwise.
- *… players don't fit into … groups*: Choose fewer groups, or let the board choose them (*Tournament groups* `0` for the *Start tournament* button), or fewer qualifiers (*Tournament qualifiers per group*), so that every group has three to eight players and more than go on.
- *No tournament is being played*: *Next tournament match* and *Stop tournament* need a running tournament.
- *A tournament is being played*: Only one tournament runs at a time. Stop it before you start a new one.
- *The tournament is over*: The final is played; *Next tournament match* has no match left. Stop the tournament, or start a new one.
- *… plays in the tournament*: A player of the running tournament cannot be renamed, merged or deleted. Stop the tournament first.
- *… and … both play the match being played*: One player cannot take two seats. Merge the two profiles when the match is over.
- *The tournament match of … against … is still being played*: *Next tournament match* waits for the pause between two matches. Play the match to the end, or stop the tournament.
- *No match of the tournament is ready for this board yet*: On several boards, a board waits until another one has a result. Its next match then starts by itself.
- *… plays in a tournament already*: A board plays one tournament at a time. Stop that one, or leave the board out of `boards`.
- *A win must bring more points than a loss, …*: Correct `win_points`, `draw_points` and `loss_points`, or the *Tournament points* settings: a draw is worth from a loss to a win.
- *There is no training plan called …*: Name one of the four plans of the integration by its key, such as `warm_up`, or one of your own by its name.
- *These steps make no training plan*: A plan has one to twelve steps, each a training game with at most one limit; see [Training plans](games.md#training-plans).
- *A visit's score can be entered while an X01 leg is played*: In other games and in the bull-off, enter the darts of the visit instead.
- *No visit scores … from … with these rules and darts*: Check the score: no three darts make 179, for example.
- *No visit checks out …*: The darts cannot finish what is left, such as 159 with double out. Enter the points the visit scored instead.
- *The board has darts of this visit*: The cameras have seen darts already. Correct them, or pull them before you enter the visit as a score.
- *It is …'s turn, not …'s*: The action named a player who is not at the board. Name the one who is, or leave `player` out.
- *The camera … does not exist or is disabled*: The cameras of an Autodarts board are disabled at first: enable the camera on the device page of the board.
- *… highlight photos were saved in the last hour*: The integration saves at most 120 photos in an hour. Try again later, and check whether an automation loops.
- *ElevenLabs no longer has this voice*, *ElevenLabs doesn't let your account use this voice* and *ElevenLabs switched its default voices off*: What is recorded goes on speaking, but new names and sentences need another voice; see [which voices an account can use](scoreboard.md#elevenlabs).
- *Your key may not use the library yet* and *Your key may not invent voices yet*: Open the key at ElevenLabs under *Developers*, *API Keys*, give it the permission that the message names, and tap once more. See [a new voice, right in the settings](scoreboard.md#a-new-voice-right-in-the-settings).
- *The voice pack … exists and was not generated*: The integration never writes over a pack that it didn't record. Choose another name.
- *The backup … must be a JSON file outside hidden folders, …*: Give the path of a backup in `www`, in a media folder or in a folder listed in `allowlist_external_dirs`.
- *The backup … comes from a newer version of the integration*: Install that version of HomeDarts or a later one, then restore it.
- *The backup … holds darts this board has already*: Merging it would count them twice. Merge each other board once, or restore with `mode: replace`.

### HACS cannot update to 2.0

HACS says *No manifest.json file found 'custom_components/autodarts/manifest.json'* when you update from 1.x. Since 2.0 the integration lives in `custom_components/homedarts`, and a running HACS keeps the folder that it found when Home Assistant started. Restart Home Assistant, update in HACS again and restart once more; then [switch over](new-name.md#switch-over) as usual.

### Automations stop after the switch to HomeDarts

Since 2.0 the actions of the integration start with `homedarts.`, such as `homedarts.start_game`, and its cards with `custom:homedarts`. Once HomeDarts has [taken over your boards](new-name.md), the actions of the old name, such as `autodarts.start_game`, no longer exist:

- **Automations and scripts** that call them fail because Home Assistant finds no such action. Replace `autodarts.` with `homedarts.`; the repair *Some automations, scripts or dashboards still use the old name* lists them.
- **Dashboards in YAML** show *Custom element doesn't exist: autodarts-card*. Replace `custom:autodarts` with `custom:homedarts` in the types of the cards and the strategy, and `board_style: autodarts` with `board_style: flat`.
- **Triggers and conditions on entities** keep working: the entity IDs stay, such as `event.autodarts_board_events`.

[What you change yourself](new-name.md#what-you-change-yourself) has the details.

### No realtime updates

*Realtime connection* is off, and changes appear with a delay of about 2 seconds:

- A proxy or firewall between Home Assistant and the board may block WebSocket connections to port 3180. If the board answers reads but its realtime events stay away for about half a minute, the log shows one warning.
- After a restart of the Board Manager, the integration reconnects as soon as a read finds the board back, otherwise within 60 seconds at most.

### Darts are counted wrongly in the training session

- Darts on the board while Home Assistant starts are deliberately ignored.
- If a takeout is not detected and new darts follow, the previous visit is closed and the new darts are counted.
- If the connection is interrupted during a visit, the visit continues when the board still shows its darts afterwards. If the darts were pulled meanwhile, the visit is completed with the darts known before the interruption; darts thrown after that during the interruption are not counted.
- The training session counts what the board detects. If the board detects a wrong segment and you correct it in Autodarts, the session follows the correction only if the board reports it.

To start over, press **New training session** or *New session* on the training card. To stop counting in sessions, turn off the **Training session** switch and *Start sessions automatically*. If the darts of another app, such as Autodarts itself, shall count for nothing at all, set [*What counts*](entities.md#what-counts) to *Only games in HomeDarts*.

### My darts count for nothing

*What counts*, in the **Training** view of the automatic dashboard, is on *Only games in HomeDarts*. Then darts count only in a game that somebody has started in HomeDarts, and no dart starts one, also not after a match. The status on the cards says what comes first: start a game, or tap **Continue**, for which the next leg waits when you play alone. To count free practice as well, choose *Every dart*. [What counts](entities.md#what-counts)

### The bull-off measures a wrong distance

The distance comes from the position that the board reports for the dart. [How the bull-off works](games.md#bull-off).

- **It is about a millimeter:** the cameras see a dart no closer than that. Calibrate the board if darts near a wire often land in the wrong bed as well.
- **The distance belongs to the wrong dart:** throw one dart each. A second one counts for the next player.
- **A dart has no distance:** it was entered or corrected by hand, or its position didn't fit its bed.
- **None of these:** [download the diagnostics](#download-diagnostics) right after the bull-off, before Home Assistant restarts, and attach them to a bug report. Under `bull_offs` is every dart as the board reported it.

### Darts are not counted after a takeout

The status stays *Takeout in progress* although the board is empty, and new darts are not counted. Board Manager 2.0.2 sometimes starts a takeout again right after one and keeps it, as a player reported. While *Free a stuck takeout* is on, the integration [resets the board](entities.md#a-takeout-the-board-never-finishes) after ten seconds and play goes on; the log names every reset at info level.

- To free the board at once, press **Reset detection**.
- If the board is still stuck, or still shows a dart or a hand that isn't there, press **Restart detection**; in a running game, the scoreboard offers it after 15 seconds. If that doesn't help either, restart the Board Manager.

### Darts are not counted while the board sees a hand

*Hand detected* stays on, on Board Manager 2.1, although nobody is at the board, and no dart counts, also after a calibration. On a real board this began when its light ring was switched on with the detection running; the light is the likely cause, not a proven one. See [A hand the board sees all the time](entities.md#a-hand-the-board-sees-all-the-time).

- Restart the detection, with the button *Restart detection*, on the scoreboard in a running game, or by confirming the notice *Autodarts board sees a hand all the time*. While *Free a stuck takeout* is on, the integration does this itself after a minute, if no game it runs itself is running and no dart is on the board. A match on play.autodarts.io doesn't hold it back.
- If a routine switches the board's light, switch it before the detection starts, or [restart the detection after it](automations.md#restart-the-detection-after-the-light).

### The board reports an error

The live card, the board status card and the scoreboard turn red and say *Board reports an error*, or *Calibration failed* when the board names that reason. *Detection status* reads *Error*, and its attribute `reason` is `calibration_failed` then. Darts may not count until the error is gone.

- **Calibration failed:** make sure that the light of the board is on, remove all darts and tap *Calibrate all* on the board status card. A board that calibrates on start fails in the dark: switch its light on before its PC or the detection starts. See [a calibration problem](#the-board-reports-a-calibration-problem).
- **Board reports an error:** Autodarts Desktop or the Board Manager names the error, such as a camera that doesn't start. Solve it there, then stop and start the detection.
- **Board status unknown**, in gray, is no error: the board reports a status that your version of HomeDarts doesn't know. Update HomeDarts; if it stays, [report a bug](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/new/choose) with the [diagnostics](#download-diagnostics), which name the status.

### A camera is reported as a problem

*Camera problem* turns on when a camera delivers no frames for 15 seconds during active detection. Check the camera's cable and USB port, and whether the camera appears in the Board Manager. Calibrating once more often helps as well.

### The board reports a calibration problem

*Calibration problem* turns on when a board with Board Manager 2 reports that it isn't calibrated, on Board Manager 2.1 that the calibration of a camera is missing or its fit failed, or when the last calibration ended in an error; its attribute `failed_cameras` names the cameras that the board names. Until the board is calibrated, darts can count wrong or not at all, so the notice **Calibrate the Autodarts board** comes too; it disappears once the board reports a calibration again.

After a calibration that failed, Autodarts Desktop 3 goes on with the earlier one, made perhaps in other light or before a camera moved. *Calibration problem* and the notice then stay until a calibration succeeds, also after a standby or a restart. A calibration that succeeded while Home Assistant was off doesn't count: calibrate once more.

Remove all darts and confirm the notice, or press *Start automatic calibration*. A fit that fails again usually has a reason at the board: a camera that moved or is out of focus, a dart or a hand in the picture, or light that changed since the last calibration. *Calibration error* shows how exact the fits are that hold: a value that climbs over the weeks says that a camera is drifting, long before darts count wrong. The optional *Calibration problem* of the [board problem alert](automations.md#board-problem-alert) sends you a message when it happens.

### The card is missing or outdated

- ***Error loading the dashboard strategy: Timeout waiting for strategy element ll-strategy-dashboard-homedarts-dashboard to be registered*:** load the page again, on every screen that says so. Home Assistant gives a page the parts of HomeDarts only while it loads. A page that was open before you set up your first board, or one that you opened while Home Assistant was still starting, is without them until then. In the companion app, close the app completely and open it again. If the message comes back, use *Settings → Companion app → Debugging → Reset frontend cache* there, or a private window in a browser, and look at *Settings → Dashboards → ⋮ → Resources*: where `homedarts-strategy.js` is missing, restart Home Assistant.
- ***Add dashboard* doesn't offer HomeDarts:** for the same reason. Load the page again, then open *Settings → Dashboards → Add dashboard*. The link in the dialog at the end of the setup does that by itself.
- **Custom element doesn't exist: homedarts-card:** restart Home Assistant after installing, then reload the browser page.
- **A blank space where a card should be, or *This card did not load* there:** the browser could not load the cards, such as over Wi-Fi that dropped out for a moment. Tap the message, or reload the page. When it comes back each time, the browser console says `HomeDarts: the card module did not load`, with the reason; behind a proxy, check that it doesn't cut off the large file `homedarts-card.js`.
- **Nothing or *Custom element doesn't exist* on Home Assistant Cast:** restart Home Assistant once after installing or updating the integration, then cast again. *Settings → Dashboards → ⋮ → Resources* lists `homedarts-strategy.js` under `/homedarts/`, in the folder of the version; with resources in YAML, add the [lines](cards.md#home-assistant-cast) yourself.
- **Only the top bar of the scoreboard on Home Assistant Cast, the rest stays dark:** the Chromecast has an older browser, which comes with its firmware, and HomeDarts 2.6.1 and older call something there that it doesn't know. Update HomeDarts, restart Home Assistant and cast again: the cards then show in plain colours. Another Chromecast, such as one built into a TV, may have a newer browser and show the scoreboard as it is.
- **Only the title and the darts of the visit on Home Assistant Cast, without the players and their scores:** the Chromecast has an older browser, and HomeDarts 2.8.0 and older left the scores of a full-height scoreboard, as the generated dashboard shows it, no room there. Update HomeDarts, restart Home Assistant and cast again.
- **Plain colours without their tints:** the browser is older than the cards are made for (Safari 16.4, Chrome 111, Firefox 121 or newer, see [Browsers](scoreboard.md#browsers)). The cards work there and fit the screen, in plain colours. For the tints, update it, on Android the *Android System WebView* in the Play Store, or use another device.
- **An old version of a card after an update:** an open page [loads the new cards by itself](scoreboard.md#after-an-update) once nobody misses it. To have them at once, reload the page. In the companion app, use *Settings → Companion app → Debugging → Reset frontend cache*.
- **The training history is empty:** the history is read from the recorder. It needs the `recorder` integration (enabled by default) and fills with completed visits.

### Moments of online matches don't arrive

Follow the [online bridge](online-matches.md) step by step and watch the *Online bridge last event* sensor:

- **No sensor:** the bridge is off. Turn it on in the options of the board (**Configure**).
- **The address itself:** open it with `?event=gameon` added in a browser of your home network. If the sensor does not change, the browser cannot reach Home Assistant at this address: use the address you open Home Assistant with. An address from outside your home network needs *Accept calls from outside your home network*.
- **Only from the Autodarts page:** check that the WLED feature of Tools for Autodarts is on, the effects are enabled and the Autodarts page is open. The developer tools of the browser (F12, *Console*) show calls that the browser blocked, for example as *Mixed Content*; see [mixed content](online-matches.md#limitations).
- **Some moments only:** a trigger the bridge does not know is named once in a warning in the Home Assistant log. Tools for Autodarts plays one effect per trigger, so remove other effects with the same trigger.

### The speaker says no names

You hear "you require 40", but never who throws first, who leads or who has won. The voice that you chose has no names, as many finished ones, and a speaker can't borrow the voice of your browser. Open **Sound & show → Voice** on the scoreboard, or the voice in the settings of the card: right below the voice, HomeDarts says so and names the text-to-speech engine that can say the names. One tap chooses it. If you see nothing there, Home Assistant has no such engine yet, for example [Piper](https://www.home-assistant.io/integrations/piper/), which is free and speaks at home. [If something is off](speakers.md#if-something-is-off) has the other reasons.

## From Autodarts 1.x to 2.x

A player moved a board PC with Ubuntu 24.04 and three cameras from Autodarts 1.x to Autodarts Desktop 2.0.2 and reported what changed on the way. Other systems and versions may behave differently. The integration itself needs no change: it notices Board Manager 2 by itself, reloads and adds the entities of Board Manager 2, and the training, the games and the statistics stay ([Board Manager generations](how-it-works.md#board-manager-generations)).

- **The detection does not start, and the log of Autodarts says that no camera is streaming:** 2.x takes over the sign-in of the board, but not its list of cameras. Choose the cameras again, in the same order as before: the calibration belongs to the camera's slot, not to the camera. Cameras of the same model can share one serial number; the USB port they are plugged into tells them apart.
- **The detection does not start while the board PC is offline:** After every start, 2.x waits until it has reached the Autodarts server once. From then on, the board answers in the local network, and the integration works as before.
- **2.x cannot open port 3180 at its first start:** The old Board Manager, or a browser tab still connected to it, can keep the port busy for a moment. Close the tab, and start the app again once the port is free.
- **Darts are not counted after a takeout:** Board Manager 2.0.2 sometimes keeps a takeout on the empty board. With [*Free a stuck takeout*](entities.md#a-takeout-the-board-never-finishes) on, the integration frees it after ten seconds, see [Darts are not counted after a takeout](#darts-are-not-counted-after-a-takeout).
- **The detection stops after some minutes without darts:** That is the standby of the board. [*Camera standby*](entities.md#board-settings) sets the idle minutes, 5, 10, 15, 30 or 60, and the [*Detection*](entities.md#controls) switch starts the detection again, also from an automation.

**Home Assistant on HTTPS:** the cards of this integration show what Home Assistant knows and call its actions; they never contact the board themselves. A browser that opens Home Assistant over HTTPS therefore blocks nothing of them, with 1.x as with 2.x. Only the integration talks to the board, over HTTP in the local network.

## Diagnostics and logs

### Download diagnostics

**Settings → Devices & services → HomeDarts for Autodarts →** the board's menu (⋮) → **Download diagnostics**. The file contains the board state, the settings summary, under `options` the number beside the button of a dartboard with Bluetooth, whether a power and a light are chosen and how many training plans of your own there are, under `local_readings` the motion, whether the cameras run, the frame rates and the load of the board PC, the Board Manager generation, connection states and the poll interval, the practice game with its rules and whether a bull-off runs, under `bull_offs` what the board said during the last five bull-offs since Home Assistant started, with the bed and the position of every dart, and the numbers of stored sessions, personal bests, player profiles, matches and darts at a double. Under `connection`, it also shows the connection history: failed reads in a row, the kind of the last error, the last successful read, how long the board has been away, the duration of the last read, reads answered in an unknown format and, for the realtime connection, connects, failed attempts, the current back-off, why it last ended and how many frames were skipped, and under `stuck_takeout` whether stuck takeouts are freed, whether one is being timed, and how many resets the board took or refused, and under `stuck_hand` whether a hand counts as stuck, whether one is being timed, and how many restarts the board took or refused, with the last one. The board ID, the board name, addresses and player names are redacted; error messages are not included.

### Enable debug logging

On the integration page, select **Enable debug logging**, reproduce the problem and then select **Disable debug logging**. Home Assistant downloads the log. Alternatively, in `configuration.yaml`:

```yaml
logger:
  default: warning
  logs:
    custom_components.homedarts: debug
```

### Report a bug

Open an [issue](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/new/choose) with the Home Assistant version, the Board Manager version, the diagnostics file and the relevant log lines. Report security problems privately as described in [SECURITY.md](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/SECURITY.md).

Within a few minutes, an AI issue assistant posts a first analysis, often with a fix or the part of the documentation that helps, and asks for anything that's missing. The maintainer reads every issue as well. If questions stay unanswered, a reminder follows after 15 days and the issue closes after 30 days; an answer reopens it. A likely duplicate closes 3 days after a notice unless you object. A fixed issue stays open until a release ships the fix and then closes with a link to the release ([details](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/SUPPORT.md#what-happens-with-your-issue)).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/issue-lifecycle-dark.png">
  <img src="images/en/issue-lifecycle-light.png" alt="Life of an issue: labels and a first AI analysis; missing information marks it needs-info, with a reminder on day 15 and closing on day 30, and an answer hands it to the maintainer or reopens it; a sure duplicate gets a notice and closes on day 3 unless someone comments or reacts with a thumbs down. A merged fix marks it fixed-in-next-release; the release closes it with a link, and if it's still broken, it goes back to the maintainer." width="640">
</picture>
