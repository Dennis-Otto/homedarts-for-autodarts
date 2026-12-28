### Bug fixes

- **The monthly limit of a voice also holds after a wrong clock.** If the clock of Home Assistant was weeks ahead for a while and ElevenLabs didn't say just then when your month ends, HomeDarts began a new month, and went on with it once the clock was right again. So up to one more limit could be used in the same month. Now it goes on with the month that hasn't ended yet.
