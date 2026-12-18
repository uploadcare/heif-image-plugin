#!/bin/sh
set -eu

wheel=$1
shift
# Optional command prefix selects the Python architecture on macOS.
"$@" python -m pip install --only-binary=:all: --group dev-pillow-latest "$wheel"
# Keep the checkout off sys.path in the tests and their Python subprocesses.
export PYTHONSAFEPATH=1
for requirement in 'libheif-binary==1.17.6.5' libheif-binary; do
    "$@" python -m pip install --upgrade --only-binary=:all: "$requirement"
    "$@" python - <<'PY'
import libheif_binary
from HeifImagePlugin import libheif_version

expected = libheif_binary.get_version()
assert libheif_version == expected, (libheif_version, expected)
PY
    "$@" python -m pytest --import-mode=importlib --cov=HeifImagePlugin --cov=_heif_image_plugin
done
