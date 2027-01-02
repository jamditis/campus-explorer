#!/bin/bash
# The site that the checks of a pull request tested, for a merge that holds the same files (.github/workflows/pages.yml).
#   tools/ci/tested_site.sh HEAD OUT.tar      (HEAD: the last commit of the pull request. Needs gh with a token that reads actions)
# Takes it only from a run of the checks that succeeded, for a pull request of this repository at that commit, whose artifact names the tree
# checked out here, and only when its bytes fit the digest that GitHub gives. Otherwise it says why, and the site is built.
set -euo pipefail
head=$1 out=$2 repo=repos/$GITHUB_REPOSITORY
none() { echo "The site is built here: $*" | tee -a "$GITHUB_STEP_SUMMARY"; exit 0; }
name=site-$(git rev-parse 'HEAD^{tree}')
run=$(gh api "$repo/actions/workflows/ci.yml/runs?head_sha=$head&event=pull_request&status=success&per_page=20" \
  --jq "[.workflow_runs[] | select(.head_sha == \"$head\" and .event == \"pull_request\" and .conclusion == \"success\" and .head_repository.id == .repository.id)][0].id // empty") \
  || none "the runs of $head could not be read"
[ -n "$run" ] || none "no run of this repository's checks succeeded for $head"
found=$(gh api "$repo/actions/runs/$run/artifacts?name=$name" --jq '[.artifacts[] | select(.expired | not)][0] // empty | "\(.id) \(.digest // "")"') \
  || none "the artifacts of run $run could not be read"
[ -n "$found" ] || none "run $run holds no $name: it tested other files, or its site is gone"
read -r id digest <<< "$found"
[[ $digest == sha256:* ]] || none "artifact $id has no digest"
zip=$(mktemp); trap 'rm -rf "$zip" "$zip.d"' EXIT
gh api "$repo/actions/artifacts/$id/zip" > "$zip" || none "artifact $id could not be fetched"
[ "sha256:$(sha256sum "$zip" | cut -d' ' -f1)" = "$digest" ] || none "the bytes of artifact $id do not fit its digest"
unzip -q "$zip" site.tar -d "$zip.d" || none "artifact $id holds no site.tar"
mv "$zip.d/site.tar" "$out"
echo "The checks of run $run tested these same files: artifact $id, $digest" | tee -a "$GITHUB_STEP_SUMMARY"
echo 'found=true' >> "$GITHUB_OUTPUT"
