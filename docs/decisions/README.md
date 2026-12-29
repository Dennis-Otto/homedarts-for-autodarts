---
description: "The decisions that shape HomeDarts for Autodarts, each with its context, the options and the reasons, from the local API of the board to the releases."
---

# Decisions

The decisions that shape this project, each with its reasons, so that a later change can see why things are as they are. A decision that changes an earlier one gets a new record, and the earlier one says which record replaces it.

Open the pull request that makes the decision first, as a draft if needed. Then copy [the template](https://github.com/Dennis-Otto/homedarts-for-autodarts/blob/main/docs/decisions/0000-template.md) to a file named after the number of that pull request, or of the issue that it fixes, such as `0312-the-oldest-supported-release.md`, and describe the decision there. The release adds its row to this table.

| Record | Decision | Status |
| --- | --- | --- |
| [0001](0001-record-decisions.md) | Record the decisions that shape the project | accepted |
| [0002](0002-local-api-of-the-board-manager.md) | Talk to the board through the local API of the Board Manager | accepted |
| [0003](0003-games-and-statistics-in-home-assistant.md) | Keep games, training and statistics in Home Assistant itself | accepted |
| [0004](0004-hacs-with-signed-packages.md) | Deliver through HACS, with signed release packages | accepted |
| [0005](0005-documentation-in-english-and-german.md) | Write the documentation in English, with a complete German translation | accepted |
| [0006](0006-a-protocol-library-later.md) | Keep the protocol of the Board Manager in the integration for now | accepted |
| [0007](0007-the-repository-blueprint.md) | Follow the repository blueprint | accepted |
| [0008](0008-betas-for-testers.md) | Give testers a beta after every change for users | accepted |
| [0009](0009-german-pages-next-to-the-english-ones.md) | Put each German page next to its English page, for the language switch of the website | accepted |
| [0010](0010-end-to-end-tests-behind-one-check.md) | Run the end-to-end tests only for the changes they test, behind one required check | accepted; since [0967](0967-a-push-to-main-repeats-no-end-to-end-test.md), a push to `main` skips the tests that its pull request passed for the same files, and since [0979](0979-a-merge-that-changes-no-test-runs-none.md) those that it skipped |
| [0011](0011-entities-by-topic-without-coordinator-internals.md) | Update the entities of fast readings by topic, without the internals of Home Assistant's coordinator | accepted |
| [0012](0012-images-in-groups-from-fresh-demos.md) | Render the images of the documentation in fixed groups, each from a fresh demo | accepted |
| [0013](0013-jobs-reach-only-the-hosts-they-need.md) | Let the jobs of the project's workflows reach only the hosts they need, and the Home Assistant under test none | accepted |
| [0014](0014-a-live-demo-from-a-recording-of-the-integration.md) | Replay a recording of the integration for the live demo of the website | accepted |
| [0015](0015-voice-packs-in-the-file-names-of-darts-caller.md) | Give the callers voice packs in the file names of darts-caller | accepted |
| [0016](0016-a-game-engine-without-home-assistant.md) | Run the games in an engine without Home Assistant, apart from the connection to the board | accepted |
| [0017](0017-modules-in-the-dashboard-resources-for-cast.md) | Keep the modules of the cards in the dashboard resources, for Home Assistant Cast | accepted; since [0028](0028-the-cards-load-on-first-use.md), only the small module is a resource |
| [0018](0018-a-dartboard-without-autodarts-beside-the-board.md) | Play a dartboard without Autodarts beside the board, without a transport | accepted |
| [0019](0019-card-texts-per-language.md) | Give each language of the cards a module of its own, in a folder of the version | accepted; since [0977](0977-the-cards-are-many-files-and-one-download.md), a browser gets the texts in the card module |
| [0020](0020-a-public-client-for-the-cloud-link.md) | Prepare the cloud link for a public client with the device grant | replaced by [0025](0025-no-cloud-link.md) |
| [0021](0021-games-as-modes-of-the-practice-game.md) | Play every game of the practice game as a mode of the match frame | accepted |
| [0022](0022-home-assistant-2026-8-as-the-oldest-release.md) | Keep Home Assistant 2026.8 as the oldest supported release | accepted |
| [0023](0023-blueprints-ship-with-the-integration.md) | Ship the blueprints with the integration and keep unchanged copies current | accepted |
| [0024](0024-granboard-over-home-assistant-bluetooth.md) | Connect a Granboard through Home Assistant's Bluetooth, as a dartboard without Autodarts | accepted; since [0906](0906-more-dartboards-over-bluetooth.md), one link connects the Granboard and the other makes |
| [0025](0025-no-cloud-link.md) | Remove the cloud link, since Autodarts issues no client IDs to third parties | accepted |
| [0026](0026-a-name-of-its-own.md) | A name of its own: HomeDarts for Autodarts, with the domain homedarts | accepted |
| [0027](0027-the-start-pages-in-dutch-french-and-spanish.md) | The start pages of the website in Dutch, French and Spanish, the rest in English with a note | accepted |
| [0028](0028-the-cards-load-on-first-use.md) | Load the cards on their first use, with stand-ins that become the cards | accepted |
| [0029](0029-the-images-render-with-the-screenshot-bot-of-the-blueprint.md) | Render the images with the screenshot bot of the blueprint, in shards | accepted |
| [0030](0030-a-release-changes-the-package.md) | A release changes the package that HACS installs, which the check release type keeps | accepted |
| [0031](0031-the-tests-run-on-home-assistants-own-test-plugin.md) | Run the tests on Home Assistant's own test plugin, pytest-homeassistant | accepted |
| [0854](0854-tournament-matches-as-a-best-of-with-draws.md) | Tournament matches as the best of a number of legs, with draws in the tables | accepted |
| [0906](0906-more-dartboards-over-bluetooth.md) | More dartboards over Bluetooth, through one link for every make | accepted |
| [0967](0967-a-push-to-main-repeats-no-end-to-end-test.md) | Repeat no end-to-end test after the merge that its pull request passed for the same files | accepted; since [0979](0979-a-merge-that-changes-no-test-runs-none.md), a push runs none of them once the check `e2e` of its pull request passed |
| [0977](0977-the-cards-are-many-files-and-one-download.md) | The cards are many files in the repository and one download for a browser | accepted |
| [0979](0979-a-merge-that-changes-no-test-runs-none.md) | Run no end-to-end test after a merge whose pull request passed the check for them | accepted |
| [0989](0989-the-visual-check-shows-what-a-pull-request-changes.md) | The visual check shows what a pull request changes, and what one sees of it | accepted |
| [1010](1010-the-integration-tells-what-happened.md) | The integration tells what happened in a game, once for everybody | accepted |
| [1014](1014-skins-draw-from-a-state-of-their-own.md) | Skins draw the scoreboard from a state of their own, in a sealed scene | accepted |
| [1018](1018-skins-are-made-in-a-playground.md) | Skins are made and checked in a playground on the website | accepted |
| [1019](1019-the-card-ends-every-big-moment.md) | The card ends every big moment | accepted |
| [1023](1023-a-link-shows-the-skin-of-somebody-else.md) | A link to the playground shows the skin of somebody else, after a click | accepted |
| [1040](1040-the-integration-remembers-the-evening.md) | The integration remembers the evening | accepted |
| [1048](1048-the-name-decides-the-dart.md) | The name decides the dart of a player | accepted |
| [1055](1055-a-recorded-voice-has-the-names-of-the-players.md) | A recorded voice has the names of the players | accepted |
| [1062](1062-the-caller-says-what-still-holds.md) | The caller says what still holds | accepted; since [1086](1086-a-dart-ends-what-only-prepares-it.md), a dart ends what only prepares a throw also with nothing new to say, and the last dart of a visit ends the one before |
| [1086](1086-a-dart-ends-what-only-prepares-it.md) | A dart ends what only prepares it | accepted |
| [1087](1087-a-mood-is-a-word-of-our-own.md) | A mood is a word of our own, and a pack keeps its recipe | accepted |
| [1092](1092-an-open-page-loads-itself-again.md) | An open page loads itself again for new cards | accepted |
| [1095](1095-the-bot-goes-along-with-its-players.md) | The bot goes along with its players | accepted |
| [1097](1097-the-board-decides-what-the-caller-says.md) | The board decides what the caller says besides the numbers | accepted |
| [1102](1102-elevenlabs-through-home-assistants-client.md) | ElevenLabs through Home Assistant's client, within a limit | accepted |
| [1115](1115-the-bot-has-a-name-from-a-fixed-pool.md) | The bot has a name from a fixed pool | accepted |
| [1123](1123-the-page-stages-the-end-of-a-match.md) | The page stages the end of a match | accepted |
| [1124](1124-the-host-speaks-of-what-is-true.md) | The host speaks of what is true | accepted |
| [1133](1133-a-sentence-with-a-name-is-one-take.md) | A sentence with a name is one take, said while the evening goes on | accepted |
| [1137](1137-the-page-says-what-the-speakers-play.md) | The page says what the speakers play | accepted |
| [1142](1142-a-choice-at-the-board-lies-over-the-dashboard.md) | A choice at the board lies over the dashboard | accepted |
| [1147](1147-everybody-walks-on-once-in-an-evening.md) | Everybody walks on, once in an evening | accepted |
| [1148](1148-a-name-in-the-tone-of-what-stands-beside-it.md) | A name in the tone of what stands beside it | accepted |
| [1149](1149-the-sentences-of-the-regulars-are-recorded-ahead.md) | The sentences of the regulars are recorded ahead | accepted |
| [1150](1150-what-somebody-says-themselves-stays.md) | What somebody says themselves stays | accepted |
| [1156](1156-house-rules-of-a-board.md) | House rules of a board | accepted |
| [1157](1157-the-host-remembers-what-is-proven.md) | The host remembers what is proven | accepted |
| [1176](1176-a-birthday-is-a-day-and-a-month.md) | A birthday is a day and a month | accepted |
| [1177](1177-an-expert-answers-the-host.md) | An expert answers the host | accepted; since [1208](1208-the-expert-answers-within-a-leg.md), he also answers within a leg, and more lines of the host between two legs are a dialogue |
| [1184](1184-the-evening-as-a-sports-report.md) | The evening as a sports report | accepted |
| [1188](1188-a-photo-belongs-to-its-player.md) | A photo belongs to its player | accepted |
| [1198](1198-ragebait-asks-first-and-costs-nothing-by-itself.md) | Ragebait asks first and costs nothing by itself | accepted |
| [1208](1208-the-expert-answers-within-a-leg.md) | The expert answers within a leg | accepted |
