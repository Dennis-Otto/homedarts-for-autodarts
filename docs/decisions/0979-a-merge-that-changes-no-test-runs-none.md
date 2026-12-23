---
description: "Why a push to main runs no end-to-end test once the check e2e of its pull request passed, also when that pull request had to run none."
---

# Run no end-to-end test after a merge whose pull request passed the check for them

- Status: accepted
- Date: 2026-12-23

## Context

Since [0967](0967-a-push-to-main-repeats-no-end-to-end-test.md), a push to `main` repeats no end-to-end test that passed for the same files in its pull request. It still ran those that the pull request skipped, because it changed nothing that they use: a net for a change from outside the list of [0010](0010-end-to-end-tests-behind-one-check.md) that breaks a test all the same.

More than half of the merges change only the documentation, other workflows or updates of tools. Each of them started 8 jobs on `main`, and the pull requests of all repositories of the account waited for these runners, 20 in all. The net caught nothing: a test that such a merge breaks fails in the night as well, which tests `main` in full, and the list itself is held by `tests/test_consistency.py`, which fails when a test mounts or reads a file that the list misses.

## Options

1. Keep the net: 8 jobs for each merge that changes no test, for a finding that comes a few hours later anyway.
2. Run only the scenario after such a merge: half of the runners for half of the net.
3. Let the push run nothing once the check `e2e` of the pull request passed for the same files.

## Decision

Option 3. `e2e` passes only when every test passed that had to run, so it says all that the push has to know: *changes* compares the trees as before and asks for this one check. When in doubt, as before, everything runs: a push without a pull request, one whose files differ from those of its head, and one for which the API doesn't answer.

## Consequences

A merge of the documentation gives its runners back within a minute, and a merge of the integration does as before. What breaks a test from outside the list shows in the night, at most a day after its merge, and an issue names it. A file that turns out to break a test belongs on the list.
