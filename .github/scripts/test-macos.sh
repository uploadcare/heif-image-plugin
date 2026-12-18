#!/usr/bin/env bash
set -euo pipefail

# Keep the compiler native when Python runs under Rosetta.
export CC="arch -$(uname -m) clang"
export ARCHFLAGS="-arch $1"
python=(arch "-$1" python)
# Both architectures share site-packages, but Pillow wheels are architecture-specific.
venv=$(mktemp -d)
trap 'rm -rf "$venv"' EXIT
"${python[@]}" -m venv "$venv"
export PATH="$venv/bin:$PATH"
"${python[@]}" -c 'import platform, sys; assert platform.machine() == sys.argv[1]' "$1"
"${python[@]}" -m pip install --upgrade 'pip>=25.1'
"${python[@]}" -m pip install --only-binary=pillow --group dev-pillow-latest dist/*.whl libheif-binary
"${python[@]}" -m pytest --cov=HeifImagePlugin --cov=_heif_image_plugin
