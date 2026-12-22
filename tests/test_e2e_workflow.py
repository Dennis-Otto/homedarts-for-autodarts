"""The Docker E2E runs for a pull request only when it can change a result, and its
one required check, e2e, passes only when every test that had to run passed.

The steps of e2e.yml run here as GitHub runs them, in bash with a stand-in for gh
that answers as the API does, through the same jq filter."""

import ast
import importlib.util
import json
import os
import re
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).parents[1]
WORKFLOW = yaml.safe_load(
    (ROOT / ".github" / "workflows" / "e2e.yml").read_text(encoding="utf-8")
)
JOBS = WORKFLOW["jobs"]

pytestmark = pytest.mark.skipif(
    shutil.which("bash") is None, reason="the steps run in bash"
)
# The runners of GitHub have jq; gh applies --jq with the same language.
needs_jq = pytest.mark.skipif(
    shutil.which("jq") is None, reason="the steps filter with jq"
)

# The steps of the jobs that decide nothing.
OTHER_STEPS = {
    "Explain the failure",
    "Make sure that Harden-Runner blocks",
    "Wait until Harden-Runner has removed Docker",
    "Wait until Harden-Runner lets the hosts through",
}

# gh answers with the pages of the API, or with the file named after the path that it is
# asked for, filtered by the --jq of the call. It fails for $GH_FAILS, a part of the
# call, or 1 for every one.
GH = """#!/usr/bin/env bash
printf '%s\\n' "$*" >> "$CALLS"
if [[ -n "${GH_FAILS:-}" && ("$GH_FAILS" == 1 || "$*" == *"$GH_FAILS"*) ]]; then
  echo "HTTP 502: Bad Gateway" >&2
  exit 1
fi
filter="${@: -1}"
answer="$PAGES/${2//[\\/?=]/_}.answer"
if [[ -e "$answer" ]]; then
  jq -r "$filter" "$answer"
  exit
fi
for page in "$PAGES"/*.json; do
  jq -r "$filter" "$page"
done
"""


def run_step(
    tmp_path: Path, job: str, env: dict[str, str]
) -> tuple[subprocess.CompletedProcess[str], dict[str, str], str, str]:
    """Run the step of a job; the result, its outputs, its summary and the calls of gh.
    The step of the PR coach after a failure only explains it (tests/test_pr_coach.py),
    and three others make sure that Harden-Runner blocks and wait for it
    (tests/test_workflow_network.py)."""
    (run,) = [
        step["run"]
        for step in JOBS[job]["steps"]
        if "run" in step and step.get("name") not in OTHER_STEPS
    ]
    (tmp_path / "step.sh").write_text(run, encoding="utf-8", newline="\n")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    gh = bin_dir / "gh"
    gh.write_text(GH, encoding="utf-8", newline="\n")
    gh.chmod(0o755)
    files = {name: tmp_path / name for name in ("output", "summary", "calls")}
    for path in files.values():
        path.touch()
    environment = {
        **os.environ,
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        "GITHUB_OUTPUT": str(files["output"]),
        "GITHUB_STEP_SUMMARY": str(files["summary"]),
        "CALLS": str(files["calls"]),
        "PAGES": str(tmp_path / "pages"),
        **env,
    }
    # As GitHub runs a step of `shell: bash`, the default of every step of e2e.yml.
    result = subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", "step.sh"],
        cwd=tmp_path,
        env=environment,
        capture_output=True,
        encoding="utf-8",
        check=False,
        timeout=20,
    )
    outputs = dict(
        line.split("=", 1)
        for line in files["output"].read_text(encoding="utf-8").splitlines()
    )
    return (
        result,
        outputs,
        files["summary"].read_text(encoding="utf-8"),
        files["calls"].read_text(encoding="utf-8"),
    )


def test_the_steps_run_in_the_shell_of_these_tests():
    # Without `shell: bash`, GitHub runs `bash -e {0}`: no pipefail, so a gh that
    # fails inside a pipeline would pass here and go unnoticed in CI.
    assert WORKFLOW["defaults"]["run"]["shell"] == "bash"
    tested = [JOBS["changes"], JOBS["gate"]]
    assert not any("defaults" in job for job in tested)
    assert not any("shell" in step for job in tested for step in job["steps"])


