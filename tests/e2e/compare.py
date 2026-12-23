"""Compare two folders of documentation images, and name those whose change one sees.

visual.sh runs it after rendering the images anew, and collect.sh after putting
together the groups of images that rendered on runners of their own: the images
before, those that main renders or has committed, against those rendered. It writes,
into the output folder:

- report.json: under `images`, every image that looks different, was added or
  removed, with the share of its pixels whose change one sees, for the comment of the
  visual check and for the pager, which takes from it, as `visible`, that one sees
  the change; under `unseen`, with `visible` false, every image whose pixels differ
  only below the threshold of sight, with the share of the pixels that differ; and as
  `reference` what the images were compared with, `main` or `committed`;
- summary.md: the same as a table, for the summary of the workflow run;
- for every changed image, the image before and after and, when both have the same
  size and frames, two pictures of the pair of frames with the most changed pixels,
  which the report names with the number of that frame, from 1, as `frame` of
  `frames`:
  - `comparison`: the place of the change before and after in one picture, of that
    same frame, in the colours of the image, with a red frame around each change on
    both sides, so that one look on a phone tells what changed;
  - `difference`: the image after in its own colours behind a light veil of its
    average colour, every changed pixel in red and a red frame around each place of
    change, which still shows a single changed pixel when a phone shows the picture
    scaled down to about 1000 pixels wide.
  They are the pictures that the blueprint's screenshot tool draws
  (.github/blueprint/screenshots.py), under the names of its report, so that the
  changes of every repository look alike, in the artifact, in the comment and in the
  pager.

The threshold of sight is that of the screenshot bot of the blueprint (its decision
0169). It hides nothing but the shades at the edges of the same letters and lines, for
which pngquant chooses other colours in the whole image when a small part of it
changes. The bot keeps the committed file of such an image, so without the same
threshold here, each of them counted as changed in every pull request from then on.

Animated WebP images compare frame by frame, with the time each frame shows. With
--restore, the committed file of an image that looks the same comes back, so that only
real changes remain.

With --twice, the folders hold two renders of the same code, as in twice.yml: it fails
when an image differs between them in a single pixel, below the threshold of sight as
well, or when they hold no image at all.
"""

from __future__ import annotations

import argparse
import io
import json
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageSequence

# The blueprint's screenshot tool, which keeps the pictures of the screenshot bot of
# every repository made from the blueprint, finds the changes that one sees and draws
# the comparison and the difference; its package is next to the settings tool in
# .github/, which the blueprint keeps current.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / ".github"))
from blueprint.screenshots import (
    Most,
    changes,
    differing_pixels,
    drawing,
    frames,
    paired,
    side_by_side,
)

SUFFIXES = (".png", ".webp")
# What the images were compared with, as the report names it, and the words for it.
REFERENCES = {
    "main": ("as on main", "those of main"),
    "committed": ("as committed", "the committed ones"),
}


@dataclass(frozen=True)
class Change:
    """What changed between two images: the share of the pixels whose change one sees,
    or of the frames whose time changed, the share of all pixels that differ, and the
    pair of frames with the most changes that one sees, for the drawings."""

    seen: float
    differs: float
    most: Most | None = None


def times(data: bytes) -> list[int]:
    """The milliseconds that each frame of an image shows, as frames() of the blueprint
    counts the frames: one that repeats the frame before it adds to its time."""
    found: list[int] = []
    last = None
    with Image.open(io.BytesIO(data)) as image:
        for frame in ImageSequence.Iterator(image):
            pixels = frame.convert("RGBA").convert("RGBa").tobytes()
            shown = int(frame.info.get("duration", 0))
            if pixels == last:
                found[-1] += shown
            else:
                found.append(shown)
            last = pixels
    return found


def compare(before: bytes, after: bytes) -> Change:
    """What changed between two images."""
    old, new = frames(before), frames(after)
    if old[0][0] != new[0][0]:
        return Change(1.0, 1.0)
    pairs = paired(old, new)
    if pairs is None:
        # Another number of frames: those that one image has and the other has not
        # changed as a whole.
        area = new[0][0][0] * new[0][0][1]
        differing = sum(
            differing_pixels(size, first, second).histogram()[255]
            for (size, first), (_, second) in zip(old, new, strict=False)
        )
        differing += abs(len(old) - len(new)) * area
        share = differing / (area * max(len(old), len(new)))
        return Change(share, share)
    measured = changes(pairs)
    differs = measured.differing / measured.total
    if measured.most is not None:
        return Change(measured.share, differs, measured.most)
    # The same pictures, each shown for another time, count as one changed pixel each.
    slower = sum(
        old_time != time
        for old_time, time in zip(times(before), times(after), strict=True)
    )
    return Change(slower / measured.total, max(differs, slower / measured.total))


