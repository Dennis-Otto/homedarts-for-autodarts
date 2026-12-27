### Bug fixes

- **The screen on the wall always comes back as it was.** The scoreboard could lose full screen and idle mode until somebody tapped it again: when Home Assistant took longer than ten seconds to give the dashboard after a restart, when you added or renamed a device or an area while the automatic dashboard was open, and after an update of Home Assistant itself. Now it fills the page again at once in all of these cases, on slow devices as well, and takes the whole screen with the next tap.
- **A screen no longer ends on the browser's error page.** A page that is about to load itself again for new cards first asks whether Home Assistant is still there, and otherwise waits.
