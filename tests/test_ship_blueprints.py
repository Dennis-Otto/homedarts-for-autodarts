"""scripts/ship_blueprints.py copies the blueprints into the integration and keeps
the fingerprint of every version of each of them. A fingerprint never leaves the
file: without it, an unchanged earlier version would count as changed and would no
longer be updated."""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest
from homeassistant.util.yaml import parse_yaml

ROOT = Path(__file__).parents[1]
SPEC = importlib.util.spec_from_file_location(
    "ship_blueprints", ROOT / "scripts" / "ship_blueprints.py"
)
ship = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ship)

LIGHTS = "blueprint:\n  name: Lights\n  domain: automation\n"
CALLER = "blueprint:\n  name: Caller\n  domain: automation\n"


def fingerprint(text: str) -> str:
    return ship.fingerprint(parse_yaml(text))


@pytest.fixture
def repo(tmp_path, monkeypatch) -> Path:
    """A repository with two blueprints, an earlier shipped copy of one it no
    longer has, and the fingerprint of an earlier version of one of them."""
    source = tmp_path / ship.SOURCE
    source.mkdir(parents=True)
    (source / "lights.yaml").write_text(LIGHTS, encoding="utf-8")
    (source / "caller.yaml").write_text(CALLER, encoding="utf-8")
    shipped = tmp_path / "shipped"
    shipped.mkdir()
    (shipped / "gone.yaml").write_text(CALLER, encoding="utf-8")
    versions = tmp_path / "blueprint_versions.json"
    versions.write_text(json.dumps({"lights.yaml": ["earlier"]}), encoding="utf-8")
    monkeypatch.setattr(ship, "ROOT", tmp_path)
    monkeypatch.setattr(ship, "SHIPPED", shipped)
    monkeypatch.setattr(ship, "VERSIONS", versions)
    monkeypatch.setattr(sys, "argv", ["ship_blueprints.py"])
    return tmp_path


def versions(repo: Path) -> dict[str, list[str]]:
    return json.loads((repo / "blueprint_versions.json").read_text(encoding="utf-8"))


def test_ships_each_blueprint_and_keeps_every_known_version(repo, capsys):
    ship.main()
    assert sorted(path.name for path in (repo / "shipped").iterdir()) == [
        "caller.yaml",
        "lights.yaml",
    ]
    assert (repo / "shipped" / "lights.yaml").read_text(encoding="utf-8") == LIGHTS
    expected = {
        "caller.yaml": [fingerprint(CALLER)],
        "lights.yaml": ["earlier", fingerprint(LIGHTS)],
    }
    assert versions(repo) == expected
    assert (repo / "blueprint_versions.json").read_bytes() == (
        json.dumps(expected, indent=2) + "\n"
    ).encode()
    assert "Shipped 2 blueprints" in capsys.readouterr().out
    # Once more: each version still once.
    ship.main()
    assert versions(repo) == expected


def test_a_new_version_is_added_after_the_earlier_ones(repo):
    ship.main()
    newer = LIGHTS.replace("Lights", "Light show")
    (repo / ship.SOURCE / "lights.yaml").write_text(newer, encoding="utf-8")
    ship.main()
    assert versions(repo)["lights.yaml"] == [
        "earlier",
        fingerprint(LIGHTS),
        fingerprint(newer),
    ]


def test_starts_without_a_file_of_versions(repo):
    (repo / "blueprint_versions.json").unlink()
    ship.main()
    assert versions(repo)["lights.yaml"] == [fingerprint(LIGHTS)]


def git(root: Path, *arguments: str) -> None:
    subprocess.run(["git", *arguments], cwd=root, capture_output=True, check=True)


def commit(repo: Path, blueprints: dict[str, str | None]) -> None:
    """Commits the blueprints with these texts, and without the ones that are None."""
    for name, text in blueprints.items():
        path = repo / ship.SOURCE / name
        if text is None:
            path.unlink()
        else:
            path.write_text(text, encoding="utf-8", newline="\n")
    git(repo, "add", "--all", ship.SOURCE.as_posix())
    git(repo, "commit", "--quiet", "--message", "Change the blueprints")