def images(folder: Path, languages: list[str]) -> dict[str, Path]:
    """The images of the folder by their path below it, in these languages."""
    found = {}
    for language in languages:
        for path in sorted((folder / language).glob("*")):
            if path.suffix in SUFFIXES and path.is_file():
                found[f"{language}/{path.name}"] = path
    return found


def keep(source: Path, output: Path, name: str, kind: str) -> str:
    """Copy an image into the output folder; its name there."""
    stem, suffix = name.rsplit(".", 1)
    kept = f"{stem}.{kind}.{suffix}"
    target = output / kept
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    return kept


def drawings(most: Most | None, output: Path, name: str) -> dict:
    """The comparison and the difference of an image that changed, drawn into the
    output folder, of the pair of frames with the most changed pixels, as its entry
    of the report names them: with the number of that frame, from 1, and how many
    frames the image has, as the blueprint's screenshot tool counts them. Nothing for
    another size or other frames, or when only the time that a frame shows changed:
    the pixels of each frame alone tell nothing then."""
    if most is None:
        return {}
    stem = name.rsplit(".", 1)[0]
    entry = {
        "comparison": f"{stem}.comparison.png",
        "frame": most.frame,
        "frames": most.frames,
        "difference": f"{stem}.difference.png",
    }
    (output / entry["comparison"]).write_bytes(side_by_side(most))
    (output / entry["difference"]).write_bytes(drawing(most))
    return entry


def change(entry: dict) -> str:
    """How an image changed, for a table: for an animation, also the frame that its
    comparison shows."""
    if entry.get("frames", 1) > 1:
        return f"{entry['status']}, most in frame {entry['frame']} of {entry['frames']}"
    return entry["status"]


def run(
    before_folder: Path,
    after_folder: Path,
    output: Path,
    languages: list[str],
    *,
    restore: bool = False,
    every_pixel: bool = False,
    reference: str = "committed",
) -> dict:
    """Compare the images of both folders and write the report. An image whose pixels
    differ below the threshold of sight alone goes under `unseen`, or counts as
    changed as well with every_pixel, for two renders of the same code."""
    before, after = images(before_folder, languages), images(after_folder, languages)
    report: dict = {
        "languages": languages,
        "reference": reference,
        "images": [],
        "unseen": [],
        "unchanged": 0,
    }
    output.mkdir(parents=True, exist_ok=True)
    for name in sorted(before.keys() | after.keys()):
        entry: dict = {"path": name}
        if name not in after:
            entry |= {"status": "removed", "share": 1.0, "visible": True}
        elif name not in before:
            entry |= {"status": "added", "share": 1.0, "visible": True}
            entry["after"] = keep(after[name], output, name, "after")
        else:
            old, new = before[name].read_bytes(), after[name].read_bytes()
            found = Change(0, 0) if old == new else compare(old, new)
            visible = found.seen > 0
            if not visible and not (every_pixel and found.differs):
                if restore:
                    after[name].write_bytes(old)
                if found.differs:
                    entry |= {"status": "changed", "share": found.differs}
                    report["unseen"].append(entry | {"visible": False})
                else:
                    report["unchanged"] += 1
                continue
            share = found.differs if every_pixel else found.seen
            entry |= {"status": "changed", "share": share, "visible": visible}
            entry["before"] = keep(before[name], output, name, "before")
            entry["after"] = keep(after[name], output, name, "after")
            entry |= drawings(found.most, output, name)
        report["images"].append(entry)
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    (output / "summary.md").write_text(summary(report))
    return report


def percent(share: float) -> str:
    if share >= 1:
        return "100 %"
    if share < 0.0001:
        return "< 0.01 %"
    return f"{share * 100:.2f} %"


def below_sight(report: dict) -> str:
    """The images that differ only below the threshold of sight, as a sentence, or
    nothing when there are none."""
    paths = [f"`{entry['path']}`" for entry in report["unseen"]]
    if not paths:
        return ""
    more = f" and {len(paths) - 10} more" if len(paths) > 10 else ""
    return (
        f"\n{len(paths)} more differ only in what nobody sees, such as the shades at "
        f"the edges of letters: {', '.join(paths[:10])}{more}.\n"
    )


