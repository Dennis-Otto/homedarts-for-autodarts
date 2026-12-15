### Bug fixes

- **A dartboard over Bluetooth counts each hit once,** also when it sends the hit twice: a hit in the bed of the last one within 0.3 seconds counts once, and so does a press of the button. In a tester's log, a Unicorn Smartboard sent every hit of one connection twice, and a dart set off both singles of its number, which entered two darts and could pass a visit to the player after next ([#909](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/909)).

### Changes

- **The Unicorn Smartboard is no longer experimental:** a real board passed every bed and its button. The other makes over Bluetooth stay experimental until a real board of theirs has passed.
