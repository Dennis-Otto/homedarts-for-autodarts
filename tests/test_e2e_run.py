"""How tests/e2e/run.sh starts the scenario, and scenarios.sh every scenario of the CI
side by side, checked without Docker.

The scripts run here with a stand-in for docker that only notes what it is asked to do,
whose pull of the images fails as often as a test asks, as one does that the
registry cuts off with "unexpected EOF", and whose scenario hangs when a test asks,
until the containers go down.
"""

import os
import re
import shutil
import subprocess
import time
from pathlib import Path

import pytest

E2E = Path(__file__).parent / "e2e"

pytestmark = pytest.mark.skipif(
    shutil.which("bash") is None, reason="run.sh runs in bash"
)

# Notes every call; the first $PULL_FAILURES pulls fail, and with $HANG the scenario
# runs until the containers of its project go down after it, as a "down" stops its "exec", or until
# it is ended, which notes in $CALLS.ended how many calls came before. The scenario of a
# project named in $FAIL fails, and each notes its setup in $CALLS.setups.
DOCKER = """#!/usr/bin/env bash
printf '%s\\n' "$*" >> "$CALLS"
if [[ "$*" == *scenario.py* ]]; then
  echo "$3 $BOARD_MANAGER $E2E_PORT ${HOME_ASSISTANT_IMAGE:-default}" >> "$CALLS.setups"
  echo "Scenario phase of $3"
  if [[ -n "${FAIL:-}" && "$*" == *"$FAIL "* ]]; then exit 1; fi
fi
if [[ -n "${HANG:-}" && "$*" == *scenario.py* ]]; then
  trap 'wc -l < "$CALLS" > "$CALLS.ended"; exit 143' TERM
  while (($(grep -c -- "--project-name $3 .* down " "$CALLS") < 2)); do sleep 0.1 & wait "$!"; done
  exit 137
fi
if [[ "$*" == *" pull "* ]]; then
  failed=$(grep -c ' pull ' "$CALLS")
  if ((failed <= ${PULL_FAILURES:-0})); then
    echo "unexpected EOF" >&2
    exit 1
  fi
fi
"""


def run_sh(
    tmp_path: Path,
    pull_failures: int,
    command: list[str] | None = None,
    script: str = "run.sh",
    **env: str,
) -> tuple[subprocess.CompletedProcess[str], list[str]]:
    """Run run.sh, or another script, with the stand-in for docker, or a command that
    runs it as $RUN_SH; the result and the calls of docker."""
    docker = tmp_path / "docker"
    docker.write_text(DOCKER, encoding="utf-8", newline="\n")
    docker.chmod(0o755)
    calls = tmp_path / "calls"
    calls.touch()
    environment = {
        **os.environ,
        "DOCKER_BIN": str(docker),
        "CALLS": str(calls),
        "PULL_FAILURES": str(pull_failures),
        "E2E_PULL_PAUSE": "0",
        "RUN_SH": str(E2E / script),
        **env,
    }
    # Only what a test asks for, also in CI, whose job names the oldest Home Assistant.
    for name in (
        "E2E_ARTIFACTS",
        "KEEP_E2E",
        "HANG",
        "FAIL",
        "GITHUB_ACTIONS",
        "GITHUB_STEP_SUMMARY",
        "HOME_ASSISTANT_IMAGE",
        "OLDEST_HOME_ASSISTANT",
        "BOARD_MANAGER",
        "E2E_PORT",
        "E2E_PROJECT_NAME",
    ):
        if name not in env:
            environment.pop(name, None)
    result = subprocess.run(
        command or ["bash", str(E2E / script)],
        env=environment,
        capture_output=True,
        encoding="utf-8",
        check=False,
        timeout=20,
    )
    return result, calls.read_text(encoding="utf-8").splitlines()


def commands(calls: list[str]) -> list[str]:
    """What run.sh asked Compose to do, such as "pull" or "up", in its order."""
    return [call.split(" --file compose.yaml ", 1)[1].split()[0] for call in calls]