def summary(report: dict) -> str:
    """The report as Markdown, for the summary of a workflow run."""
    languages = ", ".join(report["languages"])
    entries = report["images"]
    same, others = REFERENCES[report["reference"]]
    total = len(entries) + len(report["unseen"]) + report["unchanged"]
    if not entries:
        return (
            f"### Visual check ({languages})\n\n"
            f"All {total} images look {same}.\n{below_sight(report)}"
        )
    lines = [
        f"### Visual check ({languages})",
        "",
        f"{len(entries)} of {total} images look different from {others}:",
        "",
        "| Image | Change | Pixels changed |",
        "| --- | --- | ---: |",
    ]
    for entry in entries:
        lines.append(
            f"| `{entry['path']}` | {change(entry)} | {percent(entry['share'])} |"
        )
    return "\n".join(lines) + "\n" + below_sight(report)


# What the summary of two renders that differ says: which images differ and what to do
# about them, more than the explanation of the check can know. On the page of the run,
# only an absolute link leads to the repository.
TWICE_FIX = """Something in these pictures depends on the moment: a button that takes its \
hover colour, a field that gets its focus, a text that comes late, a dialog that goes \
one step further, or a step before them that changed the demo. An image that changes \
without a reason brings a pull request of the screenshot bot after every change of \
the integration, and each of them restarts the checks of the others.

**To fix it,** look at the differences in the artifact of this run, find what they \
show and let the screenshot tool wait for that state, not for a fixed time; never let \
the comparison look away, which would hide real changes as well. `KEEP_RAW=1` keeps \
the images before compression, whose palettes make a small difference look large. \
See [the same images in every run](https://github.com/Dennis-Otto/\
homedarts-for-autodarts/blob/HEAD/docs/development.md#the-same-images-in-every-run), \
which also shows how to render them twice on your machine."""


def twice_summary(report: dict) -> str:
    """The report of two renders of the same code, as Markdown."""
    languages = ", ".join(report["languages"])
    entries = report["images"]
    if not entries and not report["unchanged"]:
        return (
            f"### Two renders of the same code ({languages})\n\n"
            "Neither render left an image in these languages, so the comparison proves "
            "nothing. The steps before it rendered nothing or wrote to another folder: "
            "look at the render steps and at `IMAGES` of this workflow.\n"
        )
    if not entries:
        return (
            f"### Two renders of the same code ({languages})\n\n"
            f"Both renders of all {report['unchanged']} images look the same.\n"
        )
    lines = [
        f"### Two renders of the same code ({languages})",
        "",
        f"{len(entries)} of {len(entries) + report['unchanged']} images came out "
        "differently, though nothing changed between the renders:",
        "",
        "| Image | Change | Pixels changed |",
        "| --- | --- | ---: |",
    ]
    for entry in entries:
        lines.append(
            f"| `{entry['path']}` | {change(entry)} | {percent(entry['share'])} |"
        )
    lines += ["", TWICE_FIX, ""]
    return "\n".join(lines)


def twice_annotation(report: dict) -> str | None:
    """The annotation of two renders that fail, which the bot-health bot quotes in its
    issue, or None when they look the same."""
    entries = report["images"]
    if entries:
        paths = ", ".join(entry["path"] for entry in entries)
        total = len(entries) + report["unchanged"]
        return (
            "::error title=Two renders differ::"
            f"{len(entries)} of {total} images came out differently: {paths}. "
            "See the summary of this run."
        )
    if report["unchanged"]:
        return None
    return (
        "::error title=No images to compare::"
        "Neither render left an image in these languages. Look at the render steps."
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("before", type=Path, help="the images before")
    parser.add_argument("after", type=Path, help="the images rendered anew")
    parser.add_argument("output", type=Path, help="where the report goes")
    parser.add_argument("--languages", default="en,de")
    parser.add_argument(
        "--restore",
        action="store_true",
        help="put back the file before of an image that looks the same",
    )
    parser.add_argument(
        "--twice",
        action="store_true",
        help="the folders hold two renders of the same code: fail when they differ",
    )
    parser.add_argument(
        "--reference",
        choices=sorted(REFERENCES),
        default="committed",
        help="what the images before are: those that main renders, or has committed",
    )
    arguments = parser.parse_args(argv)
    report = run(
        arguments.before,
        arguments.after,
        arguments.output,
        [language for language in arguments.languages.split(",") if language],
        restore=arguments.restore,
        every_pixel=arguments.twice,
        reference=arguments.reference,
    )
    if arguments.twice:
        text = twice_summary(report)
        (arguments.output / "summary.md").write_text(text)
        print(text)
        annotation = twice_annotation(report)
        if annotation is None:
            return 0
        print(annotation)
        return 1
    print(summary(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
