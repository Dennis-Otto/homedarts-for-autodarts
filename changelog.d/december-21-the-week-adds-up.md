### Bug fixes

- **The training week adds up.** Random weeks with sessions, plans and days without Home Assistant went against a referee, over the turn of the year and the change of the clocks. When Home Assistant was off while the week ended, the weekly report said that your training streak was 0; it now has the streak that you had when the week ended.
- **A training game sets its best once its darts are pulled.** When the board read the last bull of *Around the Clock* or the doubles wrongly, the game was over for a moment, and its number of darts stayed as your personal best although you put it right. It now counts with the visit, as a won leg does, and an undone visit takes it back.
- **The end of a training game is told once.** *Around the Clock* and the doubles sent `drill_finished` with the last dart and again once the darts were pulled, so an automation that listens to it ran twice.
- **A new day begins in every country.** Where the clocks go forward at midnight, such as in Chile or Egypt, *Darts today* showed the number of the day before until the first dart.
- **One session, one average.** The calendar and the sensor of the same session could differ by a hundredth.
- **A new name in the middle of a training plan** keeps that you play this game for the first time.
