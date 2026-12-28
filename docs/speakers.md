---
description: "The darts caller, the crowd and the films from the speakers of your home, such as a HomePod, a Sonos or a Chromecast, and how late each of them is."
---

# The sound on your speakers

[← Documentation](README.md) · [Deutsch](speakers.de.md)

The [scoreboard](scoreboard.md) sounds from the screen that shows it. It can also sound from the speakers that Home Assistant knows: a HomePod, a Sonos, a Chromecast, or a Bluetooth speaker beside the board. The caller, the crowd after a 180, the films and the sounds of a skin then come from there, for every scoreboard of the board.

That helps where the screen stays silent, such as a TV with [Home Assistant Cast](scoreboard.md#on-a-tv-with-home-assistant-cast), and where the loudspeaker of a tablet is too thin for a crowd.

It is off until you choose a speaker, and nothing changes before.

**On this page:** [Choose a speaker](#choose-a-speaker) · [How late is it?](#how-late-is-it) · [What comes from there](#what-comes-from-there) · [Which speaker fits](#which-speaker-fits) · [Voice, volume and quiet hours](#voice-volume-and-quiet-hours) · [Your music](#your-music) · [Several screens, boards and speakers](#several-screens-boards-and-speakers) · [Speakers or a blueprint?](#speakers-or-a-blueprint) · [What a speaker gets](#what-a-speaker-gets) · [If something is off](#if-something-is-off)

## Choose a speaker

You need a speaker in Home Assistant, as a media player under **Settings → Devices & services**, and an administrator who chooses it. Everybody else hears it.

1. On the scoreboard, tap **Menu → [Sound & show](scoreboard.md#sound-and-show)**, then **Speakers**. The same stands in the settings of the caller: on the [automatic dashboard](cards.md#automatic-dashboard), the pencil at the top right, then **Scoreboard view**; for a card of your own, its editor, then **Caller options**. The scoreboard must have the button **Caller**.
2. Tick one or several speakers. The choice counts at once, for all screens of this board.
3. Tap **Test**. Four beeps come from the speaker; tap the large button with each of them. HomeDarts then knows how late this speaker is, and goes by it.
4. Choose a voice. The browser's voice can't come from a speaker, so the caller needs a [recorded voice](scoreboard.md#a-better-voice) or, under *Voice for what the recorded one lacks*, a text-to-speech engine of Home Assistant.

<img src="images/en/caller-speakers.png" alt="The speakers in the settings of the caller: a HomePod with the time after which it is heard and a button to test it, below what comes from there, how loud, the voice for what the recorded one lacks, and the quiet hours" width="480">

A page with the scoreboard has to be open somewhere, also as Home Assistant Cast on the TV: it decides what is said. Without one, the speakers stay silent.

**Menu → Caller** on the scoreboard, or **Caller** on its page *Sound & show*, switches the speakers on and off for everybody, and with them the sound of the screen that you tap.

## How late is it?

No speaker plays at once. Home Assistant tells it where the sound is, the speaker fetches it, fills its buffer and only then plays. **A HomePod needs two seconds or more, and no setting takes them away:** they are part of AirPlay. None of these speakers tells when one hears it, which is why the test asks your ears.

| Speaker | Heard after about | Where the number comes from |
| --- | --- | --- |
| ESPHome, such as the Voice Preview Edition | 0.4 to 1 s | Estimated from its small buffers |
| MPD | 0.5 to 1 s | Estimated |
| Sonos | 0.5 to 1.5 s | Reports of users; Sonos names no number |
| Squeezebox, Squeezelite | 0.5 to 1.5 s | Estimated |
| VLC on the computer of Home Assistant, also for Bluetooth | 1.2 to 1.6 s | Estimated: VLC holds back one second of a stream from the network, and Bluetooth adds up to 0.3 s |
| Google Cast, Nest | 1 to 3 s | Reports of users; one that was idle takes longest |
| Music Assistant | That of the speaker behind it, and a little more | Estimated |
| DLNA, most TVs | 1 to 5 s | Estimated; differs with every device |
| HomePod, Apple TV, other AirPlay speakers | 2 to 3 s | Estimated: 1.5 s of buffer, and a new connection for each sound |

Nobody has measured these speakers for HomeDarts yet, so trust your own test more than this table.

HomeDarts itself needed about a quarter of a second from the dart on the scoreboard until it asked the speaker, for a 180 with its crowd on a fast PC, and 0.6 seconds while that PC was busy with other work. A Raspberry Pi takes longer; how much, nobody has measured.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/en/speaker-way-dark.png">
  <img src="images/en/speaker-way-light.png" alt="How a 180 reaches your speaker: The third dart of a 180 lands. The scoreboard decides what is said and which sounds belong to it, and asks Home Assistant for it within a fraction of a second. Home Assistant makes one sound of it, the words with the crowd behind them, and gives the speaker its address. The speaker fetches it and is heard after its own delay, about two seconds later on a HomePod. The film on the scoreboard waits for as long, so that picture and sound come together. If the next player throws before the speaker is heard, the sound is taken back or left out." width="560">
</picture>

Until you have tested a speaker, HomeDarts goes by a value for its kind. Test it again after a change, such as another speaker behind the same Bluetooth adapter; the arrow beside *Test* forgets what was measured.

## What comes from there

A call helps only while it is true. So what comes from a speaker goes by how late it is:

| How late the speaker is | Up to 0.7 s | Up to 3 s | Later |
| --- | --- | --- | --- |
| Every single dart, and the next bed within a visit | Speaker | Screen | Screen |
| A bust | Speaker | Screen, or the speaker where nobody has a screen with sound before them | Screen |
| The score of a visit, what somebody requires, and [who throws next](scoreboard.md#the-caller) | Speaker | Speaker | Screen |
| A [saying](scoreboard.md#more-than-numbers-sayings) | Speaker | Speaker | Screen |
| A [birthday](scoreboard.md#a-birthday), and everybody who [walks on](scoreboard.md#before-a-match-everybody-walks-on) before a match | Speaker | Speaker | Screen |
| The crowd, films and the sounds of a skin | Speaker | Speaker | Screen |
| A leg and the match, with the applause and [the victory](scoreboard.md#the-end-of-a-match-silence-and-victory), and the next match of a tournament | Speaker | Speaker | Speaker |
| The music under the end of a match | Screen | Screen | Screen |

*Screen* means a scoreboard whose sound somebody [switched on](scoreboard.md#the-caller). Without one, these calls are left out. Nothing is said twice.

- **Too late is left out.** As soon as the next player throws, nobody hears what the visit before was worth. A speaker that can stop falls silent; the others say what they have begun to its end. Of several speakers, a quick one that still waits for the slowest doesn't even begin.
- **A saying follows the score in the same sound,** as it would come two seconds later than the score otherwise. The next dart ends it on a speaker that can stop; on the others, he says it to its end. Until somebody throws, the next call, such as "you require 40", waits behind it. The later your speaker is, the more often a dart lands before that call: if you miss it, choose fewer sayings with **How often**. Only where something else has to be said for longer before the saying begins does the call take its place, on every speaker but one of Music Assistant, which plays one after the other. The 👎 shows on every screen of the board with the caller switched on, once the saying is heard.
- **The [house rules](scoreboard.md#house-rules) follow the score in the same sound as well,** one after the other. The next score takes their place, and so do the heart before a dart that can win and any call of another board on the same speaker. Only Music Assistant plays one after the other: a speaker there gets the rules that are over about twelve seconds after their visit, or sixteen after a leg. That suits most players, but whoever throws quicker hears the next score late. A rule in your own voice of more than ten seconds is hardly ever heard there. The scoreboard shows every rule.
- **Everybody walks on there as well,** each in a sound of their own: the line about them, the roll of a drum, the name, the hit of the band and the crowd. The march stays away, as a speaker plays nothing that goes round until somebody has finished speaking. Every sound costs the delay again, so on a slow speaker a short silence comes before the next one. The first dart ends it, on a speaker that can stop at once and on the others after the name that they have begun; the next sound takes the place of the crowd behind that name, though not on Music Assistant. A bot that begins waits for all of it.
- **A [birthday](scoreboard.md#a-birthday) is one sound as well:** what the host says, and the song of the band behind it. The next sound waits until the song is over, and the first dart ends it on a speaker that can stop. On one of Sonos, ESPHome or Squeezebox, the song goes on after that dart until the next sound takes its place. Music Assistant gets only the words, without the song, as it plays one after the other and whoever throws quickly would wait for the band.
- **The victory is one sound:** the blow, "Game shot, and the match!", the crowd, the name and the band come from the speaker together, up to 17 seconds of it. The next match takes the place of the band, though not on Music Assistant: there, it plays to its end first. A correction of the last dart ends it on a speaker that can stop. A film or a skin with a sound of its own takes its place, as on the screen.
- **Silence is part of it.** The pause before "Game on!" and before the last number is there on a speaker as well: its delay already is one, so HomeDarts adds only what is missing.
- **[Sentences with your names in one go](scoreboard.md#sentences-with-your-names-in-one-go)** come from a speaker, too. A call never waits for one. If your engine is still saying it, the call and its crowd come first, and the sentence follows by itself. One that nothing goes before waits for the engine, a little over two seconds at the most.
- **The [evening as a sports report](scoreboard.md#the-evening-as-a-sports-report)** comes from there once somebody taps on **Listen** at the scoreboard, as one sound of about a minute with the band and the crowd. A dart ends it on a speaker that can stop. It rests in the quiet hours as every other sound does, and [`homedarts.play_report`](entities.md#play-the-sports-report-homedartsplay_report) plays it from an automation.
- **Pictures wait for the sound.** A film or the big moment of a skin starts as much later as the speaker is late, so that both come together. Where the speaker is still busy, it waits 1.5 seconds more at the most, and four seconds in all. Then it begins at once, with its sound from the screen where that is on, and so does one whose sound the speaker can't get. It never holds up the game, and the next dart ends it.
- **The [heart](films.md#heartbeat-before-the-last-dart) beats three times** behind "you require 40" and the route, in the same sound, and then stops by itself: one that beat on would do so for as long as the speaker is late, after the dart. The next dart ends it, and so does a call of another board that shares the speaker. Until the first dart, the edge of the screen beats without a sound, and from then on the heart comes from there. It stays on the screen from the start where a speaker can't be stopped, as those of Sonos, ESPHome, Squeezebox and Music Assistant, where it was busy or didn't play, on every screen of the board, and where the [music of a skin](skins.md#music) plays, which has a heartbeat of its own.
- **The bot hears only what is over before it throws,** two seconds after its turn begins, or as you set it. On a slow speaker, "Elias, you require 68" becomes "68", and where even that would come too late, a screen with sound says it, or nobody. So it is with [who throws next](scoreboard.md#the-caller). Everybody else hears it all as usual.
- **Some sounds stay on the screen,** as they would come from a speaker at the wrong time: the hits and the endless sounds of a skin, and the tunes of [Party fun](tricks.md). So does the music in the last third of a match: it has to break off before the dart that can win, and would do that seconds after it. And where the host speaks from a speaker, [nobody walks on](scoreboard.md#before-a-match-everybody-walks-on) to a march: the first dart couldn't end it in time. The match begins with who plays, and with "Game on!".

With *Only the calls*, the speakers get the words, and the crowd, the band, the films and the skins stay on the screen, where its sound is on. The crowd and the band come in time with the words of the speaker, and not at all for a leg or a match that was none, or once somebody has switched the caller off.

## Which speaker fits

- **You want every dart called:** an ESPHome speaker or one on a cable to the computer of Home Assistant. Or leave the single darts to the tablet and the rest to the speaker.
- **You have a HomePod:** it is fine for the score of a visit, the crowd, the legs and the match, as nobody throws in these two seconds. Let a tablet at the board say each dart: tap **Menu → Caller** there twice, off and on again. The second tap switches on the sound of the tablet, too.
- **You have a Bluetooth speaker on the computer of Home Assistant:** if it is a media player there already, choose that. If not, it takes some work: Home Assistant has no page yet that pairs a Bluetooth speaker. People pair it in the terminal with `bluetoothctl` and play through the app **VLC** or **MPD** from the app store of Home Assistant; how, differs with the computer, and the [forum](https://community.home-assistant.io/t/bluetooth-speaker-as-media-player/194673) has it. Many Bluetooth speakers go to sleep after some minutes of silence and swallow the first word when they wake.
- **You have a Chromecast behind the TV:** choose the media player of a *speaker*, not the Chromecast that shows the scoreboard. A Chromecast does one thing at a time: a sound on it would take the place of the scoreboard.

## Voice, volume and quiet hours

- **Voice:** the [recorded voice](scoreboard.md#a-better-voice) or [voice pack](scoreboard.md#voice-packs) that you chose above. A voice that HomeDarts recorded with an engine at home asks that engine for what it lacks, such as a new name. *Voice for what the recorded one lacks* names an engine for every word without a recording: a name in the middle of a sentence, and with it who throws first and who leads. A voice without names leaves those two out otherwise. The first time, the engine may take too long for a name: then the call comes without it, "Game on!" for example, and the next one has it. If the engine is out of reach, the calls go on without names, and no more than one of them waits. The names are back by themselves within five minutes after it answers again. An engine that may cost money says so, and HomeDarts never takes one by itself. What it says here counts towards its [limit of the month](scoreboard.md#elevenlabs), or 500 characters a month where nobody has set one. After that, the caller says only what is recorded.
- **The voice of ElevenLabs may be one that ends.** If you chose ElevenLabs there, Home Assistant speaks with the voice in the options of its integration, and unless somebody changed it, that is the first one of your account by name. In an account from before March 2026, that is often one of the [default voices](scoreboard.md#elevenlabs), which ElevenLabs switches off on December 31, 2026. The settings say so, and so does a notice in the [repairs](troubleshooting.md#repairs), both with the voice that ElevenLabs suggests in its place. Choose another one in **Settings → Devices & services → ElevenLabs**, in its options: HomeDarts doesn't change them. The speakers don't fall silent on that day because of HomeDarts. It goes on asking for the voice until ElevenLabs refuses it, and then says that as well. From then on, it asks at most once an hour whether the voice is back, with a single character, as each question counts towards the limit. Another voice in the options speaks at once, also names that the one before it has said.
- **How loud:** as loud as the speaker is, or a value of its own for the calls. Sonos, Music Assistant and Squeezebox play the calls at this volume and the music at its own. ESPHome takes no volume for a call, so an ESPHome speaker always calls as loud as it is set itself. Every other speaker is set to the volume of the calls, and set back once nobody has called for half a minute, also when Home Assistant restarts meanwhile.
- **Your hand wins.** If you turn such a speaker up or down while the caller has it, it stays where you put it, until nobody has called for half a minute. A speaker that doesn't tell Home Assistant how loud it is stays as loud as it is, and so does a group that somebody made in Home Assistant.
- **Quiet hours:** in this time nothing comes from the speakers, such as from 22:00 to 08:00. **The screens are softer at night, and nothing flashes** goes with it: then the caller speaks half as loud on every screen of the board, music and effects are softer still, there is no confetti and no film, and a glow is only dim. The scores stay as bright as ever. Without a speaker, the quiet hours are there for the screens alone. If you had quiet hours before there was this choice, it is off, and you switch it on yourself.

## Your music

| Speaker | What happens to the music while the caller speaks |
| --- | --- |
| Sonos, Music Assistant, ESPHome, Squeezebox | It gets quieter and goes on by itself |
| Google Cast, MPD, DLNA, with a radio station or files from Home Assistant | It stops. Once nobody has called for half a minute, HomeDarts starts it again, a piece of music at its place where the speaker can do that. If you put on something else meanwhile, that stays |
| The same, with an app such as Spotify | It stops and doesn't come back: the app plays it, and Home Assistant has no address to start it again |
| HomePod, Apple TV, VLC | It stops and doesn't come back, as they don't tell Home Assistant what they play |
| A group that somebody made in Home Assistant | As with the speakers in it, but what stops doesn't come back, not even a radio station: the group doesn't tell what they play. Choose its speakers one by one instead |

For music through a whole evening, take one of the first row, or a speaker for the caller alone.

## Several screens, boards and speakers

- **Several screens of one board:** one of them leads and says what the speakers play: one that somebody sees before one in the background, and of those one with a recorded voice. When it is closed, the next takes over. All of them stay silent for what comes from the speakers.
- **The [music of a skin](skins.md#music) stays on the screens,** as it follows the game to the beat, and gets quiet while the speakers say something. Each screen with its sound on plays its own: let one of them have the music and switch it off on the others, on the page [Sound & show](scoreboard.md#sound-and-show). A screen without such a skin gives the winner the band of HomeDarts from the speakers, over the music of the other one.
- **Several speakers:** the slowest decides what comes from there. HomeDarts lets it begin and the others follow, so that they sound together, as well as you measured them. For a clean sound in one room, use a group of the maker, such as a stereo pair.
- **Several boards on one speaker:** they speak one after the other, and a [house rule](scoreboard.md#house-rules) of one ends for a call of the other, unless the crowd or the band behind it goes on for longer. While the band of one board plays, the screen of the other says its calls, if its sound is on. Without one, what would come too late is left out.

## Speakers or a blueprint?

The [dart caller and the practice caller](automations.md#which-caller) speak on speakers as well, without any open page and also for an online match. Take the blueprint where no screen shows the scoreboard, and the speakers of the scoreboard for one voice with crowd and films. Both at once say everything twice: the settings name an automation that already speaks on the chosen speaker.

## What a speaker gets

A speaker can't sign in to Home Assistant. So every sound gets an address of its own, with a random name of 22 characters. It holds for two minutes, and nothing else opens with it. Whoever reads along in your network could listen to this one sound, such as "Alex, you require 40". Nothing leaves your home, unless you choose a text-to-speech engine on the internet, or a speaker that lives in the cloud of its maker.

## If something is off

- **The speaker stays silent, and the test, too:** the speaker must reach Home Assistant in your network. Under **Settings → System → Network**, the *local network* address has to be one that the speaker can open: a plain `http://` address with the number of the computer works everywhere, a name such as `homeassistant.local` not on every speaker. The log of Home Assistant says when a speaker never fetched its sound.
- **The test works, but the caller says nothing:** is the scoreboard open, is the speaker on its button **Menu** not crossed out, and is it a quiet hour? Without a recorded voice and without an engine there is only the crowd; the settings say so in red.
- **The caller says no names:** the ready-made [voice packs](scoreboard.md#voice-packs) of others mostly have none, so the caller says "you require 40" without the name. Nor does he say who throws first or who leads, and "Game shot, and the match" stays without the winner. The settings of the voice say so, right below it, and where Home Assistant has an engine that could say the names, one tap there chooses it. It is the same choice as *Voice for what the recorded one lacks* below the speakers. Or take a voice that learns the names of your players. If you play alone, the caller leaves your name out of it: nobody else could be meant.
- **Single darts are missing:** the speaker is slower than 0.7 seconds. Switch on the sound of a tablet at the board, or take a faster speaker.
- **The first word is missing:** the speaker was asleep. HomeDarts puts a short silence before each call, but some Bluetooth speakers and Chromecasts need longer. Set the speaker not to fall asleep, if it can.
- **The caller says only a part of his words:** the engine for the others may have used up its limit of the month. The log of Home Assistant says so once. Or ElevenLabs refuses [the voice in its options](#voice-volume-and-quiet-hours): then the settings say so.
- **The speaker is left out for a minute:** it failed, and a second try right after that didn't help. So a screen with sound says everything meanwhile, with the names and the films, and HomeDarts tries again after a minute. The log of Home Assistant names the reason. Look there first if a phone takes over in the middle of a game.
- **The tablet speaks as well:** its sound is on, so it says what the speaker would say too late, such as a bust. To have it silent, turn down the volume of the tablet: then nobody hears what it says. To hear the bust and the films from the speaker as well, tap **Menu → Caller** on the tablet, which switches the caller off, and tap it on another device or in another browser, which switches it on again. The tablet stays silent until somebody switches the caller on there. It is the same with a phone.
- **Everything comes twice:** a blueprint speaks as well, or an overlay in a stream of the same room.
