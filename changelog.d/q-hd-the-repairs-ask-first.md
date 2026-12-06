### Bug fixes

- **Repairs that ask first:** the repairs *A backup of … is available*, *Blueprint not updated* and the one of a board that blocks the takeover told you to ignore them to keep things as they are, but Home Assistant offers no Ignore for a repair that opens its own dialog, so the only way to put them away was to restore, replace or take over. Each now asks first: **Restore the backup** or **Keep the new start**, **Replace my file** or **Keep my file**, **Take the board over** or **Leave both**. The second option changes nothing and moves the notice to the ignored repairs, from which you can still change your mind. It works for the notices you already have, too ([#825](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/825)).

### Documentation

- **Autodarts Desktop on Windows:** a player reports that Autodarts Desktop 2.1.1 on Windows 11 with three cameras works with games, bots and statistics, so the supported devices list it as working ([#825](https://github.com/Dennis-Otto/homedarts-for-autodarts/issues/825)). The troubleshooting page now lists the three repairs above with both of their options.
