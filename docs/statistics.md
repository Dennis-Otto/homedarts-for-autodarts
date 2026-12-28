---
description: "Your 3-dart average, heatmaps of your darts, personal bests, doubles and player profiles with badges and weekly trends, kept in Home Assistant."
---

# Statistics and players

[← Documentation](README.md) · [Deutsch](statistics.de.md)

Every dart the board detects becomes a number in Home Assistant: your 3-dart average, where your darts land, your personal bests, your doubles, and for every named player a profile with badges, weekly trends and head-to-head records. It all stays in your home, survives restarts and fills Home Assistant's long-term statistics, so you see your progress over weeks and months.

<img src="images/en/dashboard-strategy.png" alt="The training view of the automatic dashboard: the training card with 3-dart average, heatmap, statistics, personal bests and recent visits, the doubles card, and the graphs of darts per day and the 3-dart average" width="760">

**On this page:** [Where to find what](#where-to-find-what) · [Training sessions](#training-sessions) · [Are you getting better?](#are-you-getting-better) · [Personal bests, streak and daily goal](#personal-bests-streak-and-daily-goal) · [Heatmap and dart positions](#heatmap-and-dart-positions) · [Where to aim](#where-to-aim) · [Progress over time](#progress-over-time) · [Doubles analysis](#doubles-analysis) · [Player profiles](#player-profiles) · [The evening](#the-evening) · [Rating](#rating) · [Achievements](#achievements) · [Trends and grouping](#trends-and-grouping) · [Leaderboard](#leaderboard) · [Players and persons](#players-and-persons) · [Weekly report](#weekly-report) · [Training calendar](#training-calendar) · [Export](#export) · [Backups](#backups) · [Your data](#your-data)

## Where to find what

| Where | What it shows |
| --- | --- |
| [Training card](cards.md#training-card) | Whether you [get better](#are-you-getting-better) and what to practise next; the running session: 3-dart average, heatmap of beds, numbers or dart positions for the session or any player, the aim map, statistics, personal bests, recent visits and past sessions |
| [Players card](cards.md#players-card) | Every named player's statistics and personal bests, badges, weekly trends and grouping, [who has won what this evening](#the-evening), head-to-head records, recent matches and the export |
| [Leaderboard card](cards.md#leaderboard-card) | The records of all players, for all time, the last four weeks or this week |
| [Doubles card](cards.md#doubles-card) | The hit rate of every double, for everybody or one player |
| *Training* and *Players* views of the [automatic dashboard](cards.md#automatic-dashboard) | The training card, the doubles card and graphs of darts per day, the 3-dart average, legs per day and the practice rates; the players card and the leaderboard |
| [Idle mode](scoreboard.md#between-games-idle-mode) of the scoreboard | The leaderboard, the personal bests of the board, today's darts and the last match |
| Home Assistant's calendar | Every session and match of the last year, in the [training calendar](#training-calendar) |
| Your phone | The [weekly report](#weekly-report) |
| [Sensors](entities.md) | Every value, for your own cards, graphs and automations |

## Training sessions

<picture>
  <source media="(prefers-color-scheme: light)" srcset="images/en/training-card-light.png">
  <img src="images/en/training-card.png" alt="Training card with 3-dart average, heatmap, statistics tiles, most hit beds, personal bests and recent visits" width="760">
</picture>

A training session counts the darts you throw, whatever you play: an online match, a practice game or just a few visits at the 20.

- **Start:** with *Start sessions automatically* on (the default), the first dart starts a session. You can also start one on purpose with *Start session* on the training card or the *Training session* switch.
- **End:** *End session* on the card, or automatically after the pause set in *Session idle timeout*. `0`, the default, keeps a session running until you end it. *New session* ends the running session and starts the next one.
- **What counts:** darts, points, 3-dart average, visits, the highest visit, 100+, 140+ and 180 visits, triples, doubles, bulls, misses and the hits of every bed. A visit counts as 100+, 140+ or 180 once its darts are pulled. Corrections of the board or on the scoreboard revise the totals, an [undone visit](games.md#corrections-and-darts-entered-by-hand) leaves them until it is booked again, and [darts entered by hand](games.md#corrections-and-darts-entered-by-hand) count like detected ones; the darts of the [bot](games.md#playing-against-the-bot), those at the bull in a [bull-off](games.md#bull-off) and darts that were in the board when Home Assistant started do not count.
- **History:** the last 20 sessions stay with their totals; the training card lists the last five. *Last session average* keeps the 3-dart average of every finished session, so its history is your progress from session to session.
- **Only your games in HomeDarts:** whoever also plays in the Autodarts app sets [*What counts*](entities.md#what-counts) to *Only games in HomeDarts*. Darts outside a game then count for nothing on this page.
- **Automations:** `session_started` and `session_ended` start the [training session routine](automations.md#training-session-routine), and the [training report](automations.md#training-report) sends your day.

[All training entities](entities.md#training-session) · [How the counting works](how-it-works.md#training-session)

## Are you getting better?

The 3-dart average of an evening can't tell: a hundred darts at doubles pull it down, however well they land. So the training card looks at four skills on their own, over the days on which you practised them, and answers two questions: does it get better, and what should you practise next?

<img src="images/en/training-form.png" alt="The section Are you getting better of the training card for Alex: hitting a number better; scoring, doubles and checkouts about the same. Below, a bar for each of the four skills on the scale of the 3-dart average, the doubles far behind the others, and Practise next: Doubles, with the doubles training and Bob's 27 behind the button Start" width="480">

| Skill | What counts |
| --- | --- |
| **Scoring** | The points of an X01 visit that starts above 170, where every dart goes for points, and of [99 at treble 20](games.md#99-at-treble-20) |
| **Hitting a number** | The darts that hit their number, in Around the Clock and the singles training |
| **Doubles** | The darts that hit the double they were thrown at, in every game |
| **Checkouts** | The finishes of the checkout training and the 121 checkout |

- **Better, worse or the same:** the newer half of your training days is compared with the older half, of the last 16 days with that skill. Four evenings a week give an answer after two weeks. Few darts say little, so a change that can be chance counts as *about the same*; all four skills together show one sooner.
- **One scale:** the bars show the 3-dart average of somebody who throws like that. Somebody who averages 50 hits 18 % of the darts at a double and makes 63 % of the finishes from 61 to 100 within three visits. The shortest bar holds you back most. [Where the scale comes from](how-it-works.md#the-form-of-a-player).
- **Practise next** names the weakest skill, or one that nothing is known about yet, and **Start** begins about a quarter of an hour of training for it: the plan [*Weak spot*](games.md#training-plans). The checkout training then takes the finishes that you miss most. In the automatic dashboard, the scoreboard opens with it.
- **Without looking for it:** the idle scoreboard offers the same training in place of the [plan of the day](games.md#training-plans). The training report and the weekly report end with what got better and what comes next, such as *Alex gets better: doubles. Practise next: checkouts.*
- **Ask Assist:** "Am I getting better?" and "What should I practise?", with the blueprint [Ask Assist about your darts](automations.md#ask-assist-about-your-darts).
- **Without a name, too:** whoever plays alone needs no player name. The card shows who practised alone last, or the player chosen with the switch above the heatmap.
- **In automations:** the sensor [*Practise next*](entities.md#practise-next) has all of it, for example for the [training reminder](automations.md#training-reminder). The event [`form_improved`](entities.md#board-events) comes at the end of a training session in which a skill got better, for each skill at most once in four weeks.

## Personal bests, streak and daily goal

Home Assistant keeps the best value of every record and fires `personal_best` when you beat one, for example for the [light show](automations.md#light-show):

| Record | From |
| --- | --- |
| Highest visit | A visit of up to three darts, by the points that its game counts: none in Cricket |
| Highest checkout | Won X01 legs with double out, also in a team match, for the player who checked out |
| Fewest darts for 101 to 1001 | Won X01 legs with double out, not in a team match, counted from the leg's own start score |
| Best Cricket marks per round | Won Cricket legs, not in a team match |
| Best session average | Finished sessions of at least 30 darts |
| Around the Clock, doubles training | The fewest darts of a finished game |
| Bob's 27, Catch 40, JDC Challenge, singles training, 99 at treble 20 | The highest score |
| Checkout training, 121 checkout | The highest score checked out |
| Longest streak | Days in a row with at least one dart |

- **Training streak:** the days in a row with at least one dart. Today does not break it; a whole day without darts does. The [training reminder](automations.md#training-reminder) blueprint reminds you in the evening of a day without darts.
- **Daily goal:** set *Daily goal* to the darts you want to throw every day. The training card shows a bar towards it, and `daily_goal_reached` fires once a day when you reach it; the training reminder reminds you while it is open.
- The first value of each record sets it quietly; equal values do not count as new bests.
- An [undone visit](games.md#corrections-and-darts-entered-by-hand) takes back the personal bests it set, so a misread 180 is no record once corrected; its darts are the current visit again and still count for the day, the streak and the daily goal. A dart counts for the day once: one that the next undo takes away for good leaves it, and so does one that the board takes back, such as a dart that fell out. The goal is announced once a day all the same, also when the dart that reached it has to be thrown again; only a higher goal that you set is announced anew.

[The records in detail](entities.md#personal-bests-streak-and-daily-goal) · [Which legs count for which record](how-it-works.md#records-and-statistics)

## Heatmap and dart positions

<img src="images/en/heatmap-modes.webp" alt="Animation: the heatmap of the training card switches from beds to numbers and the dart positions of the session, then to Alex's positions and beds" width="620">

The heatmap of the training card has four modes, which the switches above the board choose:

- **Beds:** every bed colored by how often you hit it, from a dark blue violet (rarely) to a light yellow (most often), which also reads for color-blind players and in gray. Hover a bed for its count and share.
- **Numbers:** the singles, doubles and triples of every number summed up, which shows at a glance whether you drift towards the 5 or the 1.
- **Positions:** where the darts really landed, from the positions the board reports: a smoothed density with the newest 300 darts as dots, and below the board the [grouping](#trends-and-grouping) at up to three beds you aimed at. For the session, the darts of the current visit appear the moment they land, as blue pins; when you pull them, they join the logged darts. A dart that misses the board, number ring included, is not drawn.
- **Aim:** where you score the most points per dart with your own spread, see [Where to aim](#where-to-aim).

<img src="images/en/training-live-positions.png" alt="The dart positions of the session: a density around the 20 and the bull, with the three darts of the current visit, T20, S5 and the bullseye, as blue pins" width="620">

The second switch chooses whose darts it shows: the running session, or a named player with all their hits and the positions of their last 1000 darts. The most hit beds follow the choice.

<img src="images/en/training-positions.png" alt="The heatmap in positions mode with Alex's darts: a density around the triple 20, the doubles 16 and 8 and the bull, and the grouping at each of them below" width="620">

```yaml
type: custom:homedarts-training-card
mode: positions
player: Alex
```

## Where to aim

The treble 20 scores the most only for a player whose darts land close together. The wider your darts spread, the more a miss costs next to the 20, where the 1 and the 5 lie, and the better a spot does where the beds around it are worth more: the treble 19 with the 7 and the 16 next to it, and for a wide spread a spot left of the bull. Tibshirani, Price and Taylor worked this out in *A statistician plays darts* (Journal of the Royal Statistical Society, Series A 174, 2011); the aim map does it with your own darts.

<img src="images/en/training-aim.png" alt="The aim map of Alex: the board colored from blue violet to yellow by the points per dart at each aim point, lightest around the treble 19, with a ring at the best aim; below it the best aim, T19 with 18.3 points per dart, against the treble 20 with 17.3 and the bull with 15.7, and the spread it comes from" width="620">

- **From your darts:** the map needs 30 darts that you aimed at a treble, among your last 1000 logged darts. In X01, every dart of a scoring visit aims at the treble 20; checkout routes and setups aim at other trebles too. Until then, the card says how many darts are missing.
- **The map:** every spot of the board colored by the points per dart you would score aiming there, from 60 % of the best (blue violet) to the best (yellow). A ring marks the best aim.
- **Below the board:** the best aim with its points per dart, the points per dart of the treble 20, the treble 19 and the bull with how many fewer they score, and the spread the map comes from: across, up and down, and where your darts land on average.
- **For the session or a player,** as the second switch chooses.

| Spread (standard deviation) | Best aim with a round spread |
| --- | --- |
| up to about 16 mm | the treble 20 |
| about 17 to 34 mm | the treble 19, from about 30 mm also the treble 7 or the 7 next to it |
| about 35 to 50 mm | the singles of the 7 and the 16, left of and below the bull |
| from about 55 mm | the singles left of the bull, level with it, or the bull itself: the wider the spread, the closer to the bull |

A spread up and down keeps the 20 longer than one to the sides, and darts that land low on average are best aimed that much higher. [How the aim map is computed](how-it-works.md#aim-map).

```yaml
type: custom:homedarts-training-card
mode: aim
player: Alex
```

The player profile has the best aim as `best_aim`, such as `T19`, and its points per dart as `expected_ppd`, for automations and Assist. Alex's best aim, in a template:

```jinja
{{ state_attr('sensor.autodarts_board_player_profiles', 'players')
   | selectattr('name', 'eq', 'Alex') | map(attribute='best_aim') | first }}
```

## Progress over time

Home Assistant keeps long-term statistics of the totals and averages, hour by hour and for as long as you use the integration. The *Training* view of the automatic dashboard draws them:

<img src="images/en/dashboard-trends.png" alt="The graphs of the training view: goals and personal bests, darts per day over four weeks, the 3-dart average of the last seven days, practice legs per day, and the first 9 average, checkout rate and doubles rate of the practice game" width="760">

- **Darts per day** and **practice legs per day** for the last 30 days;
- the **3-dart average** of the last seven days;
- the **first 9 average and checkout rate** of the last 10 X01 legs, and the **doubles rate** of the same legs together with the last 10 results of the doubles training and Bob's 27.

Build your own graphs with Home Assistant's statistics graph card. The 3-dart average of your sessions, week by week, over three months:

```yaml
type: statistics-graph
title: 3-dart average per week
entities:
  - sensor.autodarts_board_last_session_average
stat_types: [mean]
period: week
days_to_show: 90
chart_type: line
```

The entity IDs depend on the name of your board; you find yours on the device page. Home Assistant compiles long-term statistics once an hour, so a new day appears in the graphs after the next full hour.

## Doubles analysis

<img src="images/en/doubles-card.png" alt="Doubles card: the double ring colored by hit rate from blue violet to yellow, and a list of the doubles with hits, darts and hit rate, the best first" width="760">

Home Assistant counts every double you hit, in any game or in training without one, whatever the dart was aimed at. For the hit rate it also counts every dart thrown at a double and whether it hit: in X01 with double out whenever one double could finish the score, in the doubles training, in Bob's 27, in the checkout training, the 121 checkout and Catch 40 in the same way as in X01, and in the doubles part of the JDC Challenge. The [doubles card](cards.md#doubles-card) shows every double you hit on the board, how often you hit it and, where darts were aimed at it, its hit rate, for everybody or, with `player`, for one named player. A dart in D20 while aiming at the treble 20 counts as a hit of D20, but not for the rate of D20. *Favorite double* names your best double with at least 10 darts.

With *Practice personal checkout routes* on, the checkout route prefers the strongest doubles of the player at the board: a route with the same number of darts to a double with a better hit rate wins, as long as it needs no double to set up. A double counts as strong from 10 darts thrown at it and a hit rate at least as high as the player's rate on all doubles; a double never hit is never preferred. [How the route is chosen](how-it-works.md#practice-game).

## Player profiles

<img src="images/en/players-card.png" alt="Players card with the profiles of Alex, Sam and Kim with their pictures, their averages and personal bests, the head-to-head records of the players, and the recent matches" width="760">

Every named player of a practice game gets a profile with lifetime numbers: legs and matches played and won, 3-dart average, first 9 average, checkout rate, marks per round, the highest visit and checkout, the best marks per round and the fewest darts for every start score. The [players card](cards.md#players-card) shows them with the head-to-head records of every pair of opponents and the recent matches.

- **Names:** a name is the same player whatever the upper and lower case; players without a name count for nobody. Give your regular players names, on the [new game screen](scoreboard.md#choose-the-next-game) or in *Practice player N*. Every player in the game needs a name of their own: *Practice player N* refuses a name that another player in the game has, in any case, so a player never plays against themselves. A player slot outside the game, beyond *Practice players* or on the bot's seat, gives such a name up.
- **What counts:** every leg of X01, the Cricket games and the party games. X01 legs add the averages and the checkout rate, Cricket legs the marks per round. In a [team match](games.md#teams), both partners win the leg and the match; the checkout counts for the partner who threw it, and a team leg sets no fewest darts and no best marks per round.
- **Match history:** the last 50 matches of several players, with every player's legs, sets and average, and the numbers of the [match summary](games.md#match-summary), such as the checkout rate, the 180s and the best leg. Tap a match under *Recent matches* of the [players card](cards.md#players-card) to open its summary again. Matches stored before version 2.4 kept no summary and stay plain rows.
- **Tournaments** count like every match: their legs, matches and head-to-head records go into the profiles. A [draw](games.md#best-of-and-draws) counts as a match played for both players and won by neither, leaves the head-to-head records as they are, and the history lists it as a draw. [Tournaments](games.md#tournaments).
- **A typo in a name?** Rename the profile in its menu on the [players card](cards.md#players-card), or with [`homedarts.rename_player`](entities.md#rename-or-merge-players-homedartsrename_player): the statistics, badges, records, the match history and the link to a person keep the new name. **One player under two names,** such as *Sam* and *Sammy*? Rename one to the other, or choose *Merge into …*, and the two become one profile, as if one name had thrown every dart. [`homedarts.delete_player`](entities.md#delete-a-player-profile-homedartsdelete_player) removes a profile with its progress and badges; the match history keeps the name.

## The evening

The [players card](cards.md#players-card) says under *The evening so far* who has won what tonight and who leads: for everybody, also for guests without a name, the matches and legs over all games of the board, and the highest visit. It needs no setting up.

<img src="images/en/players-evening.png" alt="The evening so far on the players card: Lea and Alex lead with two matches each and a highest visit of 101, then Kim, Max and Sam; below them how many matches and legs were played, and the button New evening" width="760">

- **It begins with the first dart of a game** and goes on over every game, also after a restart of Home Assistant. After six hours without a dart, the next visit begins another evening. Until then, the last one stays to look at, also the next morning with its darts still in the board. A single dart that is pulled at once begins none, as it can be a hand at the board.
- **Who leads:** whoever has won the most matches, and of those the most legs. Only what somebody wins against somebody counts, so nobody leads by warming up alone. The table shows from two players on.
- **The highest visit** is that of X01, as in the profile, and of the training *99 at treble 20*. The host's [prize for the highest visit](scoreboard.md#the-prize-giving) also counts Count-Up, Gotcha, Halve-It, Bermuda and Shanghai, each with the points that a visit brings there. Marks, runs, strokes, hits and lives are no points, so the other games have none to compare.
- **A mistake counts once:** what you correct or undo is corrected in the evening as well.
- **Start anew:** *New evening*, tapped twice, forgets the evening, as [`homedarts.new_evening`](entities.md#begin-a-new-evening-homedartsnew_evening) does. Darts that are still in the board belong to neither. The game goes on, and all other statistics stay; only the visit before can't be undone any more.
- **It stays at home,** in Home Assistant with the game, and nothing of it goes into the history. *Delete* in the menu of a player takes the player out of the evening too.

[Skins](skins.md#a-scene) can build on it, such as for a finale with the surprises of the evening, and so can [templates](entities.md#the-evening-so-far).

## Rating

The records say who threw the highest; the rating says who beats whom. Every named player has one, an [Elo rating](https://en.wikipedia.org/wiki/Elo_rating_system): it starts at 1000, and a win against a stronger player brings more than a win against a weaker one. The [players card](cards.md#players-card) shows it, and the [leaderboard card](cards.md#leaderboard-card) ranks it.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/rating-dark.png">
  <img src="images/en/rating-light.png" alt="Which matches move the rating: a finished match of X01 or a Cricket game moves it when every seat has a named player, so without the bot or a guest, and all of them start from the same score, so without a handicap. Other matches leave the rating alone. A match that counts takes from the losers what it gives the winners, and undoing the deciding visit takes it back." width="560">
</picture>

- **What counts:** a finished match of X01 or a Cricket game between named players, all from the same start score, also in a tournament. The bot and a guest have no rating, and a [handicap](games.md#start-scores-handicap) evens out what a win says about strength, so such a match leaves the ratings as they are. A player's rating shows from their first match that counts.
- **How far it moves:** by 40 points times the surprise of the result for a player's first 10 matches that count, by 24 up to 30, and by 16 after that. Two new players of the same rating exchange 20 points. All of it comes from the ratings before the match, so the seats change nothing.
- **Teams and more players:** every winner beats every loser, and together these results weigh as one, as in the [head-to-head records](#player-profiles). Partners split what their team wins or loses, and in a match of three, the two losers share what the winner gains.
- **A draw** of a [tournament match](games.md#best-of-and-draws) scores half a win: two players of the same rating keep theirs, and otherwise the weaker one gains what the stronger one loses.
- **Undoing the deciding visit** takes the change back; the match counts once when its visit ends again.
- **In automations:** `match_won` and `match_drawn` carry `rating_changes` with the `name`, the new `rating` and the `change` of every player, an empty list for a match that doesn't count. The ratings have one decimal, which the cards round. *Player profiles* has `rating` and `rated_matches` for every player.
- **Renamed, merged, restored:** a rating stays with its player through a new name. Two profiles of one player, merged or from a [backup](#backups), weigh their ratings by the matches that moved them.

## Achievements

<img src="images/en/players-badges.png" alt="Badges of a player on the players card: earned tiers in bronze, silver and gold, each with the next goal, the progress towards it and a progress bar" width="620">

Named players unlock achievements in tiers of bronze, silver, gold and, for the streak, platinum: from the first 180 to a hundred, from a ton-plus checkout to 170, a leg in 18, 15 or 12 darts, a nine-darter, a hat trick, every double hit once, nine marks in Cricket, a Shanghai, the best Around the Clock and Bob's 27, days in a row, darts thrown and finished training plans. The players card shows every badge with the next goal and the progress towards it.

- Each new tier fires `achievement_unlocked`, for a [notification](automations.md#celebrate-an-achievement) or the [light show](automations.md#light-show). Nothing plays or speaks unless an automation does.
- What the profiles already prove, such as legs won before version 1.6 brought the achievements, unlocks quietly.
- The *Unlock achievements* switch turns them off; progress keeps counting and unlocks quietly when you turn them on again.

[Every achievement and its tiers](entities.md#achievements)

## Trends and grouping

<img src="images/en/players-trends.png" alt="Trends of Alex, Sam and Kim with the 3-dart average, first 9, checkout rate, doubles rate and darts per week, and the grouping of each player at the triple 20, the bull and the double 8" width="620">

- **Weekly trends:** for every player who practiced in the weeks shown, the 3-dart average, first 9, checkout rate, doubles rate and darts of up to 12 weeks, as a line with an arrow that compares the newer half of the weeks with the older half: ↗ better, ↘ worse, → about the same. The arrow of the darts compares the darts per week of the complete weeks, a week without practice with none, so the current week, which has only begun, never pulls it down.
- **Grouping:** where a player's darts land around the beds they aimed at most, in millimeters. The offset tells the accuracy, for example *6 mm left of center*; the grouping the precision, the radius that holds half of the darts, for example *grouping 38 mm*; and the trend whether the newer darts group tighter. [How the grouping is measured](how-it-works.md#grouping).

The weekly sums are in the `trend` attribute of *Player profiles*, so you can build graphs of your own. [Player progress](entities.md#player-progress).

## Leaderboard

<img src="images/en/leaderboard-card.png" alt="Leaderboard card with the period switch and the records highest rating, best average, highest checkout, most 180s, fewest darts in 501, best Cricket MPR, longest streak, most badges and most darts, each with the leader and two more places" width="760">

The [leaderboard card](cards.md#leaderboard-card) ranks the records of all named players: highest [rating](#rating), best average, highest checkout, most 180s, fewest darts in 501, best Cricket MPR, longest streak, most badges and most darts. The switch at the top chooses all time, the last four weeks or this week, so a new player can top this week's board; the rating and the longest streak count for all time only. The scoreboard's [idle mode](scoreboard.md#between-games-idle-mode) shows a leaderboard between games, too.

## Players and persons

Link a player to a person of Home Assistant, and the [scoreboard](scoreboard.md), the players card and the new game screen show the person's picture. The new game screen lists the players who are at home first. A [photo of the player](scoreboard.md#a-photo-of-a-player) comes before that picture, and needs no person.

```yaml
action: homedarts.link_player
data:
  player: Alex
  person: person.alex
```

A person is one player: linking the person to another player moves the link. [`homedarts.unlink_player`](entities.md#unlink-a-player-homedartsunlink_player) removes it; the statistics stay. The integration keeps only the entity ID of the person; the picture and whether the person is home come from Home Assistant.

## Weekly report

<img src="images/en/weekly-report-notification.png" alt="The notification Your darts week in Home Assistant with the darts, sessions, 3-dart average, best visit and streak of the week" width="468">

When the week ends, by default on Monday at midnight, `weekly_report` sums it up: darts, training time, sessions, the 3-dart average and its change since the week before, the best visit, 180s, the checkout rate, the streak, the days that reached the daily goal, the new personal bests, and [what got better](#are-you-getting-better). The [weekly report blueprint](automations.md#weekly-report-on-your-phone) sends it to your phone. *Weekly report day* and *Weekly report time* move the end of the week; the *Weekly report* sensor shows the running week.

[All values of the report](entities.md#weekly-report) · [How the week is counted](how-it-works.md#weekly-report)

## Training calendar

<img src="images/en/training-calendar.png" alt="Home Assistant's calendar with a week of training sessions and practice matches of Alex, Sam and Kim" width="760">

The **Training calendar** shows your finished sessions and practice matches of every game of the last 365 days, party games of up to eight players included, in Home Assistant's calendar, for example *Training · 312 Darts · Ø 54.2* or *501 · Alex 3:2 Sam*, in German *Training · 312 Darts · Ø 54,2*. Open **Calendar** in the sidebar, or ask it in an automation with `calendar.get_events`, for example to [count the sessions of a month](automations.md#count-the-training-sessions-of-the-month).

## Export

Take your data to a spreadsheet, a backup or your own analysis:

- **On the players card:** turn on `export` and tap *Export*. The browser downloads the sessions, matches and profiles, as a ZIP of CSV tables or as JSON.
- **In an automation:** the action [`homedarts.export`](entities.md#export-training-data-homedartsexport) writes the file and returns where it is. It is an action for administrators; automations run it, too.

```yaml
action: homedarts.export
data:
  format: csv
  what: sessions
response_variable: export
```

Excel in German, French, Spanish or Dutch puts such a file into one column: use `format: csv_semicolon`, which it opens in columns, with its numbers and dates.

Exports contain player names. By default they go to `homedarts/exports` in the media folder, which needs a login; only administrators download them. A folder of your own must be one where Home Assistant allows writing (`www`, a media folder or a folder listed in `allowlist_external_dirs`) and must not be hidden. At most 20 exports are written in an hour. Files in `www` are served at `/local/` without a login to anyone who can reach Home Assistant and knows the file name, so delete exports there that you no longer need.

## Backups

A board keeps its numbers when it is deleted: before Home Assistant deletes its stores, HomeDarts writes a backup of everything the board stored, with the training, the games, the player profiles with their progress and badges, the personal bests, the weekly report and the calendar. Add the board again, and a repair offers to bring it all back.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/board-backup-dark.png">
  <img src="images/en/board-backup-light.png" alt="How a board keeps its data when it is deleted: Before a deleted board loses its stores, HomeDarts writes a backup to homedarts/backups in the media folder, the newest five per board; homedarts.backup writes one on request. A board added again with the same board ID offers the newest backup with a repair. homedarts.restore with replace brings the stores back as they were; with merge, the players of another board with their numbers, badges and calendar join this board, and the same backup merged twice changes nothing" width="620">
</picture>

- **Where:** in `homedarts/backups/<board ID>` of the media folder, `/media/homedarts/backups/…` on Home Assistant OS, which needs a login like the exports. The newest five backups of every board stay, and an older one that you restore is not pushed out by the backup written first. Backups contain player names.
- **On request:** [`homedarts.backup`](entities.md#back-up-a-board-homedartsbackup) writes a backup, for example before you try something out, and returns its path and a download link.
- **Back again:** a board added again with the same board ID and nothing stored yet shows the repair *A backup of … is available*, which asks first. Choose **Restore the backup** and confirm, and the board reloads with its newest backup that holds player data. Choose **Keep the new start** to start anew: the board keeps what it stored since, the backup stays in the media folder, and the notice moves to the ignored repairs, from which you can still restore it later. A [dartboard without Autodarts](installation.md#4-a-dartboard-without-autodarts) gets a new board ID with every setup, so one added again without a backup of its own shows *A backup of … is available for …* with the newest backup that holds player data of a deleted dartboard without Autodarts, named after that board; once it is restored, the backups of the deleted board become those of the new one. [`homedarts.restore`](entities.md#restore-a-backup-homedartsrestore) restores any backup, also in an automation or a script.
- **Two boards, one player:** every board keeps statistics of its own. `homedarts.restore` with `mode: merge` adds the players of a backup of another board to this board. A name in any upper and lower case is the same player, whose darts, legs, matches, checkouts, doubles, weekly trends and badges add up, with the better personal bests of both. The sessions and matches of the other board's calendar join this board's. What belongs to this board alone stays, such as the game in progress and its settings, and a backup merged once changes nothing the second time. The players of a board merge once per source board, so no dart counts twice. Before a restore writes, the board backs up what it holds.

## Your data

- **Local only.** Sessions, games and tournaments, personal bests, profiles with their progress, badges and dart positions, the weekly report and the calendar are stored in Home Assistant's `.storage` folder and never leave your home. [What is stored where](how-it-works.md#stored-data).
- **Diagnostics** redact player names and board details, so you can attach them to a bug report.
- **Start over:** *New session* starts a new training session; [`homedarts.delete_player`](entities.md#delete-a-player-profile-homedartsdelete_player) forgets one player. Deleting the board in **Settings → Devices & services** deletes its stored data, after a [backup](#backups) of it.
