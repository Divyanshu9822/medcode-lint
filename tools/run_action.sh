#!/usr/bin/env bash
set -euo pipefail

options=(--github)
if [ -n "$SARIF" ]; then options+=("--sarif=$SARIF"); fi

if [ "$ONLY_NEW" = "true" ] && [[ "$GITHUB_REF" == refs/pull/*/merge ]]; then
  # GitHub checks out a merge of the pull request. Its first parent is the target branch.
  if ! git rev-parse --quiet --verify "HEAD^2" > /dev/null; then
    echo "::error::only-new needs the previous commit. Set fetch-depth: 2 on actions/checkout."
    exit 2
  fi
  options+=("--changed-since=HEAD^1")
fi

PYTHONPATH="$GITHUB_ACTION_PATH/src" uv run --no-project --no-config --python 3.13 \
  python -P -m medcode_lint.cli scan "${options[@]}" -- "$SCAN_PATH"
