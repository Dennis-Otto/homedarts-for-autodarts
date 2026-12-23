#!/usr/bin/env bash

# Put together the images that the groups of the screenshot tool rendered on runners
# of their own, and compare them with those that main renders, or else with the
# committed ones, as visual.sh does after it rendered every group itself. The visual
# check (visual.yml) runs it for each language after the jobs of its groups, which leave the images of group k in
# tests/e2e/artifacts/rendered-<language>-<k>-<key>/, with the key of what the images
# are rendered from (tests/e2e/render_key.py); scripts/screenshots.sh, whose shards
# the screenshot bot renders, leaves them in tests/e2e/artifacts/rendered-<language>-<k>/.
#
# tests/e2e/artifacts/main-<language>-<k>/ holds the images of group k that main
# renders (render_key.py main), for a pull request. An image of docs/images may still
# show what main showed before its last changes, until the pull request of the
# screenshot bot merges: compared with it, every pull request would list what others
# changed before it. The images of a group without that folder compare with the
# committed ones, and the report says so.
#
# Afterwards docs/images holds the new images and tests/e2e/artifacts/visual/ the
# report of compare.py, as after visual.sh. Every image in docs/images comes from the
# screenshot tool or, as a diagram, from scripts/render_diagrams.sh; one that neither
# makes any more goes, and the report lists it as removed. A group without images, or
# an image that two groups rendered, fails it. LANGUAGES chooses the languages (en de), and PYTHON a Python with the
# packages of requirements-browser.txt (python3).

set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPOSITORY_ROOT="$(cd -- "${SCRIPT_DIR}/../.." && pwd)"
ARTIFACTS="${SCRIPT_DIR}/artifacts"
REFERENCE="${ARTIFACTS}/visual-reference"
OUTPUT="${ARTIFACTS}/visual"
IMAGES="${REPOSITORY_ROOT}/docs/images"
DIAGRAMS="${REPOSITORY_ROOT}/docs/diagrams"
# How many groups GROUPS in screenshots.py has.
GROUP_COUNT=4
LANGUAGES="${LANGUAGES:-en de}"

shopt -s nullglob
missing=()
for language in ${LANGUAGES}; do
	for ((group = 1; group <= GROUP_COUNT; group++)); do
		rendered=("${ARTIFACTS}/rendered-${language}-${group}"{,-*}"/${language}"/*)
		if ((${#rendered[@]} == 0)); then
			missing+=("group ${group} in ${language}")
		fi
	done
done
if ((${#missing[@]})); then
	printf 'No images of %s: the job of the group shows why.\n' "${missing[@]}" >&2
	exit 1
fi

rm -rf "${REFERENCE}" "${OUTPUT}"
mkdir -p "${REFERENCE}" "${OUTPUT}"
cp -R "${IMAGES}/." "${REFERENCE}/"

# The group of every image, and its file.
declare -A from file
for language in ${LANGUAGES}; do
	for ((group = 1; group <= GROUP_COUNT; group++)); do
		for image in "${ARTIFACTS}/rendered-${language}-${group}"{,-*}"/${language}"/*; do
			name="${language}/$(basename -- "${image}")"
			if [[ -n "${from[${name}]:-}" ]]; then
				echo "${name} comes from group ${from[${name}]} and group ${group}; each image belongs to one group." >&2
				exit 1
			fi
			from["${name}"]="${group}"
			file["${name}"]="${image}"
		done
	done
	declare -A diagram=()
	for source in "${DIAGRAMS}"/*."${language}".mmd; do
		name="$(basename -- "${source}" ".${language}.mmd")"
		diagram["${language}/${name}-light.png"]=1
		diagram["${language}/${name}-dark.png"]=1
	done
	for image in "${IMAGES}/${language}"/*.png "${IMAGES}/${language}"/*.webp; do
		name="${language}/$(basename -- "${image}")"
		if [[ -z "${from[${name}]:-}" && -z "${diagram[${name}]:-}" ]]; then
			echo "${name} comes from no group and no diagram any more; it goes."
			rm -- "${image}"
		fi
	done
	unset diagram
done
for name in "${!from[@]}"; do
	cp "${file[${name}]}" "${IMAGES}/${name}"
done
echo "Put together ${#from[@]} images of ${GROUP_COUNT} groups in ${LANGUAGES}."

# The images before are those that main renders, where they are here.
declare -A main
without=()
for language in ${LANGUAGES}; do
	for ((group = 1; group <= GROUP_COUNT; group++)); do
		images=("${ARTIFACTS}/main-${language}-${group}/${language}"/*)
		if ((${#images[@]} == 0)); then
			without+=("group ${group} in ${language}")
		fi
		for image in "${images[@]}"; do
			name="${language}/${image##*/}"
			main["${name}"]=1
			# One that main renders, has not committed yet and this change no longer
			# renders is nowhere to delete.
			if [[ -n "${from[${name}]:-}" || -e "${REFERENCE}/${name}" ]]; then
				mkdir -p "${REFERENCE}/${language}"
				cp "${image}" "${REFERENCE}/${name}"
			fi
		done
	done
done
reference=main
if ((${#without[@]})); then
	reference=committed
	printf 'No images of main of %s: they compare with the committed ones.\n' "${without[@]}"
else
	# An image that main doesn't render is new, also when this change brings its file.
	for name in "${!from[@]}"; do
		if [[ -z "${main[${name}]:-}" ]]; then
			rm -f -- "${REFERENCE}/${name}"
		fi
	done
fi

"${PYTHON:-python3}" "${SCRIPT_DIR}/compare.py" "${REFERENCE}" "${IMAGES}" "${OUTPUT}" \
	--languages "$(tr ' ' ',' <<<"${LANGUAGES}")" --reference "${reference}"
