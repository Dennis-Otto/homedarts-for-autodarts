"""HACS installs the release package. How the build of a release makes, names and signs
it is the blueprint's, whose own tests hold its workflow: a test here that named a step
of it would fail with the update that changes the step."""

import json
from fnmatch import fnmatch
from pathlib import Path

ROOT = Path(__file__).parents[1]


def test_hacs_installs_the_release_package_of_the_integration():
    hacs = json.loads((ROOT / "hacs.json").read_text(encoding="utf-8"))
    (manifest,) = (ROOT / "custom_components").glob("*/manifest.json")
    domain = json.loads(manifest.read_text(encoding="utf-8"))["domain"]
    assert manifest.parent.name == domain == "homedarts"
    # Without zip_release, HACS takes the files of the repository, which nobody signed.
    # The build names the archive after filename, and HACS looks for that name.
    assert hacs["zip_release"] is True
    assert hacs["filename"] == f"{domain}.zip"


def test_the_release_package_carries_the_blueprints():
    """The integration installs the blueprints from its own folder, the content of
    the package, so no rule of .gitattributes may leave them out of the archive."""
    integration = Path("custom_components", "homedarts")
    shipped = [
        path.relative_to(ROOT).as_posix()
        for path in (ROOT / integration / "blueprints").rglob("*.yaml")
    ]
    assert len(shipped) == len(list((ROOT / "blueprints").rglob("*.yaml")))
    shipped.append((integration / "blueprint_versions.json").as_posix())
    attributes = (ROOT / ".gitattributes").read_text(encoding="utf-8").splitlines()
    for line in attributes:
        if "export-ignore" in line.split()[1:]:
            pattern = line.split()[0]
            assert not [
                path
                for path in shipped
                if fnmatch(path, pattern) or fnmatch(Path(path).name, pattern)
            ], line
