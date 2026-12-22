#!/usr/bin/env bash

# Run the scenario of run.sh on every Board Manager side by side, and on the oldest
# supported Home Assistant as well when OLDEST_HOME_ASSISTANT names its image, as the job
# "scenario" of e2e.yml does. A scenario mostly waits for the timers of the integration,
# so all of them on one machine take little longer than one. Each is a run.sh with a
# Compose project, a port and a folder of artifacts of its own, and each of its lines
# in the log begins with its name, such as [Board Manager 2.1].
# Every scenario runs to its end. Those that failed explain themselves last, with the
# command that runs each alone, in GitHub Actions also as an annotation of the job and
# in its summary.

set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
DOCKER_BIN="${DOCKER_BIN:-docker}"
PROJECT_NAME="${E2E_PROJECT_NAME:-homedarts_e2e}"
PORT="${E2E_PORT:-18130}"

# Each scenario: its name, its Board Manager and its Home Assistant, by default that of
# compose.yaml.
NAMES=("Board Manager 1" "Board Manager 2" "Board Manager 2.1")
BOARD_MANAGERS=(1 2 2.1)
IMAGES=("${HOME_ASSISTANT_IMAGE:-}" "${HOME_ASSISTANT_IMAGE:-}" "${HOME_ASSISTANT_IMAGE:-}")
if [[ -n "${OLDEST_HOME_ASSISTANT:-}" ]]; then
	version="${OLDEST_HOME_ASSISTANT%%@*}"
	NAMES+=("Home Assistant ${version##*:}")
	BOARD_MANAGERS+=(2)
	IMAGES+=("${OLDEST_HOME_ASSISTANT}")
fi

export DOCKER_BIN

# pull_images, label and a signal that stops the run as a failure.
# shellcheck source=tests/e2e/diagnose.sh
. "${SCRIPT_DIR}/diagnose.sh"

# The processes of the scenarios that run, by their place in NAMES, those that label
# their lines, and the scenarios that failed.
RUNS=()
LABELS=()
FAILED=()

# The command that runs a scenario alone.
alone() {
	local words=()
	if [[ -n "${IMAGES[$1]}" ]]; then words+=("HOME_ASSISTANT_IMAGE=${IMAGES[$1]}"); fi
	echo "${words[*]:+${words[*]} }BOARD_MANAGER=${BOARD_MANAGERS[$1]} bash tests/e2e/run.sh"
}

# What failed, in its own words: an annotation has to begin its line, so it comes from
# here and not from the labelled lines.
explain() {
	local name="${NAMES[$1]}" what command
	command="$(alone "$1")"
	what="The scenario failed on ${name}"
	if [[ -n "${STOPPED}" ]]; then what+=" when ${STOPPED} stopped it"; fi
	echo "${what}. Its lines in the log begin with [${name}]. Run it alone: ${command}"
	if [[ "${GITHUB_ACTIONS:-}" != true ]]; then return 0; fi
	echo "::error title=Scenario failed on ${name}::${what}; its lines in the log begin with [${name}] and name the phase. The artifact of this job keeps its logs. Run it alone: ${command}"
	if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
		printf '\n### %s\n\nIts lines in the log begin with [%s] and name the phase. The artifact of this job keeps its logs. Run it alone:\n\n~~~sh\n%s\n~~~\n\n' \
			"${what}" "${name}" "${command}" >>"${GITHUB_STEP_SUMMARY}" || true
	fi
}

cleanup() {
	status=$?
	trap - EXIT
	keep_cleaning
	end_background
	local run place
	# A signal reaches only this script: each scenario that still runs gets it from here,
	# shows its containers and removes them.
	for place in "${!RUNS[@]}"; do kill -TERM "${RUNS[${place}]}" 2>/dev/null || true; done
	for place in "${!RUNS[@]}"; do
		wait "${RUNS[${place}]}" 2>/dev/null || true
		FAILED+=("${place}")
	done
	# The last lines of every scenario before the explanations.
	for run in "${LABELS[@]}"; do wait "${run}" 2>/dev/null || true; done
	for place in "${FAILED[@]}"; do explain "${place}"; done
	exit "${status}"
}
trap cleanup EXIT

# Every image once, before anything starts, instead of once in each scenario.
cd "${SCRIPT_DIR}"
declare -A pulled=()
for place in "${!NAMES[@]}"; do
	image="${IMAGES[${place}]}"
	if [[ -n "${pulled["image ${image}"]:-}" ]]; then continue; fi
	pulled["image ${image}"]=1
	HOME_ASSISTANT_IMAGE="${image}" in_background pull_images "${DOCKER_BIN}" compose \
		--project-name "${PROJECT_NAME}_pull" --file compose.yaml pull --quiet --policy missing
done

for place in "${!NAMES[@]}"; do
	name="${NAMES[${place}]}"
	# The label outlives the scenario by its last line, and is waited for by its process.
	exec {lines}> >(label "${name}")
	LABELS+=("$!")
	folder="${name,,}"
	BOARD_MANAGER="${BOARD_MANAGERS[${place}]}" \
		HOME_ASSISTANT_IMAGE="${IMAGES[${place}]}" \
		E2E_PROJECT_NAME="${PROJECT_NAME}_$((place + 1))" \
		E2E_PORT="$((PORT + place))" \
		E2E_ARTIFACTS="${E2E_ARTIFACTS:+${E2E_ARTIFACTS}/${folder// /-}}" \
		bash "${SCRIPT_DIR}/run.sh" >&"${lines}" 2>&1 &
	RUNS[place]=$!
	exec {lines}>&-
done
for place in "${!NAMES[@]}"; do
	if ! wait "${RUNS[${place}]}"; then FAILED+=("${place}"); fi
	unset "RUNS[${place}]"
done
if ((${#FAILED[@]} > 0)); then exit 1; fi
echo "The scenario passed on ${#NAMES[@]} setups: $(printf '%s, ' "${NAMES[@]}" | sed 's/, $//')."
