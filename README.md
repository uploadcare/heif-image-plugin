# heif-image-plugin

[![Wheels](https://github.com/uploadcare/heif-image-plugin/actions/workflows/Wheels.yaml/badge.svg)](https://github.com/uploadcare/heif-image-plugin/actions/workflows/Wheels.yaml)
[![coverage](https://img.shields.io/codecov/c/gh/uploadcare/heif-image-plugin)](https://app.codecov.io/gh/uploadcare/heif-image-plugin)
[![Py Versions](https://img.shields.io/pypi/pyversions/heif-image-plugin)](https://pypi.org/project/heif-image-plugin/)
[![license](https://img.shields.io/github/license/uploadcare/heif-image-plugin)](https://github.com/uploadcare/heif-image-plugin/blob/main/LICENSE)

A HEIF/HEIC and AVIF plugin for [Pillow](https://pillow.readthedocs.io/)
based on [libheif](https://github.com/strukturag/libheif).


## Installation

### Install with pip (recommended)

```sh
python -m pip install Pillow "heif-image-plugin[libheif]"
```

The `[libheif]` extra installs `libheif-binary`, which provides libheif and
the codecs for reading and writing HEIC and AVIF files. You don't need to
install any system packages for these formats.

### Use system libheif

If your system provides libheif 1.17 or later and the codecs you need,
install the plugin without the extra. For Homebrew, see the next section.

```sh
python -m pip install Pillow heif-image-plugin
```

Use a Python environment without `libheif-binary`. The plugin prefers that
package whenever it is installed, even if you omit the extra.

On Ubuntu 24.04, you can install the system library and codecs with

```sh
sudo apt-get install --no-install-recommends \
    libheif1 libheif-plugin-libde265 libheif-plugin-x265 libheif-plugin-aomenc
```

### Use Homebrew's libheif on macOS

The prebuilt macOS wheel for `heif-image-plugin` expects
`@rpath/libheif.1.dylib`. To link against Homebrew's absolute library path,
build the plugin from the PyPI source distribution.
You'll need a C compiler, Python development headers and a Python environment
without `libheif-binary`.

```sh
brew install libheif
python -m pip install Pillow "setuptools>=77.0.3" "cffi>=1.15.1"
python -m pip install --no-binary=heif-image-plugin \
    --no-build-isolation --no-cache-dir heif-image-plugin
```

By default, pip installs `libheif-binary` in an isolated build environment.
The build prefers that package over Homebrew's libheif.
`--no-build-isolation` tells pip to build in your current environment,
where the build can find libheif via `brew` on your `PATH`. With this flag,
you need to install `setuptools` and `cffi` yourself before building.


## Prebuilt wheels

With or without the `[libheif]` extra, pip selects the same
`heif-image-plugin` wheel. The extra adds a separate package, `libheif-binary`.

You can install `heif-image-plugin` without a compiler on the following
platforms if you use a standard (GIL-enabled) build of CPython 3.9 or later.

| Platform | Architectures |
| --- | --- |
| Linux (glibc 2.28+ or musl 1.2+) | x86_64, ARM64 |
| macOS 11+ | x86_64, ARM64 (universal2) |
| Windows | AMD64, ARM64 |

PyPy, free-threaded CPython and the Homebrew installation described above
require a source build. You'll need a C compiler and Python development
headers. See [Building from source](#building-from-source) for details.


## How to use

Just import once before opening an image.

```python
from PIL import Image, ImageOps
import HeifImagePlugin

image = Image.open('test.heic')
ImageOps.exif_transpose(image, in_place=True)
# requires libheif with a HEVC or AV1 encoder
image.save('test.avif')
```

Decoding errors are exposed as `HeifImagePlugin.HeifError`, with `code`,
`subcode` and `message` fields.

The plugin follows Pillow's `Image.MAX_IMAGE_PIXELS` error threshold. Set it to
`None` to disable pixel and decoding memory limits; `0` rejects nonempty images.

`HeifImagePlugin.MAX_METADATA_BYTES` defaults to 50 MiB and limits opening memory
and individual ICC profiles, not total process memory. Set it before opening an
image; `None` disables it, while `0` is clamped to one byte. These limits require
libheif 1.19+. Decoded pixels can exceed this opening budget.

For direct use of `_heif_image_plugin.reader.open()`, `max_pixels` sets the pixel
cap and a decoding memory budget of four bytes per pixel; `max_metadata_bytes`
sets the opening memory budget and ICC-profile cap. Each argument defaults to
`None` (preserve native defaults); `0` disables its limits independently.

Downsampling defaults to `'best'`, which selects `'sharp-yuv'` for RGB/RGBA images
with 4:2:0 subsampling when supported, and `'average'` otherwise.

Encoder-specific parameters can be passed when saving:

```python
image.save(
    'test.avif',
    quality=90,
    subsampling='420',
    downsampling='average',
    encoder='aom',
    concurrency=4,
    encoder_params={'speed': 6},
)
```

To encode AVIF with SVT-AV1, use `encoder='svt'`. SVT supports only 4:2:0
subsampling; omit `subsampling` or set it to `'420'`:

```python
image.save('test.avif', encoder='svt', subsampling='420')
```


## How to contribute

Contributions are welcome:

1. Clone the repository: `git clone https://github.com/uploadcare/heif-image-plugin.git`.
2. Build the development image: `make docker_build`.
3. Start a development shell: `make docker_shell`.
4. Make your changes and add tests.
5. Run `make lint` and `make test` inside the container.
6. Commit your changes on a new branch and open a pull request against
   [uploadcare/heif-image-plugin](https://github.com/uploadcare/heif-image-plugin).

### Building from source

Building from source requires a C compiler and Python development headers.
From the repository root, install the plugin and its runtime dependencies with

```sh
python -m pip install Pillow ".[libheif]"
```

On the platforms listed above, pip also installs `libheif-binary` in an
isolated build environment for the headers and libraries used by the compiler.
The `[libheif]` extra makes libheif available at runtime.

To build against system libheif instead, install its development headers and
library and use a Python environment without `libheif-binary`.

```sh
python -m pip install Pillow "setuptools>=77.0.3" "cffi>=1.15.1"
python -m pip install --no-build-isolation .
```


## Releases

Update the version in `pyproject.toml` and the changelog, commit, and push.
After CI passes, push a new tag matching the version, for example:

```sh
git tag v0.9.0
git push origin v0.9.0
```

The Wheels workflow builds all wheels from a single source distribution,
runs the tests, and publishes the source distribution and wheels to PyPI
with their attestations.
Publishing requires a PyPI trusted publisher for `uploadcare/heif-image-plugin`,
workflow `Wheels.yaml`, and GitHub environment `pypi`. Approve the deployment
in GitHub Actions after reviewing the tag and test results.


## Changelog

### 0.9.0

* Reading and saving now use libheif directly. The `pyheif` dependency is removed.
  The `heif-enc` executable and `HEIF_ENC_BIN` setting are no longer used.
  Saving no longer uses temporary files or subprocesses.
* Added the `[libheif]` installation extra, which installs `libheif-binary`.
  Without this extra, system libheif 1.17 or later is required.
* Wheels for CPython 3.9+ are provided for Linux (glibc 2.28+ and musl 1.2+, on
  x86_64 and ARM64), macOS 11+ (universal2) and Windows (AMD64 and ARM64).
  Other platforms require a source build, as does using libheif from Homebrew.
* Decoding errors now use `HeifImagePlugin.HeifError` instead of
  `pyheif.error.HeifError`.
* Applied Pillow's pixel error threshold to native opening and decoding limits.
  Added `MAX_METADATA_BYTES` with a default opening memory budget of 50 MiB.
* Changed default chroma downsampling from `average` to `best`: uses `sharp-yuv`
  when possible, and `average` otherwise.
* Enabled bilinear chroma upsampling during decoding for 4:2:2 with libheif
  1.19.0+ and for 4:2:0 with libheif 1.23.6+.
* Added saving of palette images (`P` and `PA` modes), including transparency.
* Grayscale images with alpha (`LA` mode) are now encoded directly, without
  converting to RGBA on older libheif versions.
* Saving now preserves the displayed EXIF orientation across supported libheif versions.

### 0.8.1

* Added SVT-AV1 support for AVIF encoding with `encoder='svt'` (4:2:0 subsampling only)

### 0.8.0

* Minimal supported Python version is 3.9
* Minimal supported libheif version is 1.17.x
* Added `encoder_params` parameter for passing custom encoder parameters when saving
* Changed the default chroma downsampling algorithm from `nn` to `average`
* Default chroma subsampling is now explicitly set to 4:2:0

### 0.7.0

* Depends on pyheif>=0.8.0; dropped support for older versions

### 0.6.2

* Fix for buggy LA mode in libheif 1.17.0 - 1.18.2
* Fixed unsupported color conversion for some images

### 0.6.1

* Added compatibility with Pillow 10.1+

### 0.6.0

* Minimal supported pyheif is 0.7.1
* Added `downsampling` parameter for saving. Works only with `subsampling` == 2.
* Transformations support updated to the latest libheif and pyheif

### 0.5.1

* Fixed HEIF saving in '1' mode

### 0.5.0

* Added HEIF saving support if `heif-enc` is installed (part of libheif)
* Fixed `HeifImageFile.verify()` call
* Extensions `.heic`, `.avif`, `.heif`, `.hif` are handled by the plugin

### 0.4.0

* Bypass some decoding errors when `ImageFile.LOAD_TRUNCATED_IMAGES` is True.

### 0.3.2

* Depends on latest pyheif.

### 0.3.1

! This version requires pyheif with `pyheif.open` API. As of 2021.11.25 this API
isn't released and is in pyheif's master. See `install-pyheif-master-pillow-latest`
target in the `Makefile` to install it.

* Fixed potential vulnerability with arbitrary data in exif metadata.

### 0.3.0

! This version requires pyheif with `pyheif.open` API. As of 2021.11.25 this API
isn't released and is in pyheif's master. See `install-pyheif-master-pillow-latest`
target in the `Makefile` to install it.

* `pyheif.open` API is used for lazy images loading.
* Fixed an error when the plugin tries to load any ISOBMFF files.
* AVIF files should work before, but now this is official.
* Patched versions of `pyheif` and `libheif` with exposed transformations are supported.
  In this case opened image isn't transformed on loading and orientation is stored
  in EXIF `Orientation` tag like for all other image formats.
  This is faster and consumes less memory.

### 0.2.0

* No need to register, works after import.
* Fill `info['icc_profile']` on loading.
* Close and release file pointer after loading.
* Decoding without custom HeifDecoder(ImageFile.PyDecoder).


## Acknowledgments

This project started with Christian Bianciotto’s
[pyheif-pillow-opener](https://github.com/ciotto/pyheif-pillow-opener).
