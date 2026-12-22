#!/usr/bin/env bash
# ------------------------------------------------------------------------------
#+ Authors: 	Ran# <ran.hash@proton.me>
#+ Created: 	2026/12/22 12:34:22.675658
#+ Revised: 	2026/12/22 12:34:44.040244
# ------------------------------------------------------------------------------

# The checks CI runs, and the same ones to run locally before pushing: a locked install, the format check, the
# lint, then the tests with the coverage gate from pyproject.toml. GitHub runs all of it on Windows, because
# Vitralis is a Windows app (DPAPI, the registry, the global hooks) and so are its tests. GitLab's Linux runner
# passes "lint" to stop after the lint, which runs anywhere.
#
# Usage: bash packaging/ci.sh [all|lint]
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

mode="${1:-all}"
case "$mode" in
    all | lint) ;;
    *)
        echo "usage: bash packaging/ci.sh [all|lint]" >&2
        exit 2
        ;;
esac

uv sync --locked
uv run ruff format --check .
uv run ruff check .
if [[ "$mode" == lint ]]; then
    exit 0
fi
uv run pytest --cov
