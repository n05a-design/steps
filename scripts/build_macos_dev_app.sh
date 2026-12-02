#!/bin/sh
set -eu

repo_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
exec python "$repo_dir/scripts/build_macos_dev_app.py" "$@"