def decide(
    tmp_path: Path, pages: list[list[dict[str, str]]], **env: str
) -> tuple[str, str, str]:
    """Whether the Home Assistant tests have to run, with the summary and the calls
    of gh. The decision for the live demo goes to the file "demo" of tmp_path."""
    (tmp_path / "pages").mkdir(exist_ok=True)
    for number, page in enumerate(pages):
        (tmp_path / "pages" / f"{number}.json").write_text(
            json.dumps(page), encoding="utf-8"
        )
    event = {
        "GH_REPO": "o/r",
        "EVENT": "pull_request",
        "NUMBER": "7",
        "CHANGED": str(sum(map(len, pages))),
        "COMMIT": "merged",
    }
    result, outputs, summary, calls = run_step(tmp_path, "changes", event | env)
    assert result.returncode == 0, result.stderr
    (tmp_path / "demo").write_text(outputs["demo"], encoding="utf-8")
    return outputs["run"], summary, calls


def demo_decision(tmp_path: Path) -> str:
    """Whether the live demo has to run, as the last call of decide() found."""
    return (tmp_path / "demo").read_text(encoding="utf-8")


def changed(*names: str) -> list[list[dict[str, str]]]:
    return [[{"filename": name, "status": "modified"} for name in names]]


@pytest.mark.parametrize("event", ["schedule", "workflow_dispatch"])
def test_the_night_and_a_manual_run_test_everything(tmp_path, event):
    run, summary, calls = decide(tmp_path, [], EVENT=event, NUMBER="", CHANGED="")

    assert run == "true"
    assert demo_decision(tmp_path) == "true"
    assert f"A run of {event} tests everything." in summary
    assert calls == ""


# The checks of a pull request that ran every test, and passed.
PASSED = {
    "e2e": [("github-actions", "success")],
    "scenario": [("github-actions", "success")],
    "live%20demo": [("github-actions", "success")],
}


def pushed(
    tmp_path: Path,
    head_tree: str = "tree",
    merged_at: str | None = "2026-12-22T10:00:00Z",
    checks: dict[str, list[tuple[str, str | None]]] | None = None,
    **env: str,
) -> tuple[str, str, str]:
    """The decision for a push of the commit "merged", which GitHub links with the pull
    request #7 of the head "head", with these results of its checks by their names."""
    folder = tmp_path / "pages"
    answers: dict[str, object] = {
        "git/commits/merged": {"tree": {"sha": "tree"}},
        "git/commits/head": {"tree": {"sha": head_tree}},
        "commits/merged/pulls": [
            {"number": 7, "merged_at": merged_at, "head": {"sha": "head"}}
        ],
    }
    for name, results in (PASSED | (checks or {})).items():
        answers[f"commits/head/check-runs?check_name={name}"] = {
            "check_runs": [
                {"app": {"slug": app}, "conclusion": conclusion}
                for app, conclusion in results
            ]
        }
    folder.mkdir()
    for path, answer in answers.items():
        name = re.sub(r"[/?=]", "_", f"repos/o/r/{path}")
        (folder / f"{name}.answer").write_text(json.dumps(answer), encoding="utf-8")
    return decide(tmp_path, [], EVENT="push", NUMBER="", CHANGED="", **env)


@needs_jq
def test_a_push_of_the_files_that_its_pull_request_tested_skips_the_tests(tmp_path):
    # main takes only a pull request that is up to date with it, so the squash has the
    # files of its head, and every job would run once more on what just passed.
    run, summary, calls = pushed(tmp_path)

    assert run == "false"
    assert demo_decision(tmp_path) == "false"
    assert "The pull request #7 tested the very files of this commit" in summary
    assert calls.splitlines()[0].startswith("api repos/o/r/git/commits/merged ")


