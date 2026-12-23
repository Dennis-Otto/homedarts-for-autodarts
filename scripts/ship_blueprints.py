"""Ship the blueprints with the integration, after a change of one of them.

Copies blueprints/automation/homedarts/ into the integration, whose release
package carries it, and adds the fingerprint of each blueprint to
custom_components/homedarts/blueprint_versions.json. With the fingerprints of
every earlier version, the integration recognises a blueprint nobody changed and
brings it up to date (custom_components/homedarts/shipped_blueprints.py).

    python scripts/ship_blueprints.py
    python scripts/ship_blueprints.py --history   # also every version in Git

tests/test_shipped_blueprints.py fails until it has run.
"""

from __future__ import annotations

import argparse
import io
import json
import shutil
import subprocess
import sys
from collections.abc import Iterable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path("blueprints", "automation", "homedarts")
sys.path.insert(0, str(ROOT))

from homeassistant.util.yaml import parse_yaml  # noqa: E402

from custom_components.homedarts.shipped_blueprints import (  # noqa: E402
    SHIPPED,
    VERSIONS,
    fingerprint,
)


def _git(*args: str, stdin: str = "") -> bytes:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, input=stdin.encode()
    ).stdout


def _texts(blobs: Iterable[str]) -> dict[str, str]:
    """The text of each blob of Git."""
    answer = io.BytesIO(
        _git("cat-file", "--batch", stdin="".join(f"{blob}\n" for blob in blobs))
    )
    texts = {}
    # "<blob> blob <size>", the text and a line break, for each. A blob that Git
    # doesn't have gets "<blob> missing", which stops here.
    for header in answer:
        blob, _, size = header.decode().split()
        texts[blob] = answer.read(int(size)).decode("utf-8")
        answer.readline()
    return texts


def history() -> dict[str, list[str]]:
    """The fingerprints of the versions of each blueprint on this branch, oldest first.

    Git reads them all in two processes: with one for each blueprint and one for each
    of its versions, a busy machine took longer than the time limit of a test.
    """
    log = _git(
        "log",
        "--reverse",
        "--format=",
        "--raw",
        "--no-abbrev",
        "--no-renames",
        "--diff-merges=first-parent",
        "HEAD",
        "--",
        SOURCE.as_posix(),
    ).decode()
    versions = []
    for line in log.splitlines():
        # ":<mode before> <mode> <blob before> <blob> <status>", a tab and the path.
        change, path = line.split("\t")
        *_, blob, status = change.split()
        if status != "D":
            versions.append((Path(path).name, blob))
    texts = _texts(dict.fromkeys(blob for _, blob in versions))
    found: dict[str, list[str]] = {}
    for name, blob in versions:
        found.setdefault(name, []).append(fingerprint(parse_yaml(texts[blob])))
    return found


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--history", action="store_true", help="add every version in Git as well"
    )
    args = parser.parse_args()
    names = sorted(path.name for path in (ROOT / SOURCE).glob("*.yaml"))
    SHIPPED.mkdir(parents=True, exist_ok=True)
    for path in SHIPPED.glob("*.yaml"):
        if path.name not in names:
            path.unlink()
    known: dict[str, list[str]] = (
        json.loads(VERSIONS.read_text(encoding="utf-8")) if VERSIONS.exists() else {}
    )
    earlier = history() if args.history else {}
    versions: dict[str, list[str]] = {}
    for name in names:
        shutil.copyfile(ROOT / SOURCE / name, SHIPPED / name)
        found = earlier.get(name, []) + known.get(name, [])
        found.append(fingerprint(parse_yaml((ROOT / SOURCE / name).read_text("utf-8"))))
        # Each version once, at its first appearance.
        versions[name] = list(dict.fromkeys(found))
    VERSIONS.write_text(
        json.dumps(versions, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"Shipped {len(names)} blueprints with the integration.")


if __name__ == "__main__":
    main()
