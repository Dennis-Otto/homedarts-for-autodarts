---
description: "Why a push to main skips the end-to-end tests that its pull request passed for the same files, and why the scenarios of the CI share one runner."
---

# Repeat no end-to-end test after the merge that its pull request passed for the same files

- Status: accepted; since [0979](0979-a-merge-that-changes-no-test-runs-none.md), a push runs none of them once the check `e2e` of its pull request passed
- Date: 2026-12-22

## Context

Every push to `main` ran all end-to-end tests ([0010](0010-end-to-end-tests-behind-one-check.md)): 13 jobs and about 29 minutes of runners for every merge, and as much for its pull request before. `main` takes only a pull request that is up to date with it, so the squashed commit of the merge has the tree of files of the head that the checks of the pull request tested, byte for byte: so it was in each of the last eight merges, and in none of them could the second run find anything that the first one couldn't. The jobs of all repositories of the account share 20 runners, and on a busy day a job waited almost an hour for one.

Half of the minutes of a job went into its runner: Harden-Runner, the images of Home Assistant and the browser, and the start of the demo. The four jobs of the scenario waited for most of the rest, for the timers of the integration after a lost connection.

## Options

1. Keep the run after the merge: it finds only what a runner does by chance, which the nightly run finds as well.
2. Leave out the push altogether: a change from outside the list of what the tests use, which its pull request skipped, would show only in the night.
3. Compare the tree of the commit with that of the head of its pull request, and skip the jobs that ran and passed there.
4. Run the oldest supported Home Assistant only at night: a third of the minutes, but a pull request could break it unnoticed.

## Decision

Option 3. The job *changes* asks the API for the pull request of the commit, both trees and the results of the checks `e2e`, `scenario` and `live demo` of the head. Only a job that ran and passed is skipped; one that the pull request skipped runs, as 0010 decided. When in doubt, such as when the API fails, everything runs.

The four scenarios run side by side on one runner (`tests/e2e/scenarios.sh`), and the browser test takes two runners for each Home Assistant instead of three, without a second browser beside Safari. So every pull request still runs every test, in 8 jobs instead of 13.

## Consequences

A merge gives its runners back to the pull requests that wait. The badge of the workflow is green after such a push without a test of its own; the nightly run tests `main` in full. A test that fails by chance shows less often. The names of the jobs *scenario* and *live demo* are now part of the decision: `tests/test_e2e_workflow.py` fails when *changes* asks for others.

A scenario that fails repeats all four when the job runs again, and its lines are among those of the others, each marked with its setup.
