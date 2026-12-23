"""The key of the images that a job of the visual check renders, and the images of
an earlier run with the same key that it takes instead.

Two renders of the same files make the same images, byte for byte
(docs/development.md#the-same-images-in-every-run). So the key of a group of a
language is a SHA-256 over the Git objects of every file that the render reads, the
files below INPUTS other than SKIPPED, with the language and the group, and the job
keeps its images as the artifact rendered-<language>-<group>-<key>. Before it
renders, the job looks for that artifact among the earlier runs of this repository.
It takes the images of the newest one that a run of the visual check kept, from a
branch of this repository: never one of a fork, whose pull request runs the visual
check with workflows and images of its own making. So a pull request that "Update
branches" brings up to date with main without a change of what its images are
rendered from renders nothing anew. The screenshot bot of the blueprint
(screenshot-bot.yml) renders every group itself, as a shard of
scripts/screenshots.sh.

The images that main renders come the same way. The job that compares the images of a
pull request takes them by the keys of main, so that it lists what the pull request
changes and nothing that main changed before it: the images in docs/images fall behind
main until the pull request of the screenshot bot merges. main got each of its commits
from a pull request that was up to date with it, whose visual check rendered the same
files, and a commit that changes no file of the key keeps the images of the one
before.

    python3 tests/e2e/render_key.py key en 2    the key of the second group in English
    python3 tests/e2e/render_key.py find en 2   the name of the artifact and the run
                                               whose images the job takes, for the
                                               step outputs
    python3 tests/e2e/render_key.py main en 4 DIR
                                               takes the images that main, checked out
                                               in DIR, renders for the four groups in
                                               English into artifacts/main-en-<group>/

find looks only with REUSE=true, which the visual check sets for pull requests: a run
on demand renders anew, and catches what changed outside the repository, such as
the icons from brands.home-assistant.io. When the artifacts can't be looked up, the
job renders anew as well.
"""

from __future__ import annotations

import hashlib
import http.client
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS = Path(__file__).resolve().parent / "artifacts"
# Raise it when the same files render other images, such as when the step that
# renders them in the visual check changes (tests/test_render_key.py pins that step).
FORMAT = 1
# What the render reads: the integration with its cards and its manifest, the
# blueprints that the demo shows, the screenshot tool with the demo, the compose
# files with the digests of Home Assistant and Playwright, and the recordings of the
# simulated Board Manager.
INPUTS = (
    "blueprints/automation/homedarts",
    "custom_components/homedarts",
    "tests/e2e",
    "tests/fixtures/board_manager",
)
# The files below INPUTS that no render reads, as the paths of the visual check and
# of the screenshot bot (.github/screenshots-paths.txt) skip them: what only the
# release of the integration carries, as Home Assistant reads its texts from the
# translations and the quality scale from the manifest, the browser test, the
# end-to-end test and their notes.
SKIPPED = frozenset(
    {
        "custom_components/homedarts/LICENSE",
        "custom_components/homedarts/LICENSE-MIT",
        "custom_components/homedarts/quality_scale.yaml",
        "custom_components/homedarts/strings.json",
        "tests/e2e/README.md",
        "tests/e2e/accessibility-baseline.toml",
        "tests/e2e/browser.py",
        "tests/e2e/browser.sh",
        "tests/e2e/configuration.yaml",
        "tests/e2e/run.sh",
        "tests/e2e/scenarios.sh",
        "tests/e2e/shards.py",
        "tests/fixtures/board_manager/README.md",
    }
)
# The manifest, of which the demo shows the major version alone (major_version of
# frozen/sitecustomize.py): a release writes the next version into it and renders the
# same images, so its commit keeps the key of the one before.
MANIFEST = "custom_components/homedarts/manifest.json"
# The workflows whose images a job takes.
WORKFLOWS = frozenset({".github/workflows/visual.yml"})
# How many artifacts with the key the job looks at, newest first, before it renders.
CANDIDATES = 5
# The seconds that one answer of the API may take.
TIMEOUT = 30
# The seconds that the download of the images of a group may take: about five MB.
DOWNLOAD = 90
LANGUAGE = re.compile(r"[a-z]{2}")
GROUP = re.compile(r"[1-9][0-9]*")


