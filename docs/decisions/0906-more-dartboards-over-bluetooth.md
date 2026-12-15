---
description: "Why more dartboards with Bluetooth join the Granboard: one link for every make, a module for each, found by name, with the facts of unlicensed protocols."
---

# More dartboards over Bluetooth, through one link for every make

- Status: accepted
- Date: 2026-12-15

## Context

[Decision 0024](0024-granboard-over-home-assistant-bluetooth.md) connected a Granboard through Home Assistant's Bluetooth, as a dartboard without Autodarts. Owners of other boards with Bluetooth ask for theirs: the owner of a Unicorn Smartboard turns its frames into MQTT with an ESP32 of their own, so that an automation enters every dart ([#896](https://github.com/Dennis-Otto/homedarts-for-autodarts/discussions/896)).

Open projects describe the frames of four more makes: the Unicorn Smartboard ([kcapp/smartboard](https://github.com/kcapp/smartboard), [pydarts](https://github.com/sufio/pydarts)), the DARTSLIVE Home ([dartboard-connector](https://github.com/minimalcorp/dartboard-connector), [dartslive-scorer](https://github.com/drfletcher2k/dartslive-scorer)), the boards of the Smartness app ([online-dart](https://github.com/GittiMcHub/online-dart)) and those of the SDBplay app ([dartpunk](https://github.com/aassif/dartpunk), [smart-dartboard](https://github.com/gamma/smart-dartboard)). None of them gives a license to reuse its code: most have no license, and smart-dartboard reserves every right. Three makes use services that many other devices have too: the Nordic UART service of the DARTSLIVE Home, `fff0` of the Smartboard and the SDB boards, and `ffe0` of the serial module HM-10 in the Smartness boards. Nobody of the project owns one of these boards.

## Options

1. **A bridge at the board,** an ESP32 that sends every dart over MQTT, as in #896. It works without a release, but every owner needs hardware and firmware of their own.
2. **A module with a link of its own for each make,** beside `granboard.py`. Each link would repeat the connection, the retries, the warm-up and the diagnostics.
3. **One link for every make,** with a model for each: how Home Assistant knows the board, what starts its hits, which characteristic notifies them, and how a frame becomes a bed.

## Decision

Option 3. `custom_components/homedarts/bluetooth_boards/` holds a module for each make, with its `BoardModel` and its decoder, and `link.py` with `BluetoothBoardLink`, which took the place of `GranboardLink` and connects a board of any make as decision 0024 describes.

- **A make whose service is common is known by its name,** as `local_name` in the manifest, such as `joofunn Dartboard*` or `SDB-BT*`; the Granboard keeps its matcher of its own service. A device that fits no make ends its setup with *not_supported*.
- **The entry names the make:** `bluetooth_address` and `bluetooth_model` in its data, and the board ID of the make and the address, such as `smartboard_aabbccddee01`. A Granboard set up before keeps `granboard` in its data, its board ID and its *Granboard connection*; a new board of every make, a Granboard too, gets *Bluetooth connection*.
- **The facts of the protocols, in code of the project's own:** a module describes the frames of its make in its own words and names the projects that found them; it copies no code, table or text of them. The MIT license of the apps that the frames of the Granboard come from stays with `bluetooth_boards/granboard.py` alone, in the REUSE lines at its top; the annotation of its old path in `REUSE.toml`, a file of the blueprint, names no file any more.
- **A ring that turns:** the Unicorn Smartboard counts its numbers as if the 15 were beside its button. The number beside the button is an option of the entry, 15 unless the owner chooses another, asked in the setup and changed under **Configure**; the decoder turns every number by as many steps.
- **A frame of no dart,** such as the release of a button or a hit that a board of SDBplay sends twice within a second, is counted in the diagnostics as *ignored* and enters nothing.
- **Experimental for each make,** until a real board of it has passed every bed. The log names every frame with its make and bed, and the diagnostics keep the make and the last unknown frames.

## Consequences

- A further make is a module with its `BoardModel`, its matcher in the manifest and its tests; a test checks that the manifest has a matcher for every make.
- Boards whose frames no open project describes, such as the DARTSLIVE-200S, a Viper Vtooth or the boards of VDarts and DartsBeat, wait for an owner who records them; the documentation says how ([another board](../bluetooth.md#another-board)).
- What the projects leave open is an assumption until a real board shows it, above all the rings of the bull of the Unicorn Smartboard. The lights of the boards stay off.