@needs_jq
@pytest.mark.parametrize(
    ("skipped", "run", "demo"),
    [
        # Only the live demo had to run for the pull request, or everything but it.
        ("scenario", "true", "false"),
        ("live%20demo", "false", "true"),
    ],
)
def test_a_push_runs_what_its_pull_request_skipped(tmp_path, skipped, run, demo):
    # A change outside the list of what the tests use may still break them: the push
    # finds it, as the decision 0967 says.
    checks = {skipped: [("github-actions", "skipped")]}
    decided, summary, _ = pushed(tmp_path, checks=checks)

    assert (decided, demo_decision(tmp_path)) == (run, demo)
    assert f"The Home Assistant tests run: {run}. The live demo runs: {demo}." in (
        summary
    )


@needs_jq
@pytest.mark.parametrize(
    "difference",
    [
        # A merge that brought in more than the head had, past the rules of main.
        {"head_tree": "other"},
        # A pull request that only holds the commit, such as one into another branch.
        {"merged_at": None},
        {"checks": {"e2e": []}},
        {"checks": {"e2e": [("github-actions", "failure")]}},
        {"checks": {"e2e": [("github-actions", None)]}},
        {
            "checks": {
                "e2e": [("github-actions", "success"), ("github-actions", "failure")]
            }
        },
        # A check of the same name from another app says nothing about these tests.
        {"checks": {"e2e": [("another-app", "success")]}},
        # A pull request of the documentation alone, which ran no test.
        {
            "checks": {
                "scenario": [("github-actions", "skipped")],
                "live%20demo": [("github-actions", "skipped")],
            }
        },
        {"GH_FAILS": "1"},
        {"GH_FAILS": "/pulls"},
        {"GH_FAILS": "git/commits/head"},
        {"GH_FAILS": "check-runs"},
    ],
    ids=str,
)
def test_any_other_push_tests_everything(tmp_path, difference):
    run, summary, _ = pushed(tmp_path, **difference)

    assert run == "true"
    assert demo_decision(tmp_path) == "true"
    assert "A run of push tests everything." in summary


def test_the_push_asks_for_the_names_of_the_jobs():
    # A job under another name would never count as passed, and every push would run it.
    (step,) = [step for step in JOBS["changes"]["steps"] if step.get("id") == "files"]
    asked = re.findall(r'passed "\$head" ([\w%-]+)', step["run"])
    names = {JOBS[job]["name"] for job in ("gate", "scenario", "live-demo")}
    assert {name.replace("%20", " ") for name in asked} == names


@needs_jq
@pytest.mark.parametrize(
    "names",
    [
        ("README.md", "README.de.md", "docs/development.md", "docs/images/en/x.png"),
        ("CHANGELOG.md", ".github/workflows/ci.yml", ".github/renovate.json5"),
        ("requirements-test.txt", "hacs.json", "tests/test_card.py"),
        # Only the package files of the root install axe-core.
        ("docs/package.json", "tests/frontend/package-lock.json"),
    ],
)
def test_a_pull_request_that_changes_nothing_the_tests_use_skips_them(tmp_path, names):
    run, summary, calls = decide(tmp_path, changed(*names))

    assert run == "false"
    assert demo_decision(tmp_path) == "false"
    assert "changes nothing that the tests run or mount; they are skipped" in summary
    assert "changes nothing that the live demo plays; it is skipped" in summary
    assert calls.startswith("api repos/o/r/pulls/7/files --paginate --jq ")


@needs_jq
@pytest.mark.parametrize(
    "name",
    [
        "custom_components/homedarts/sensor.py",
        "custom_components/homedarts/frontend/homedarts-card.js",
        "custom_components/homedarts/frontend/text/de.js",
        "blueprints/automation/homedarts/weekly_report.yaml",
        "tests/e2e/scenario.py",
        "tests/e2e/demo_progress.py",
        "tests/e2e/requirements-browser.txt",
        "tests/e2e/live_demo.py",
        # The double of the Board Manager answers like its recordings.
        "tests/fixtures/board_manager/2.0.0/system.json",
        "package.json",
        "package-lock.json",
        ".github/workflows/e2e.yml",
    ],
)
def test_a_pull_request_that_changes_what_the_tests_use_runs_them(tmp_path, name):
    run, summary, _ = decide(tmp_path, changed("README.md", name))

    assert run == "true"
    assert f"changes {name}, which the tests run or mount; they run." in summary