def files(root: Path = ROOT) -> list[tuple[str, str, str]]:
    """Every file of the commit checked out that a render reads, as its path, its
    mode and its Git object, in the order of Git."""
    listing = subprocess.run(
        ["git", "ls-tree", "-r", "-z", "--full-tree", "HEAD", "--", *INPUTS],
        cwd=root,
        capture_output=True,
        check=True,
    ).stdout.decode("utf-8")
    found = []
    for entry in filter(None, listing.split("\0")):
        about, path = entry.split("\t", 1)
        mode, _, blob = about.split(" ")
        if path not in SKIPPED:
            found.append((path, mode, blob))
    return found


def shown_manifest(blob: str, root: Path) -> str:
    """A SHA-256 over the manifest as the demo reads it, with the major version of the
    integration alone, in place of its Git object."""
    content = subprocess.run(
        ["git", "cat-file", "blob", blob], cwd=root, capture_output=True, check=True
    ).stdout
    manifest = json.loads(content)
    manifest["version"] = str(manifest["version"]).split(".", 1)[0]
    return hashlib.sha256(json.dumps(manifest).encode()).hexdigest()


def key(language: str, group: str, root: Path = ROOT) -> str:
    """The key of the images of a group of a language, rendered from the commit
    checked out."""
    digest = hashlib.sha256(f"{FORMAT}\n{language}\n{group}\n".encode())
    for path, mode, blob in files(root):
        if path == MANIFEST:
            blob = shown_manifest(blob, root)
        digest.update(f"{mode} {blob} {path}\n".encode())
    return digest.hexdigest()


def api(path: str) -> Any:
    """The answer of GitHub's API to a GET of a path, with the token of the job."""
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    base = os.environ.get("GITHUB_API_URL", "https://api.github.com")
    with urlopen(Request(f"{base}/{path}", headers=headers), timeout=TIMEOUT) as answer:
        return json.load(answer)


def candidates(artifacts: list[dict], name: str, repository_id: int) -> list[dict]:
    """The artifacts of a name that a run of this repository kept from a branch of
    this repository and that haven't expired, newest first."""
    found = []
    for artifact in artifacts:
        run = artifact.get("workflow_run") or {}
        if (
            artifact.get("name") == name
            and not artifact.get("expired", True)
            and run.get("repository_id") == repository_id
            and run.get("head_repository_id") == repository_id
        ):
            found.append(artifact)
    return sorted(found, key=lambda artifact: artifact["created_at"], reverse=True)


def trusted(run: dict, repository_id: int) -> bool:
    """Whether a run is one of the visual check of this repository, for a branch of
    this repository and not of a fork."""
    # GitHub may add the ref that the workflow came from: path@ref.
    return (
        (run.get("path") or "").partition("@")[0] in WORKFLOWS
        and (run.get("repository") or {}).get("id") == repository_id
        and (run.get("head_repository") or {}).get("id") == repository_id
    )


def earlier(name: str, repository: str, repository_id: int) -> dict | None:
    """The newest run that kept images of the name and whose images a job takes."""
    listing = api(
        f"repos/{repository}/actions/artifacts?name={quote(name)}&per_page=100"
    )
    found = candidates(listing.get("artifacts", []), name, repository_id)
    for artifact in found[:CANDIDATES]:
        run = api(f"repos/{repository}/actions/runs/{artifact['workflow_run']['id']}")
        if trusted(run, repository_id):
            return run
    return None


def emit(variable: str, text: str) -> None:
    """Append text to the file that an environment variable of the runner names,
    such as the outputs of the step, or print it without one."""
    target = os.environ.get(variable)
    if target:
        with open(target, "a", encoding="utf-8") as file:
            file.write(text)
    else:
        print(text, end="")


