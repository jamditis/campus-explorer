#!/bin/bash
# The newest commit of main whose site is built: "RUN COMMIT", the run of pages.yml that holds the artifact `site`, and its commit.
# Builds run side by side and can end out of order. Each release takes what this prints, so no older site follows a newer one.
#   GH_TOKEN and GITHUB_REPOSITORY from the workflow; tools/edge/newest.sh
set -euo pipefail
repo=repos/$GITHUB_REPOSITORY/actions
# the newest run comes first; only a push to this repository starts one with the event `push`
gh api "$repo/workflows/pages.yml/runs?branch=main&event=push&per_page=50" --jq '.workflow_runs[] | "\(.id) \(.head_sha)"' > "${RUNNER_TEMP:-/tmp}/runs"
while read -r run commit; do
  built=$(gh api "$repo/runs/$run/artifacts?name=site" --jq 'any(.artifacts[]; .expired | not)')
  if [ "$built" = true ]; then echo "$run $commit"; exit; fi
done < "${RUNNER_TEMP:-/tmp}/runs"
echo 'No site of main is built' >&2; exit 1