@needs_jq
@pytest.mark.parametrize(
    "name",
    [
        "docs/demo/demo.js",
        # The screenshot bot brings a new recording without a change of the code.
        "docs/demo/timeline.json",
        "docs/branding/icon.svg",
        "scripts/mkdocs_hooks.py",
    ],
)
def test_a_pull_request_that_changes_only_the_live_demo_runs_only_its_job(
    tmp_path, name
):
    run, summary, _ = decide(tmp_path, changed("README.md", name))

    assert run == "false"
    assert demo_decision(tmp_path) == "true"
    assert f"changes {name}, which the live demo plays; it runs." in summary


@needs_jq
@pytest.mark.parametrize(
    ("name", "demo"),
    [
        # The cards play in the live demo, the rest of the integration doesn't.
        ("custom_components/homedarts/frontend/homedarts-card.js", "true"),
        ("custom_components/homedarts/sensor.py", "false"),
        ("tests/e2e/live_demo.sh", "true"),
        # It pulls the image of the browser with pull_images of diagnose.sh.
        ("tests/e2e/diagnose.sh", "true"),
        ("tests/e2e/requirements-browser.txt", "true"),
        ("tests/e2e/scenario.py", "false"),
        ("tests/fixtures/board_manager/1.0.7/state.json", "false"),
        ("blueprints/automation/homedarts/weekly_report.yaml", "false"),
        ("package.json", "false"),
        (".github/workflows/e2e.yml", "true"),
    ],
)
def test_the_live_demo_runs_for_what_it_plays(tmp_path, name, demo):
    decide(tmp_path, changed("README.md", name))

    assert demo_decision(tmp_path) == demo


@needs_jq
def test_a_file_moved_away_from_the_tests_runs_them(tmp_path):
    moved = {
        "filename": "docs/old_sensor.py",
        "previous_filename": "custom_components/homedarts/old_sensor.py",
        "status": "renamed",
    }
    # The second page of the API: every page counts.
    run, _, _ = decide(tmp_path, [*changed("README.md"), [moved]])

    assert run == "true"


def test_unknown_files_run_the_tests(tmp_path):
    run, summary, calls = decide(tmp_path, changed("README.md"), GH_FAILS="1")

    assert run == "true"
    assert demo_decision(tmp_path) == "true"
    assert "The files of the pull request are unknown; the tests run." in summary
    assert calls.startswith("api repos/o/r/pulls/7/files")


def test_more_files_than_the_api_lists_run_the_tests(tmp_path):
    run, summary, calls = decide(tmp_path, changed("README.md"), CHANGED="3000")

    assert run == "true"
    assert demo_decision(tmp_path) == "true"
    assert "changes 3000 files, more than the API lists" in summary
    assert calls == ""


def needs(
    wanted: str,
    changes: str,
    scenario: str,
    browser: str = "",
    demo: str | None = None,
    live_demo: str = "",
) -> dict[str, str]:
    """The environment of the gate, as GitHub fills toJSON(needs): a matrix, such as
    the jobs of the browser test, has one result, which is failure when one of its
    jobs failed. Without their own, the browser and the live demo have the result of
    the scenario, and the live demo has the decision of the Home Assistant tests."""
    demo = wanted if demo is None else demo
    outputs = {"run": wanted, "demo": demo} if wanted else {}
    jobs = {
        "changes": {"result": changes, "outputs": outputs},
        "scenario": {"result": scenario, "outputs": {}},
        "browser": {"result": browser or scenario, "outputs": {}},
        "live-demo": {"result": live_demo or scenario, "outputs": {}},
    }
    return {"WANTED": wanted, "DEMO": demo, "NEEDS": json.dumps(jobs)}


