---
description: "Why the visual check compares the images of a pull request with those that main renders, and leaves out what nobody sees."
---

# The visual check shows what a pull request changes, and what one sees of it

- Status: accepted
- Date: 2026-12-23

## Context

The visual check rendered every image of the documentation for a pull request and compared it with the committed one, pixel by pixel. In December 2026 it listed 46 to 59 of the 420 images in every pull request, also in those that change no card, and the pager sent an album of them to the maintainer each time. Nobody looked at the lists any more.

The reports of 16 runs of 22 and 23 December, compared with each other, show where the images came from. The renders were not the cause: 198 of the 200 images that the screenshot tool makes came out the same in every run, byte for byte, unless a change explained the other image. Of the 846 images that these runs listed, 32 showed a change of their own pull request. In #977, which split the cards into files and changed no picture, the check listed 52 images:

- **39 differed in what nobody sees:** the shades at the edges of letters, for which pngquant chose other colours in the whole image after a small part of it had changed once. In `scoreboard-idle.png`, 62,942 pixels differed, 122 of them by more than 24 of 255. The screenshot bot finds no change in them, by the threshold of sight of the blueprint ([its decision 0169](https://github.com/Dennis-Otto/repo-blueprint/blob/main/docs/decisions/0169-what-nobody-sees-is-no-change-and-frames-point-at-what-changed.md)), and keeps the committed file. So they differed from it in every run from then on.
- **12 showed what an earlier merge had changed:** the images of the tournaments, of the setup and of the online bridge, which waited for the pull request of the screenshot bot. That one was open for nine hours on 22 December, and every pull request in between listed its images.
- **1 was a race of the screenshot tool,** the German `setup.webp`: a dialog gives its field the focus before or after the tool takes it away (7 of 32 renders in both languages). Two more races of the same image: Home Assistant doesn't know that its colours are dark when its themes arrive before its configuration, and the dialog then shows the light version of its pictures (2 of 32); and an icon of Home Assistant keeps its place empty until its file has come, which showed on a busy machine.

## Options

1. A threshold on the share of the changed pixels: these images differ in up to 10 % of their pixels, and a real change was as small as 0.06 %.
2. Merge the pull request of the screenshot bot before any other: every pull request waits for a render of all images and for a round of checks.
3. Render `main` as well in every pull request: twice the runners, the scarcest resource of the repository.
4. Compare with the images that an earlier run rendered from the same files as `main`, with the threshold of sight of the screenshot bot.

## Decision

Option 4, and the races fixed where they are.

- **The images of `main`.** Each job of the visual check keeps its images under the key of the files that they are rendered from ([0012](0012-images-in-groups-from-fresh-demos.md), `tests/e2e/render_key.py`). `main` takes only pull requests that are up to date with it, so the check of the last one that changed such a file kept what `main` renders. The key now knows only the major version of the manifest, which is all that the demo shows; with the whole version, `main` had no images after a release. When a run kept none, the group compares with the committed images, and the report says so.
- **What one sees.** `compare.py` finds a change as the screenshot bot does, with the functions of the blueprint: an image is listed in the pull request when the bot will renew it after the merge. `report.json` says `visible` of each image, which the pager reads, and names those below the threshold under `unseen`.
- **No threshold for two renders of the same code.** *Same images* (`twice.yml`) still fails on a single pixel, and renders `setup.webp` as well.

## Consequences

The images of #977, compared this way, list `setup.webp` in both languages, by the race, instead of 52 images, and with the race fixed none. A pull request that changes a card lists the images that show it.

The first pull request after a cancelled visual check of `main`'s last one, or after a week without any, lists what `main` changed as well, and says so. An image that a pull request brings itself, such as one rendered by hand, is listed too, since `main` renders another.