# What a failed run shows first: the containers, what they use of the CPU and the
# memory, and the end of the log of Home Assistant; then the logs of every container.
DIAGNOSIS = ["ps", "stats", "exec", "logs"]


@pytest.mark.parametrize("pull_failures", [0, 1, 2])
def test_the_scenario_starts_once_the_images_are_pulled(tmp_path, pull_failures):
    result, calls = run_sh(tmp_path, pull_failures)

    assert result.returncode == 0, result.stderr
    assert commands(calls) == [
        "down",
        *["pull"] * (pull_failures + 1),
        "up",
        "exec",
        "down",
    ]
    assert "pull --quiet --policy missing" in calls[1]
    assert result.stderr.count("trying again in 0 s") == pull_failures


def test_images_that_fail_to_pull_three_times_start_no_scenario(tmp_path):
    result, calls = run_sh(tmp_path, 3)

    assert result.returncode != 0
    # The logs of the failed run, as after any failure, and no scenario.
    assert commands(calls) == ["down", "pull", "pull", "pull", *DIAGNOSIS, "down"]
    assert calls[4].endswith(" ps --all")
    assert calls[5].endswith(" stats --no-stream")
    assert calls[6].endswith(" tail -n 300 /config/home-assistant.log")
    assert not any("scenario.py" in call for call in calls)
    assert result.stderr.count("trying again in 0 s") == 2
    assert "Pulling the images failed 3 times; nothing started" in result.stderr


def test_a_signal_stops_a_hung_scenario_with_the_logs_of_a_failed_run(tmp_path):
    # As GitHub stops a step of the workflow that runs out of time: the step runs
    # run.sh with exec, so that the signal reaches it, and run.sh shows its containers
    # while the scenario still hangs. Here SIGTERM, which GitHub sends 7.5 s after
    # SIGINT: bash starts a script in the background with SIGINT ignored.
    started = time.monotonic()
    result, calls = run_sh(
        tmp_path,
        0,
        [
            "bash",
            "-c",
            'bash "$RUN_SH" & run=$!\n'
            'until grep -q scenario.py "$CALLS"; do sleep 0.1; done\n'
            'kill -TERM "$run"\n'
            'wait "$run"',
        ],
        HANG="1",
    )

    assert result.returncode == 143, result.stderr
    assert time.monotonic() - started < 15
    assert "Stopped by SIGTERM; the state and the logs of the containers follow." in (
        result.stderr
    )
    assert commands(calls) == ["down", "pull", "up", "exec", *DIAGNOSIS, "down"]
    # The scenario that hung ended before the diagnosis, so nothing of the step
    # outlives it.
    ended = tmp_path / "calls.ended"
    assert int(ended.read_text(encoding="utf-8")) == 4


# scenarios.sh ------------------------------------------------------------------------

OLDEST = "example.org/home-assistant:2026.8.0@sha256:0123"


def setups(tmp_path: Path) -> list[str]:
    """The project, Board Manager, port and Home Assistant of every scenario that ran."""
    return sorted((tmp_path / "calls.setups").read_text("utf-8").splitlines())


def test_every_scenario_of_the_ci_runs_beside_the_others(tmp_path):
    result, calls = run_sh(
        tmp_path, 0, script="scenarios.sh", OLDEST_HOME_ASSISTANT=OLDEST
    )

    assert result.returncode == 0, result.stdout + result.stderr
    # Each on containers and a port of its own, so that none sees another.
    assert setups(tmp_path) == [
        "homedarts_e2e_1 1 18130 default",
        "homedarts_e2e_2 2 18131 default",
        "homedarts_e2e_3 2.1 18132 default",
        f"homedarts_e2e_4 2 18133 {OLDEST}",
    ]
    for number, name in enumerate(
        ("Board Manager 1", "Board Manager 2", "Board Manager 2.1"), 1
    ):
        assert f"[{name}] Scenario phase of homedarts_e2e_{number}\n" in result.stdout
        assert f"homedarts_e2e_{number}" in [
            call.split()[2] for call in calls if " down " in call
        ]
    assert "[Home Assistant 2026.8.0] Scenario phase of homedarts_e2e_4\n" in (
        result.stdout
    )
    # Both images come once, before the first scenario starts.
    pulls = [n for n, call in enumerate(calls) if "homedarts_e2e_pull " in call]
    assert len(pulls) == 2
    assert max(pulls) < min(n for n, call in enumerate(calls) if " up " in call)
    assert "failed" not in result.stdout


