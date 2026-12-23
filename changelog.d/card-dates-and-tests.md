### Bug fixes

- **A card that did not load says so:** when the browser could not load the cards, such as over Wi-Fi that dropped out for a moment, the dashboard showed a blank space, on an iPhone until the page was loaded again. A message is there now, and a tap on it loads the page again.
- **Old dates have their year:** a match, a badge or a training session of more than half a year ago shows its day with the year, such as *09/26/2025*, instead of a day and a time that read like this year's.
- **An answer reaches the dialog that asked for it:** renaming, merging or deleting a profile on the players card, a dialog closed before Home Assistant had answered closed the next one with its late answer, or showed its reason there.
- **A very long time before idle mode is a long time:** with `idle_after` set to 25 days or more, idle mode came at once after every tap instead of staying away.