@needs_jq
@pytest.mark.parametrize(
    ("wanted", "changes", "tests", "summary"),
    [
        ("true", "success", "success", "Every end-to-end test that had to run passed."),
        ("false", "success", "skipped", "none had to run"),
    ],
)
def test_the_required_check_passes_when_every_test_that_had_to_run_passed(
    tmp_path, wanted, changes, tests, summary
):
    result, _, written, _ = run_step(tmp_path, "gate", needs(wanted, changes, tests))

    assert result.returncode == 0, result.stdout + result.stderr
    assert f"- scenario: {tests}\n- browser: {tests}\n" in result.stdout
    assert summary in written


@needs_jq
def test_the_required_check_passes_when_only_the_live_demo_had_to_run(tmp_path):
    environment = needs("false", "success", "skipped", demo="true", live_demo="success")
    result, _, written, _ = run_step(tmp_path, "gate", environment)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "- live-demo: success\n" in result.stdout
    assert "Every end-to-end test that had to run passed." in written


@needs_jq
@pytest.mark.parametrize(
    ("wanted", "demo", "scenario", "live_demo"),
    [
        # The live demo had to run but was skipped, failed or was cancelled.
        ("false", "true", "skipped", "skipped"),
        ("false", "true", "skipped", "failure"),
        ("true", "true", "success", "cancelled"),
        # The Home Assistant tests had to run, the live demo not.
        ("true", "false", "skipped", "skipped"),
    ],
)
def test_the_required_check_judges_each_job_by_its_own_decision(
    tmp_path, wanted, demo, scenario, live_demo
):
    environment = needs(wanted, "success", scenario, demo=demo, live_demo=live_demo)
    result, _, _, _ = run_step(tmp_path, "gate", environment)

    assert result.returncode == 1
    assert "::error::An end-to-end test that had to run didn't pass" in result.stdout


@needs_jq
@pytest.mark.parametrize(
    ("wanted", "changes", "scenario", "browser"),
    [
        # The tests had to run but were skipped.
        ("true", "success", "skipped", ""),
        ("true", "success", "failure", ""),
        # A shard of the browser test failed, the scenario passed, or the other way.
        ("true", "success", "success", "failure"),
        ("true", "success", "failure", "success"),
        # A newer push, a person or the time limit cancelled them.
        ("true", "success", "cancelled", ""),
        ("true", "success", "success", "cancelled"),
        # Without a decision nothing may count as passed.
        ("", "failure", "skipped", ""),
        ("", "cancelled", "skipped", ""),
        ("false", "success", "failure", ""),
    ],
)
def test_the_required_check_fails_when_a_test_that_had_to_run_did_not_pass(
    tmp_path, wanted, changes, scenario, browser
):
    environment = needs(wanted, changes, scenario, browser)
    result, _, written, _ = run_step(tmp_path, "gate", environment)

    assert result.returncode == 1
    assert "::error::An end-to-end test that had to run didn't pass" in result.stdout
    browser = browser or scenario
    results = f"- changes: {changes}\n- scenario: {scenario}\n- browser: {browser}\n"
    assert results in written


def test_the_required_check_waits_for_every_test_of_a_pull_request():
    gate = JOBS["gate"]
    project = tomllib.loads(
        (ROOT / ".github" / "repository.project.toml").read_text(encoding="utf-8")
    )
    assert gate["name"] in project["branch"]["required_checks"]
    # A skipped job counts as passed, so the gate must never be skipped.
    assert gate["if"] == "always()"
    # Every job but the beta, which runs only at night and on demand.
    tests = {
        name
        for name, job in JOBS.items()
        if name != "gate" and "github.event_name == 'schedule'" not in job.get("if", "")
    }
    assert {"scenario", "browser", "live-demo"} <= tests
    assert set(gate["needs"]) == tests


# Time limits ----------------------------------------------------------------------