def find(language: str, group: str) -> None:
    """The name of the artifact of the images, and the run whose images the job
    takes instead of rendering them, as the outputs name and run-id of the step,
    with a note in its summary."""
    name = f"rendered-{language}-{group}-{key(language, group)}"
    outputs = f"name={name}\n"
    if os.environ.get("REUSE") != "true":
        note = (
            "Rendered anew, as every run on demand does: it also catches what"
            " changed outside the repository, such as the icons of Home"
            " Assistant's other integrations."
        )
    else:
        repository = os.environ["GITHUB_REPOSITORY"]
        try:
            run = earlier(name, repository, int(os.environ["GITHUB_REPOSITORY_ID"]))
        # Any answer the lookup can't read, such as a connection that drops
        # mid-answer or an answer of an unexpected shape, ends in a fresh render.
        except (
            OSError,
            ValueError,
            http.client.HTTPException,
            KeyError,
            TypeError,
            AttributeError,
        ) as error:
            print(
                "::warning::The images of earlier runs can't be looked up"
                f" ({error}), so the job renders them anew."
            )
            note = f"Rendered anew: the images of earlier runs can't be looked up ({error})."
        else:
            if run is None:
                note = (
                    "Rendered anew: no earlier run of the visual check from a"
                    " branch of this repository kept images rendered from the same"
                    " files."
                )
            else:
                outputs += f"run-id={run['id']}\n"
                link = f"[{run['name']} #{run['run_number']}]({run['html_url']})"
                print(
                    f"::notice::Reused from run {run['id']} ({run['name']}"
                    f" #{run['run_number']}): it rendered these images from the same"
                    " files."
                )
                note = (
                    f"Reused from run {link}, which rendered these images from the"
                    " same files on its branch"
                    f" `{run['head_branch']}`, so the job didn't render them anew."
                )
    emit("GITHUB_OUTPUT", outputs)
    emit(
        "GITHUB_STEP_SUMMARY",
        f"### The images of group {group} ({language})\n\n{note}\n\n"
        f"The artifact of these images, named by the key of their files: `{name}`.\n\n",
    )


def images_of_main(language: str, group: str, folder: Path) -> str:
    """Take the images of a group that main, checked out in the folder, renders, from
    the run of the visual check that kept them, into the artifacts of the screenshot
    tool; a note of where they come from, or why they don't."""
    target = ARTIFACTS / f"main-{language}-{group}"
    shutil.rmtree(target, ignore_errors=True)
    # By the script of main itself: a pull request that changes how the key is
    # computed still finds the images under the key that main has.
    script = folder / "tests" / "e2e" / "render_key.py"
    try:
        found = subprocess.run(
            [sys.executable, str(script), "key", language, group],
            capture_output=True,
            encoding="utf-8",
            check=True,
        ).stdout.strip()
        name = f"rendered-{language}-{group}-{found}"
        repository = os.environ["GITHUB_REPOSITORY"]
        run = earlier(name, repository, int(os.environ["GITHUB_REPOSITORY_ID"]))
        if run is None:
            return "no run of the visual check kept them, or they expired"
        download = ["gh", "run", "download", str(run["id"]), "--repo", repository]
        subprocess.run(
            [*download, "--name", name, "--dir", str(target)],
            check=True,
            timeout=DOWNLOAD,
        )
    # As in find: whatever goes wrong, the images are compared with the committed ones.
    except (
        OSError,
        ValueError,
        http.client.HTTPException,
        subprocess.SubprocessError,
        KeyError,
        TypeError,
        AttributeError,
    ) as error:
        shutil.rmtree(target, ignore_errors=True)
        print(f"::warning::The images that main renders can't be taken ({error}).")
        return f"they can't be taken ({error})"
    return (
        f"from run [{run['name']} #{run['run_number']}]({run['html_url']}), on the"
        f" branch `{run['head_branch']}`"
    )


def main_images(language: str, groups: int, folder: Path) -> None:
    """Take the images that main renders for every group of a language, for the job
    that compares them, with a note of each in its summary."""
    notes = [
        f"- group {group}: {images_of_main(language, str(group), folder)}\n"
        for group in range(1, groups + 1)
    ]
    emit(
        "GITHUB_STEP_SUMMARY",
        f"### The images that main renders ({language})\n\n"
        "The images of this change are compared with them; those of a group that is"
        " missing here, with the committed ones.\n\n" + "".join(notes) + "\n",
    )


def main(arguments: list[str]) -> int:
    command, language, group, *folder = [*arguments, "", "", ""][:4]
    wanted = {"key": 3, "find": 3, "main": 4}.get(command)
    if (
        len(arguments) != wanted
        or not LANGUAGE.fullmatch(language)
        or not GROUP.fullmatch(group)
    ):
        print(
            "Usage: python3 tests/e2e/render_key.py key|find LANGUAGE GROUP, such as"
            " key en 2, or main LANGUAGE GROUPS FOLDER, such as main en 4 ../main",
            file=sys.stderr,
        )
        return 2
    if command == "key":
        print(key(language, group))
    elif command == "find":
        find(language, group)
    else:
        main_images(language, int(group), Path(folder[0]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
