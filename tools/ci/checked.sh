#!/bin/bash
# The name under which a green run of a check of the site is kept (.github/workflows/ci.yml, after.yml): the check and a hash of all that it reads, as git
# has it. The same name again means that nothing it reads has changed, so the check is not run a second time. A red run keeps nothing.
#   tools/ci/checked.sh gate|smoke|phonestart|files|holes|doors     prints key=NAME
# It reads the trees of the commit alone, so a checkout of a few folders gives the same name.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
# what the site is built from: everything but the notes, the tests and the tools that only look at it
site() { git ls-tree HEAD | grep -vP '\t(docs|notes|tasks|tests|tools|\.github|[^\t]*\.md|ruff\.toml)$'; git ls-tree HEAD tools/web-export tools/places tools/edge .github/actions/site; }
case ${1:-} in
  gate | smoke | phonestart) reads=$(site; git ls-tree HEAD tools/viewer-test) ;;
  files | holes) reads=$(site; git ls-tree HEAD tests tools) ;;
  doors) reads=$(git ls-tree HEAD blender/scripted tests/py tools/town tools/kit tools/web-export tools/ci/py_tests.py viewer/kit.json viewer/tree-grow-math.js) ;;
  *) echo "checked.sh: no check named '${1:-}'" >&2; exit 1 ;;
esac
echo "key=checked-$1-$( (echo "$reads"; git ls-tree HEAD .github/workflows/after.yml .github/actions/checked .github/actions/browser) | sha256sum | cut -c1-32)"
