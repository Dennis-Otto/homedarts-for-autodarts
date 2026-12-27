### Bug fixes

- **Two scoreboards of the same board on one page come back as each of them was.** After the page was loaded again, neither of them filled the screen any more, or one went to idle mode that somebody had just tapped. Now each comes back on its own: the one that filled the screen fills it again, and one that is closed leaves nothing to the other.
- **The caller wakes up again beside a second scoreboard.** When a tablet had slept, the caller stayed silent until somebody tapped the screen, if another scoreboard had left the page before.
- **No page loads itself again while you type.** With one scoreboard in idle mode, a page took the cards of an update although somebody was using another scoreboard or card on it. Now it waits until all of them are in idle mode, or nobody has touched the page for five minutes.
- **A scoreboard in a hidden tab no longer takes the full page,** where nobody could see it.
- **A page that waits for Home Assistant asks once.** While Home Assistant didn't answer, a page that wanted to load itself again for new cards sent one more question every ten seconds, and all of them arrived at once.