E2E = ROOT / "tests" / "e2e"
WATCHDOG_SPEC = importlib.util.spec_from_file_location(
    "e2e_watchdog", E2E / "watchdog.py"
)
assert WATCHDOG_SPEC is not None and WATCHDOG_SPEC.loader is not None
watchdog = importlib.util.module_from_spec(WATCHDOG_SPEC)
WATCHDOG_SPEC.loader.exec_module(watchdog)
# The workflows that run the scripts of tests/e2e, and the scripts that print the
# state of their containers when a signal stops them (tests/e2e/diagnose.sh).
TESTED_WORKFLOWS = ("e2e.yml", "visual.yml", "twice.yml")
DIAGNOSED = (
    "run.sh",
    "scenarios.sh",
    "browser.sh",
    "screenshots.sh",
    "live_demo.sh",
)


def long_steps() -> list[tuple[str, dict, dict]]:
    """Every step that runs a script of tests/e2e, as (where, its job, the step)."""
    found = []
    for name in TESTED_WORKFLOWS:
        workflow = yaml.safe_load(
            (ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8")
        )
        for key, job in workflow["jobs"].items():
            for step in job["steps"]:
                if re.search(r"bash tests/e2e/\S+\.sh", step.get("run", "")):
                    found.append((f"{name} {key}: {step['name']}", job, step))
    return found


def test_every_long_step_ends_at_its_own_limit_well_before_its_job():
    # GitHub cancels a job at its time limit, and then no step after it runs: no
    # artifact, no explanation. A step that runs out of its own time fails, and the
    # steps after it keep its logs and explain it, in the three minutes before the
    # job's limit.
    steps = long_steps()
    assert len(steps) >= 9
    for where, job, step in steps:
        assert "timeout-minutes" in step, f"{where} has no time limit of its own"
        assert step["timeout-minutes"] <= job["timeout-minutes"] - 3, where


def test_the_scripts_that_diagnose_a_signal_get_it_from_the_step():
    # With exec, the script itself is the process that GitHub signals when the step
    # runs out of time, not a shell that waits for it.
    for where, _, step in long_steps():
        script = step["run"].split("tests/e2e/", 1)[1].split()[0]
        if script in DIAGNOSED:
            assert step["run"] == f"exec bash tests/e2e/{script}", where
        source = (E2E / script).read_text(encoding="utf-8")
        assert ('. "${SCRIPT_DIR}/diagnose.sh"' in source) == (script in DIAGNOSED)


def assigned(source: str, name: str):
    """What a script assigns to a name at the level of its module, as a value."""
    for node in ast.parse(source).body:
        if (
            isinstance(node, ast.Assign)
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id == name
        ):
            return ast.literal_eval(node.value)
    raise AssertionError(f"{name} is not assigned")


def step_limit(workflow: str, script: str) -> int:
    """The shortest time limit, in seconds, of the steps of a workflow that run a
    script."""
    limits = [
        step["timeout-minutes"] * 60
        for where, _, step in long_steps()
        if where.startswith(f"{workflow} ") and f"tests/e2e/{script}" in step["run"]
    ]
    assert limits, (workflow, script)
    return min(limits)


def test_every_phase_of_the_scenario_runs_out_of_time_before_its_step():
    source = (E2E / "scenario.py").read_text(encoding="utf-8")
    default = assigned(source, "PHASE_BUDGET")
    budgets = [default] + [
        float(ast.literal_eval(keyword.value))
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "phase"
        for keyword in node.keywords
        if keyword.arg == "budget"
    ]
    assert len(budgets) > 1
    assert min(budgets) >= 120
    for script in ("run.sh", "scenarios.sh"):
        assert max(budgets) + watchdog.GRACE < step_limit("e2e.yml", script)


def test_every_section_of_the_screenshots_runs_out_of_time_before_its_step():
    source = (E2E / "screenshots.py").read_text(encoding="utf-8")
    default = assigned(source, "SECTION_BUDGET")
    budgets = assigned(source, "BUDGETS")
    sections = {section for group in assigned(source, "GROUPS") for section in group}
    assert set(budgets) <= sections
    assert default >= 120 and min(budgets.values()) > default
    limit = step_limit("visual.yml", "screenshots.sh")
    assert max(budgets.values()) + watchdog.GRACE < limit
