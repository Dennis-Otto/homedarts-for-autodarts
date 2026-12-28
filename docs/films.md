---
description: "Your own films on the darts scoreboard: a clip for the 180, the game shot or the match, as on the screens of a bowling alley. No code, only files with a name."
---

# Films for the big moments

[← Documentation](README.md) · [Deutsch](films.de.md)

At a bowling alley, the screen above the lane plays a film for every strike. The [scoreboard](scoreboard.md) does the same for darts with films of your own: a clip for the 180, for the game shot, for the match, or for the visit of 26 points that everybody knows. You need no code and no settings. A film is a file whose name says its moment, such as `180.mp4`.

<img src="images/en/film-180.png" alt="A 180 on the scoreboard of a tablet: in place of the scores, a picture of the user fills the screen, a golden 180 between four fireworks" width="760">

Without films, nothing changes: the scoreboard celebrates with its [glow and confetti](scoreboard.md#during-the-game), as every moment does that has no film.

**On this page:** [Add your first film](#add-your-first-film) · [Which moments there are](#which-moments-there-are) · [Several films, and films for one player](#several-films-and-films-for-one-player) · [Which files work](#which-files-work) · [Sound](#sound) · [A second screen](#a-second-screen) · [Heartbeat before the last dart](#heartbeat-before-the-last-dart) · [A replay from a camera](#a-replay-from-a-camera) · [Where to get films](#where-to-get-films) · [The folder](#the-folder) · [Settings](#settings) · [If a film doesn't play](#if-a-film-doesnt-play)

## Add your first film

You add films on the scoreboard itself, from a phone, a tablet or a computer. Home Assistant lets only an administrator do that, so sign in as one; the films then play for everybody.

1. Open the scoreboard and tap **New game**. At the top right, tap **Menu → Films**, the one with the **film strip**. As soon as there is a film, it stays in the menu all the time.
2. Below *Add a film*, choose **when** it plays, such as *180 points*, and **for** whom: *everybody* or one of your players.
3. Tap **Choose a film or a picture** and pick one from your phone or computer. A clip of three to ten seconds fits best.
4. The film appears in the list. **Tap it**, and it plays as it will in the game.

<img src="images/en/films-panel.png" alt="The list of films on the scoreboard: two films for 180 points, one for a bust and one for a match won by Alex, each with a triangle to try it and a bin; below, a new film is added with its moment, its player and the button Choose a film or a picture" width="760">

That is all: the next 180 plays it. The first tap on *Choose a film or a picture* also creates the folder for the films, so you never have to look for it. To delete a film, tap the bin beside it, then *Confirm?*.

With a [skin](skins.md), your films still come first.

A film never gets in the way of the game. It lies over the scoreboard, which counts on below it, and it ends by itself after 20 seconds at most. The next dart ends it earlier, and so does a tap on it, the Escape key, or an undo.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/big-moment-dark.png">
  <img src="images/en/big-moment-light.png" alt="What a big moment shows: A dart brings a big moment, such as a 180, a game shot or the match. When your folder has a film for it that plays, it plays over the whole screen. When it has none, the scoreboard glows and confetti flies, as ever. Either way the scoreboard counts on below. The next dart, a tap, the Escape key, an undo, or the end of the film ends the moment, after twenty seconds at the latest, and the scoreboard is free for the game." width="560">
</picture>

## Which moments there are

The list on the scoreboard offers the usual moments. Every other one comes from the name of the file, when you [put it into the folder](#the-folder) yourself:

| Name of the file | When it plays |
| --- | --- |
| `180` | A visit of exactly 180 points; so does every other number, such as `26` or `0` |
| `100+`, `140+` | A visit of that many points or more, where no closer name fits: with both, 140 plays `140+` |
| `leg_won` | A leg is won |
| `checkout_170`, `checkout_100+` | A leg is won with exactly that finish, or with one of 100 or more |
| `match_won` | The match is won; its last leg plays only this one |
| `bust` | A bust |
| `leg_tied`, `match_drawn` | A leg that is played again, and a drawn match |
| `bull_off_won` | The bull-off is decided |
| `personal_best` | A personal best: with the visit that sets it, in place of the film for its points, and with a leg that has no film of its own |
| `killer_made`, `life_lost`, `player_out` | Killer: somebody becomes a killer, loses a life or is out |
| `number_claimed`, `number_taken` | Killer: a dart chooses a number, or hits one that somebody else has |
| `number_closed`, `number_shown` | Cricket: a number is closed, or shows itself in Hidden Cricket |
| `score_halved`, `sent_back` | Halve-It and Bermuda halve the score; Gotcha sends somebody back to 0 |
| `target_done` | Round the World or a training game goes on to its next target |
| `drill_finished`, `checkout_attempt` | A training game, or an attempt at a finish, is over |

A [trick](tricks.md) has a name of its own as well, such as `breakfast` for 26 with 20, 5 and 1 or `three_doubles`, and `trick` is one film for all of them.

A large or a small letter makes no difference, and the words may stand apart by an underscore, a dash or a space: `Match Won.mp4` works as well. The names of voice packs work too, `busted`, `gameshot` and `matchshot`.

When two moments come at once, the greater one plays: the match before the leg, the leg before the visit.

## Several films, and films for one player

- **More than one film for a moment:** put `+2`, `+3` and so on behind the name, such as `180.mp4`, `180+2.mp4` and `180+3.mp4`. Each time, one of them plays by chance. On the scoreboard, a second film for the same moment gets its number by itself.
- **A film for one player:** put a dash and the name behind the moment, such as `match_won-alex.mp4`. It plays when Alex wins, and `match_won.mp4` for everybody else. In a team, a film of one of the two is enough.

## Which files work

| What | Which |
| --- | --- |
| **Film** | `.mp4`, `.m4v`, `.mov`, `.webm`. **MP4 with H.264 plays on every screen.** |
| **Picture** | `.gif`, `.webp`, `.avif`, `.png`, `.jpg`; it shows for four seconds, an animation as well |
| **Length** | As long as you like, but it ends after 20 seconds |
| **Size** | Up to 20 MB from the scoreboard, up to 200 MB in the folder |
| **Shape** | Any; a film in another shape than the screen gets a black edge |

- **From an iPhone:** new iPhones film in a format (HEVC) that many tablets and TVs can't play. Choose **Settings → Camera → Formats → Most Compatible** before you film. A clip that is already there becomes an MP4 with H.264 in every video app that exports in 1080p.
- **See-through films:** a `.webm` with VP9 and a transparent background shows the scoreboard behind it, in Chrome, Edge, Firefox and on Android.
- **Small is better:** the screen loads up to 64 MB of films ahead of time, the greatest moments first, so they start at once. A larger film starts as well, but from the network. In 1080p, ten seconds are 5 to 10 MB.

**On mobile data:** Android tells the page about it, and about the data saver. Then no film loads, and the scoreboard celebrates with glow and confetti. An iPhone tells nothing, and neither does Firefox. So on these, a page that you open from outside, such as over Home Assistant Cloud, loads no film ahead of time: each one comes with its moment, 5 to 10 MB. Choose *Celebrate with: Glow and confetti* in the [settings](#settings) of a card for the phone, and none loads at all. A device that asks for less motion gets no films either.

## Sound

Browsers play sound only after a tap. So a film starts silently until somebody tapped the sound button once:

- **Without the caller:** **Menu → Sound** switches the sound of the films on and off.
- **With the caller:** **Menu → Caller** is the button for both. While the caller speaks, the film gets quieter.

Two scoreboards of the same board on one page play the sound once.

## A second screen

A TV beside the tablet can be the stage while the tablet keeps the score. The [automatic dashboard](cards.md#automatic-dashboard) has a view for it that its tabs leave out: the address of the dashboard with `/show` at its end, such as `http://homeassistant.local:8123/dashboard-homedarts/show`; with several boards, `/show-1`, `/show-2` and so on.

It shows nothing but the big moments, with their films, and where a moment has no film, its confetti with large words: *180 · Alex*. On a dashboard of your own, the option `show_only: true` of the scoreboard card does the same. For a calm tablet beside it, choose *Celebrate with: Nothing* in the [settings](#settings); the TV goes on celebrating.

A TV with a Chromecast shows the films through [Home Assistant Cast](scoreboard.md#on-a-tv-with-home-assistant-cast) without their sound, as nobody can tap there. With a [speaker of your home](speakers.md) and the caller on, the sound comes from the speaker.

## Heartbeat before the last dart

With *Heartbeat before a dart that can win* on, the edge of the scoreboard beats like a heart while the next dart can win the leg, the set or the match, more strongly for the match. With the sound on, you hear it as well: soft and deep on a television or a computer, brighter on a phone and a tablet, whose small speakers play nothing as deep as a heart. From a [speaker of your home](speakers.md#what-comes-from-there), it beats three times behind what somebody requires. It is off until you switch it on.

## A replay from a camera

A camera that films the board can show the 180 once more. The blueprint [Highlight photo](automations.md#highlight-photo) records a [clip](automations.md#highlight-clips) of it, and with *Replay of the highlight clips* on, the scoreboard plays that clip as soon as it is recorded, with the word *Replay*, the player and the points in its corner:

1. Import the blueprint **Highlight photo**, and choose a **Clip camera** in its section *Clip*. It needs a camera with a video stream; the board cameras of Autodarts have none.
2. Switch on **Replay of the highlight clips** in the [settings](#settings) of the scoreboard. It is off until you do.

The clip is there some seconds after the darts, as the camera records what follows them too. It never disturbs a visit: while somebody has darts on the board, it waits for the takeout, for a minute at most, and the next dart ends it. A shorter clip comes sooner: *Seconds after* in the blueprint says how long the camera goes on.

## Where to get films

Your own are the best: Alex's victory dance, filmed with a phone, beats every stock clip. For everything else, these sites have films that you may use for free at home:

| Site | What it has | What its licence asks for |
| --- | --- | --- |
| [Pexels](https://www.pexels.com/videos/) | Short stock films: fireworks, confetti, crowds, animals | Nothing; no name is needed ([licence](https://www.pexels.com/license/)) |
| [Pixabay](https://pixabay.com/videos/) | Films, animations and GIFs, also on a black background | Nothing; no name is needed ([licence](https://pixabay.com/service/license-summary/)) |
| [Wikimedia Commons](https://commons.wikimedia.org/wiki/Category:Videos) | Films of all kinds, mostly as WebM | It stands on the page of each film |
| [NASA](https://images.nasa.gov/) | Rocket launches | Mostly free of copyright; NASA is named as the source ([guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/)) |

A scene from a film, a TV show or a sports broadcast belongs to somebody. What you may do with it at home depends on the law of your country; don't show it in a stream or a video that you publish.

## The folder

The films are in the folder `homedarts/films` of Home Assistant's media, on Home Assistant OS `/media/homedarts/films`. There you can copy many at once:

- **With the media browser:** open **Media** in the sidebar of Home Assistant, then *My media*, `homedarts` and `films`. **Manage** adds and deletes files there.
- **From a computer:** with the *Samba share* app, the folder `media` of Home Assistant shows up in your network.

The scoreboard notices new files with the next match, or at once when you load the page again. It reads the first 200 files.

A film is visible to everybody who can sign in to your Home Assistant, as every file there. Nothing of it leaves your home, and the integration loads no film from the internet by itself.

## Settings

In the editor of the scoreboard card, the section *Big moments* has them; for the automatic dashboard, its menu (⋮) → **Edit dashboard** → *Scoreboard view*.

| Setting | Option | Default |
| --- | --- | --- |
| *Celebrate with*: films, glow and confetti; only glow and confetti; nothing | `moments`: `full`, `light`, `off` | `full` |
| *Which moments*: the same choice for each kind of them, see below | `moment_rules`: `big`, `small`, `fails` | as above |
| *Party fun* and whether it may tease, see [Party fun](tricks.md) | `tricks`: `party`, `normal`, `rare`, `off`; `teasing` | `normal`, `true` |
| *Party meter*, see [The party meter](tricks.md#the-party-meter) | `party_meter` | `true` |
| *Films on the whole screen*, instead of only over the card | `moments_screen` | `true` |
| *Films with their sound* | `moments_sound` | `true` |
| *Heartbeat before a dart that can win* | `tension` | `false` |
| *Replay of the highlight clips*, see [above](#a-replay-from-a-camera) | `replay` | `false` |
| *Second screen: only the big moments* | `show_only` | `false` |

*Which moments* takes something away from one kind, such as *What goes wrong: Nothing* for a player who hates to see a bust on the TV. It never adds to what *Celebrate with* allows.

| Kind | What belongs to it | Option |
| --- | --- | --- |
| *Big moments* | A leg, the match, a visit of 100 or more, in Cricket one of five marks or more, the end of a training game, a personal best, a player who is out | `big` |
| *Small surprises* | Everything else, such as a number that is closed, a visit of 41 for which you have a film, or a [trick](tricks.md) that cheers or jokes | `small` |
| *What goes wrong* | A bust, a halved score, a player who is sent back, a [trick](tricks.md#teasing) that teases | `fails` |

```yaml
type: custom:homedarts-scoreboard-card
moments: full
moment_rules:
  small: light
  fails: "off"
```

While you enter darts [by hand](scoreboard.md#correct-and-enter-darts), a film covers only the scores, and the keypad stays free. A film doesn't show in the [stream overlay](scoreboard.md#stream-overlay), unless the overlay takes the whole picture.

## If a film doesn't play

Tap **Menu → Films** on the scoreboard: a film that can't play says so in the list, and both buttons have an orange dot when a file needs a look.

| What it says | What helps |
| --- | --- |
| *No moment has this name.* | The name of the file is none of the [moments](#which-moments-there-are). Rename it, such as to `180.mp4` |
| *This screen can't play it.* | The film is in a format that this browser doesn't know, often HEVC from an iPhone. Export it as MP4 with H.264 |
| *This kind of file doesn't play.* | No browser shows it, such as a photo as HEIC or a film as MKV. Export it as JPG or MP4 |
| *It didn't start in time.* | The film waits 2.5 seconds for the network, then its moment is over. Tap it again. A smaller film, in 720p, starts sooner |
| *Too large for a film* | It is larger than 200 MB. Shorten it |
| *The film is too large to send from here* | Home Assistant takes files of up to 20 MB there. Shorten it, or copy it into [the folder](#the-folder) |

- **The menu has no *Films*:** without a film, only an administrator sees it, on the new game screen. With *Celebrate with: Glow and confetti* or *Nothing*, there are no films.
- **It plays without sound:** tap **Menu → Sound** or **Menu → Caller** once; after each load of the page, the browser wants a new tap.
- **It plays only on the card, not on the whole screen:** the browser is older than Safari 17, Chrome 114 or Firefox 125.
- **It stutters:** the device is too slow for the film. Export it in 720p.
