#!/usr/bin/env bash
set -euo pipefail

python=(arch "-$1" python)
# Both architectures share site-packages, but Pillow wheels are architecture-specific.
venv=$(mktemp -d)
trap 'rm -rf "$venv"' EXIT
"${python[@]}" -m venv "$venv"
export PATH="$venv/bin:$PATH"
"${python[@]}" -c 'import platform, sys; assert platform.machine() == sys.argv[1]' "$1"
"${python[@]}" -m pip install --upgrade 'pip>=25.1'
MACOS_HOST_ARCH="$(uname -m)" sh .github/scripts/test-wheel.sh wheels/*.whl arch "-$1"