@pytest.fixture
def committed(repo, monkeypatch) -> Path:
    """The repository in Git, with both blueprints in its first commit. The variables
    that point Git at another repository, such as GIT_DIR, which Git sets for its hooks
    in a worktree, are gone, so no commit lands in the one that runs the tests."""
    local = subprocess.run(
        ["git", "rev-parse", "--local-env-vars"],
        capture_output=True,
        encoding="utf-8",
        check=True,
    ).stdout
    for name in local.split():
        monkeypatch.delenv(name, raising=False)
    git(repo, "init", "--quiet", "--initial-branch=main")
    git(repo, "config", "user.name", "Test")
    git(repo, "config", "user.email", "test@example.com")
    git(repo, "config", "commit.gpgsign", "false")
    commit(repo, {"lights.yaml": LIGHTS, "caller.yaml": CALLER})
    return repo


def test_the_history_adds_every_version_in_git(committed, monkeypatch):
    newer = LIGHTS.replace("Lights", "Lichter für 180 🎯")
    commit(committed, {"lights.yaml": newer})
    # A change of another file, and a blueprint that is deleted and comes back.
    (committed / "README.md").write_text("Darts", encoding="utf-8")
    git(committed, "add", "README.md")
    git(committed, "commit", "--quiet", "--message", "Write a README")
    commit(committed, {"caller.yaml": None})
    commit(committed, {"caller.yaml": CALLER.replace("Caller", "Dart caller")})
    # The working tree holds one more version.
    newest = LIGHTS.replace("Lights", "Light show")
    (committed / ship.SOURCE / "lights.yaml").write_text(newest, encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["ship_blueprints.py", "--history"])
    ship.main()
    assert versions(committed) == {
        "caller.yaml": [
            fingerprint(CALLER),
            fingerprint(CALLER.replace("Caller", "Dart caller")),
        ],
        "lights.yaml": [
            fingerprint(LIGHTS),
            fingerprint(newer),
            "earlier",
            fingerprint(newest),
        ],
    }


def test_the_history_holds_a_version_that_only_a_merge_made(committed):
    git(committed, "switch", "--quiet", "--create", "side")
    side = LIGHTS.replace("Lights", "Side")
    commit(committed, {"lights.yaml": side})
    git(committed, "switch", "--quiet", "main")
    main = LIGHTS.replace("Lights", "Main")
    commit(committed, {"lights.yaml": main})
    git(committed, "merge", "--quiet", "--no-commit", "--strategy=ours", "side")
    merged = LIGHTS.replace("Lights", "Both")
    commit(committed, {"lights.yaml": merged})
    found = ship.history()["lights.yaml"]
    assert found[0] == fingerprint(LIGHTS)
    assert set(found[1:-1]) == {fingerprint(side), fingerprint(main)}
    assert found[-1] == fingerprint(merged)


def test_more_versions_need_no_more_processes_of_git(committed, monkeypatch):
    """One process for each version took a busy machine longer than the time limit
    of the test below."""
    calls = []
    run_git = ship._git

    def counted(*args: str, **kwargs: str) -> bytes:
        calls.append(args)
        return run_git(*args, **kwargs)

    monkeypatch.setattr(ship, "_git", counted)
    assert len(ship.history()["lights.yaml"]) == 1
    few = len(calls)
    for number in range(5):
        newer = LIGHTS.replace("Lights", f"Lights {number}")
        commit(committed, {"lights.yaml": newer, f"new_{number}.yaml": CALLER})
    calls.clear()
    assert len(ship.history()["lights.yaml"]) == 6
    assert len(calls) == few


def test_a_version_that_git_does_not_have_stops_the_history(committed):
    with pytest.raises(ValueError, match="not enough values"):
        ship._texts(["0" * 39 + "1"])


# Reads the history of the repository, which mutmut's copy has not.
@pytest.mark.mutation_unsafe
def test_no_version_of_a_blueprint_in_git_is_forgotten():
    known = json.loads(ship.VERSIONS.read_text(encoding="utf-8"))
    found = ship.history()
    assert found, "Git shows no version of any blueprint"
    for name in known:
        missing = set(found.get(name, [])) - set(known[name])
        assert not missing, (
            f"{name} lost fingerprints of earlier versions. "
            "Run python scripts/ship_blueprints.py --history"
        )