def test_without_an_oldest_home_assistant_the_board_managers_run_alone(tmp_path):
    result, _ = run_sh(
        tmp_path, 0, script="scenarios.sh", HOME_ASSISTANT_IMAGE="example.org/ha:beta"
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert [setup.split()[1:] for setup in setups(tmp_path)] == [
        ["1", "18130", "example.org/ha:beta"],
        ["2", "18131", "example.org/ha:beta"],
        ["2.1", "18132", "example.org/ha:beta"],
    ]


def test_a_scenario_that_fails_names_itself_and_lets_the_others_end(tmp_path):
    summary = tmp_path / "summary.md"
    result, _ = run_sh(
        tmp_path,
        0,
        script="scenarios.sh",
        OLDEST_HOME_ASSISTANT=OLDEST,
        FAIL="homedarts_e2e_4",
        E2E_ARTIFACTS=str(tmp_path / "artifacts"),
        GITHUB_ACTIONS="true",
        GITHUB_STEP_SUMMARY=str(summary),
    )

    assert result.returncode == 1
    assert len(setups(tmp_path)) == 4
    # The annotation begins its line, and comes after every line of the scenarios.
    command = f"HOME_ASSISTANT_IMAGE={OLDEST} BOARD_MANAGER=2 bash tests/e2e/run.sh"
    assert result.stdout.endswith(
        "The scenario failed on Home Assistant 2026.8.0. Its lines in the log begin with"
        f" [Home Assistant 2026.8.0]. Run it alone: {command}\n"
        "::error title=Scenario failed on Home Assistant 2026.8.0::The scenario failed"
        " on Home Assistant 2026.8.0; its lines in the log begin with [Home Assistant"
        " 2026.8.0] and name the phase. The artifact of this job keeps its logs. Run it"
        f" alone: {command}\n"
    )
    assert result.stdout.count("::error") == 1
    text = summary.read_text(encoding="utf-8")
    assert "### The scenario failed on Home Assistant 2026.8.0" in text
    assert f"~~~sh\n{command}\n~~~" in text
    # Its logs, in a folder of its own.
    kept = [path.name for path in (tmp_path / "artifacts").iterdir()]
    assert kept == ["home-assistant-2026.8.0"]


def test_images_that_never_come_start_no_scenario_at_all(tmp_path):
    result, calls = run_sh(tmp_path, 3, script="scenarios.sh")

    assert result.returncode != 0
    assert not (tmp_path / "calls.setups").exists()
    assert not any(" up " in call for call in calls)
    assert "Pulling the images failed 3 times; nothing started" in result.stderr


def test_a_signal_ends_every_scenario_with_its_diagnosis(tmp_path):
    # GitHub signals only scenarios.sh, which passes it on: each run.sh shows its
    # containers and takes them down before the job ends.
    result, calls = run_sh(
        tmp_path,
        0,
        [
            "bash",
            "-c",
            'bash "$RUN_SH" & run=$!\n'
            'until [[ -e "$CALLS.setups" && $(wc -l < "$CALLS.setups") == 3 ]]; do\n'
            "  sleep 0.1\n"
            "done\n"
            'kill -TERM "$run"\n'
            'wait "$run"',
        ],
        script="scenarios.sh",
        HANG="1",
    )

    assert result.returncode == 143, result.stdout + result.stderr
    for number in (1, 2, 3):
        project = f"compose --project-name homedarts_e2e_{number} "
        shown = commands([call for call in calls if call.startswith(project)])
        assert shown[-5:] == [*DIAGNOSIS, "down"]
    failed = re.findall(
        r"^The scenario failed on (.+) when SIGTERM stopped it\.", result.stdout, re.M
    )
    assert failed == ["Board Manager 1", "Board Manager 2", "Board Manager 2.1"]
