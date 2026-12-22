"""Every label that the issue forms, the pull request title check and the bots use is
defined in .github/labels.toml, which the issue assistant's Labels workflow applies.

The issue assistant's check in the Lint workflow covers the issue forms and its own
labels; this test covers the pull requests, the bots of the blueprint and the
translation bot.
"""

import re
import tomllib
from pathlib import Path, PurePosixPath

import yaml

ROOT = Path(__file__).parents[1]


def test_every_label_in_use_is_defined():
    labels = tomllib.loads((ROOT / ".github/labels.toml").read_text(encoding="utf-8"))
    defined = {label["name"] for label in labels["label"]}
    used = set()
    for path in (ROOT / ".github/ISSUE_TEMPLATE").glob("*.yml"):
        used |= set(yaml.safe_load(path.read_text("utf-8")).get("labels", []))
    titles = (ROOT / ".github/workflows/pull-request-title.yml").read_text("utf-8")
    used |= set(re.search(r"managed=\(([^)]*)\)", titles)[1].split())
    # The labels of the translation bot's issues.
    bot = (ROOT / "scripts/translations.mjs").read_text("utf-8")
    listed = re.search(r"^export const LABELS = \[(.*)\];$", bot, re.M)[1]
    bot_labels = set(re.findall(r'"([^"]+)"', listed))
    assert {"translations", "help wanted"} <= bot_labels
    used |= bot_labels
    # The release bot, the branch bot and Dependabot.
    used |= {"autorelease: pending", "autorelease: tagged", "merge-conflict"}
    used |= {"dependencies"}
    assert used <= defined, used - defined


def test_the_kinds_of_feature_requests_and_feedback_are_never_asked():
    labels = tomllib.loads((ROOT / ".github/labels.toml").read_text(encoding="utf-8"))
    asked = {
        label["name"]
        for label in labels["label"]
        if label["group"] == "type" and label.get("ask", True)
    }
    assert asked == {"bug", "question", "documentation", "compatibility", "maintenance"}


# What belongs to every area: the start of the integration, its constants and errors,
# the store and the readings of a board.
EVERY_AREA = {"__init__", "const", "errors", "runtime", "storage", "topics"}


def test_a_change_of_each_module_gets_the_label_of_its_area():
    """The Area labels workflow labels a pull request by its files: a module that
    .github/labeler.yml does not name leaves it without a label, and so does a
    pattern of a file that is gone."""
    rules = yaml.safe_load((ROOT / ".github/labeler.yml").read_text("utf-8"))
    labels = tomllib.loads((ROOT / ".github/labels.toml").read_text(encoding="utf-8"))
    areas = {label["name"] for label in labels["label"] if label["group"] == "area"}
    assert set(rules) == areas
    patterns = [
        pattern
        for (rule,) in rules.values()
        for (globs,) in [rule["changed-files"]]
        for pattern in globs["any-glob-to-any-file"]
    ]
    assert [pattern for pattern in patterns if not any(ROOT.glob(pattern))] == []
    folder = ROOT / "custom_components/homedarts"
    modules = [*folder.glob("*.py"), *folder.glob("*/*.py")]
    missing = {
        path.relative_to(folder).as_posix()
        for path in modules
        if path.parent != folder or path.stem not in EVERY_AREA
        if not any(
            PurePosixPath(path.relative_to(ROOT).as_posix()).full_match(pattern)
            for pattern in patterns
        )
    }
    assert missing == set()
