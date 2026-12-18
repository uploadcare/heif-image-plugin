#!/bin/sh
set -eu

wheel=$1
shift
# Optional command prefix selects the Python architecture on macOS.
"$@" python -m pip install --only-binary=:all: --group dev-pillow-latest "$wheel"
for requirement in 'libheif-binary==1.17.6.5' libheif-binary; do
    "$@" python -m pip install --upgrade --only-binary=:all: "$requirement"
    "$@" python -m bindings.check_abi
    "$@" python -I .github/scripts/check-bundled.py
    PYTHONSAFEPATH=1 "$@" python -m pytest --import-mode=importlib --cov=HeifImagePlugin --cov=_heif_image_plugin
done
