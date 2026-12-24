---
description: "Party fun on the darts scoreboard: small surprises for three doubles, 26 once more or the best visit so far, how often they come and how to stop the teasing."
---

# Party fun: small surprises for everybody

[← Documentation](README.md) · [Deutsch](tricks.de.md)

Most people never throw a 180. But everybody throws 26, hits three doubles by accident or puts all three darts beside the board, and that is what an evening laughs about. So the [scoreboard](scoreboard.md) looks at every visit for something special in it, and every now and then a small picture jumps in, with a title that makes people smile. We call them tricks.

<img src="images/en/tricks-evening.svg" alt="The stickers for the match of a player: Curtain up, Flying high, Like clockwork, Up from the ashes, Beep beep! Overtaking, Turbo tortoise and more, each a round badge with a small scene and its title on a ribbon" width="760">

You need to do nothing for it: it works in every game, on phone, tablet and TV, for a beginner as often as for a strong player.

**On this page:** [What you see](#what-you-see) · [How often](#how-often) · [Teasing](#teasing) · [Your own dart](#your-own-dart) · [The tricks](#the-tricks) · [There are more](#there-are-more) · [Your own film](#your-own-film) · [The light joins in](#the-light-joins-in) · [How often, measured](#how-often-measured)

## What you see

- **A sticker** with a small scene bursts into the middle of the scoreboard, large and over everything. After a second and a half, it flies into the largest gap beside the scores, the chalkboard and the scorecard, and it is gone before three seconds are over. The next dart ends it at once.
- **Nobody has to wait for it.** Where somebody can throw already, such as after a bust with the first dart, it begins small in the gap, and it makes room when the next player is up. A tap ends it as well and does what it was meant for: a button works with the first tap, wherever the sticker is. While you enter darts with the keypad, the keys stay free.
- **At most one for a visit,** and only after its last dart. A greater moment comes without one: a leg, 140 or more, or a player who is knocked out.
- **One in twenty comes in gold,** as large as the scoreboard and with stars around it. Lucky you.
- **Some gags grow** with the evening: the second 26 is no longer the same breakfast as the first, whoever throws it, and more darts in the wall mean more plasters. Each of them is larger than the one before. An evening goes on over the matches and ends after six hours without a dart.
- **With the sound on,** each has a tune of a second. The loudspeaker for it appears beside the title of the scoreboard with the first trick; with the caller, *Caller* is the button for both.
- **Where a device asks for less motion,** the sticker stands still, and leaves the scores just as early.
- **Over a stream** there is none, unless you set `tricks` for the overlay itself. Then it comes in the layout *full* alone, and nothing goes dark over the video.

A [skin](skins.md) can have pictures of its own for the tricks. Where it has none, the sticker shows, but never in place of what the skin has for the points.

## How often

A surprise that comes every time is none. So chance decides, and the longer a player had none, the surer comes the next one. A rare trick, such as three doubles, always comes the first time in a match. Nobody gets the same one twice in a row in a match. All screens of a board show the same. The [bot](games.md) gets none, but you can answer its points or copy them.

*Party fun* in the section *Big moments* of the scoreboard card, or of the [automatic dashboard](cards.md#automatic-dashboard), says how much of it you want:

| Setting | Option | How often |
| --- | --- | --- |
| *Party* | `tricks: party` | About every fourth visit |
| *Normal* | `tricks: normal` | About every eighth visit; this is the default |
| *Rare* | `tricks: rare` | Only for rare darts |
| *Off* | `tricks: "off"` | Never |

```yaml
type: custom:homedarts-scoreboard-card
tricks: party
teasing: true
```

*Celebrate with: Nothing* switches the tricks off as well, and with *Glow and confetti* the sticker is small from the start. *Which moments* takes away one kind of them: [cheers and jokes](films.md#settings) belong to the small surprises, what teases to what goes wrong.

## Teasing

Some tricks wink at darts that went wrong. The joke is on the darts, the wall and the board, never on the person: nobody is laughed at, and nothing says *fail*.

- **Never two in a row** for the same player, whichever setting you chose.
- **More cheers than teasing:** whoever was teased is cheered before the next one that teases, over the whole evening.
- **No cheer for what went wrong:** three doubles in a bust are no reason to celebrate, and neither is a halved score.
- **After three weak visits in a row** comes something kind, and nothing teases until it goes better.
- **Don't want any?** Switch off *Also tease about darts that went wrong* (`teasing: false`), for children for example. Everything else stays.

## Your own dart

Every player has a little dart, the hero of these pictures: when you throw something special, yours jumps in. Dress it with a tap on the small dart beside your name, on the [players card](cards.md#players-card) or on the [new game screen](cards.md#new-game-screen): eight colors, eight faces and eight hats, or the dice for a surprise. Whoever may play on the board may do that, not only administrators, and it holds on every board of your home that knows you.

<img src="images/en/dress-dart.png" alt="The editor of a dart on a tablet: Alex's dart, large, with a color, a face and a hat, beside it three rows of round choices, and below them the same dart hot, with a plaster, asleep and with a cape" width="760">

- **You need to do nothing.** What you don't choose, your name decides, the same on every screen: a hat of your own leaves the color as it was. Two players of a game who never chose never have the same color.
- **It lives along:** hot after three good visits in a row, with a plaster after a bust until your next visit that counts, and sleepy between eleven at night and five in the morning, until a visit of 100 wakes it, or a good one in a game without points. A good visit is as good as your average in this match at least.
- **The first 180 brings a cape,** for good, also where you threw it long ago.
- **A guest without a name** has a dart for the evening, keeps it when the seats change, and takes it along with a name.
- **The bot** has a robot, which nobody else can wear.

On a phone, the dart stays in sight while you scroll through the choices:

<img src="images/en/dress-dart-phone.png" alt="The editor of a dart on a phone: the dart at the top, the choices below it" width="300">

## The tricks

55 tricks stand here. The name in the last column is for films, automations and skins.

### Darts that anybody throws

<img src="images/en/tricks-everybody.svg" alt="The stickers for darts that anybody throws: Flying doubles, Tandem time, Triple alarm, The Roaring Twenties, It’s triplets, Knock, knock, knock and more, each a round badge with a small scene and its title on a ribbon" width="760">

| Title | When it comes | Name |
| --- | --- | --- |
| Flying doubles! | Three doubles | `three_doubles` |
| Tandem time! | Two doubles | `two_doubles` |
| Triple alarm! | Three triples | `three_triples` |
| The Roaring Twenties! | Three darts in the 20, in any ring | `three_twenties` |
| It’s triplets! | Three times the same number, in different rings | `three_of_a_kind` |
| Knock, knock, knock! | Three times the very same bed | `same_bed` |
| Shanghai dragon! | A single, a double and a triple of one number | `shanghai_hand` |
| Group hug! | Three darts within two centimetres, on a board with cameras | `tight_group` |
| Lovely neighbours! | Three numbers side by side on the board, such as 1, 20 and 5 | `neighbours` |
| Globetrotters! | Three numbers far apart on the board | `world_tour` |
| What a straight! | Three numbers in a row, such as 4, 5 and 6 | `straight` |
| Twice the bull! | Two bulls or more | `both_bulls` |
| Hot, hot, hot! | All three darts in red beds | `all_red` |
| Green all the way! | All three darts in green beds | `all_green` |
| A splash of colour! | Three beds of three colors | `checkerboard` |
| Dart sandwich! | The first and the last dart in the same bed, another one between them | `sandwich` |
| Onwards and upwards! | Each dart scores more than the one before | `upstairs` |
| Wheeee! | Each dart scores less than the one before | `slide` |
| Dart to the rescue! | Two darts for next to nothing, and then one for 25 or more | `rescue` |
| Cheers to that! | 11, 22, 33 and so on, scored or left | `repdigit` |
| Right on the money! | Exactly 100 | `ton` |
| Echo … echo … echo | The same score as in your visit before | `echo` |
| Copycat! | The same score as the player before you | `copycat` |
| Right back at you! | An answer that beats 80 or more of the player before you | `counter` |
| Perfect landing! | Leaves exactly 40, 32, 16 or 8 | `landing` |

What is about points comes in the games that are played for them, X01, Count-Up and Gotcha, and only where every point counts.

### Your match

| Title | When it comes | Name |
| --- | --- | --- |
| Curtain up! | The first double, triple or bull of the match, after three visits without one | `premiere` |
| Flying high! | Your best visit of the match, by far, in every game that counts points, runs, marks or strokes | `best_so_far` |
| Like clockwork! | Three visits in a row within five points | `steady` |
| Up from the ashes! | Far more than usual right after a visit below 10, or after two visits for nothing | `phoenix` |
| Beep beep! Overtaking! | The lead, after three visits behind | `overtake` |
| Turbo tortoise! | The lead, after 100 points behind | `comeback` |
| Still burning bright! | Every hundredth dart of a match | `long_night` |
| Chin up! | The third weak visit in a row: something kind, and nothing that teases until it goes better. Darts at a double never make a visit weak | `cheer_up` |

### Darts that went wrong

<img src="images/en/tricks-wrong.svg" alt="The stickers for darts that went wrong: A breath of fresh air, Breakfast is ready, Slow and steady, Left with a neighbour, Pfffffft, Hello, goodbye and more, each a round badge with a small scene and its title on a ribbon" width="760">

| Title | When it comes | Name |
| --- | --- | --- |
| A breath of fresh air! | Three darts beside the board, or a visit that is passed | `three_misses` |
| Breakfast is ready! | 26 with 20, 5 and 1 | `breakfast` |
| Slow and steady! | 5 points or less, but not 0 | `lonely_one` |
| Left with a neighbour! | Two darts in the numbers beside the one that you aimed at, and none in it | `wrong_door` |
| Pfffffft … | 20 or less right after 80 or more | `crash` |
| Hello, goodbye! | A bust with the first dart | `first_dart_bust` |
| Overflowing again! | The second bust in a row | `serial_bust` |
| Last stop: number one! | A bust because 1 is left | `on_one` |
| Tiptoed away! | Three darts at the double, and none in it | `double_trouble` |
| By a whisker! | A dart less than three millimetres beside its double, on a board with cameras | `wire` |
| Wrong room! | Leaves 169, 168, 166, 165, 163, 162 or 159, which nobody can finish in one visit | `bogey` |

### One game each

<img src="images/en/tricks-games.svg" alt="The stickers that one game has for itself: White horse, Sorry, we’re closed, Hole in one, Off to the beach, Out of the park, Half a pizza left and more, each a round badge with a small scene and its title on a ribbon" width="760">

| Title | When it comes | Name |
| --- | --- | --- |
| White horse! | Cricket: three triples of three numbers that count | `white_horse` |
| Sorry, we’re closed! | Cricket: three darts in numbers that count for nothing any more | `closed_shop` |
| Hole in one! | Golf: the double | `hole_in_one` |
| Off to the beach! | Golf: five strokes | `bunker` |
| Out of the park! | Baseball: four runs or more | `home_run` |
| Half a pizza left! | Halve-It and Bermuda: the score is halved | `diet` |
| Revenge is sweet! | Killer: a life of the player who took your last one | `revenge` |
| Own goal, oops! | Killer: your own double | `own_goal` |
| Nine lives! | Killer: your last life is still there after another round | `nine_lives` |
| Back to square one! | Gotcha: somebody is sent back shortly before the end | `back_to_start` |
| Seven-league boots! | Round the World: three targets with one visit | `seven_leagues` |

## There are more

6 more tricks stand nowhere. Find them.

## Your own film

A [film of your own](films.md) comes before the sticker. Name it after the trick, such as `breakfast.mp4` for 26 or `three_doubles.mp4`; `trick.mp4` plays for each one that has no film of its own. A film for the points, such as `26.mp4`, plays every time these points are thrown, and the sticker stays away then.

## The light joins in

Every trick is a [board event](entities.md#board-events) as well, `trick`, so an automation can do something with it. [Light in the color of the mood](automations.md#light-in-the-color-of-the-mood) shows how.

## How often, measured

We didn't guess the numbers above: the [bot](games.md) of HomeDarts played 200 legs of 501 with double out against itself at each of three levels.

| Average of the player | Visits in a leg | *Party* | *Normal* | *Rare* | Cheers | Jokes | Teasing | Comfort |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 25, a beginner | 35 | every 4.3 visits | every 8.0 | every 29 | 30 % | 49 % | 19 % | 2 % |
| 50, in a club | 18 | every 3.7 visits | every 7.2 | every 35 | 40 % | 46 % | 15 % | 0 % |
| 85, a strong player | 11 | every 3.8 visits | every 7.7 | every 43 | 63 % | 32 % | 5 % | 0 % |

The visits are those of both players together, and the shares those of *Party*; *Chin up!* is the comfort. Without teasing, a beginner gets one every 5.3 visits with *Party* and every 9.5 with *Normal*.

The other games bring about as many. With *Normal*, one in how many visits:

| Average of the player | 101 | Cricket | Killer | Golf | Halve-It | Baseball | Shanghai |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 25, a beginner | 9.4 | 9.3 | 9.4 | 9.7 | 8.9 | 9.2 | 8.8 |
| 50, in a club | 8.2 | 8.1 | 7.8 | 8.4 | 7.0 | 8.2 | 8.4 |
| 85, a strong player | 8.7 | 6.9 | 6.9 | 6.7 | 5.4 | 6.4 | 6.4 |

In each of them, everybody is cheered more often than teased, a beginner as well.
