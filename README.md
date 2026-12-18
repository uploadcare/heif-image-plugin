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

The `[libheif]` extra installs `libheif-binary`, which provides `libheif` and
the codecs for reading and writing HEIC and AVIF files.

### Use system libheif

If your system provides `libheif` 1.17 or later and the codecs you need,
install the plugin without the extra.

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

On macOS, run `brew install libheif` and make sure `brew` is on your `PATH`.
The plugin locates the Homebrew library at import time.


## Compatibility

The same `heif-image-plugin` wheel works with both installation methods.
It uses CFFI to load `libheif` at runtime and requires no compiler.
The plugin supports Python 3.9+, including PyPy and free-threaded CPython.

The following platforms have prebuilt `libheif-binary` packages for the
`[libheif]` extra.

| Platform | Architectures |
| --- | --- |
| Linux (glibc 2.28+ or musl 1.2+) | x86_64, ARM64 |
| macOS 11+ | x86_64, ARM64 |
| Windows | AMD64, ARM64 |


## Comparison

This comparison covers Pillow plugins, including `Image.open()`, `Image.save()`
and `Image.info`. Features available only through standalone APIs are excluded.
It assumes `heif-image-plugin[libheif]` with [libheif-binary 1.23.7.5](https://pypi.org/project/libheif-binary/1.23.7.5/).

✅ Straightforward · 🟠 Requires extra steps · ❌ Unsupported

| Task | heif-image-plugin 0.9.0 | [pylibheif 1.25.1](https://pypi.org/project/pylibheif/1.25.1/) | [pillow-heif 1.9.0](https://pypi.org/project/pillow-heif/1.9.0/) + Pillow |
| --- | --- | --- | --- |
| Open and save HEIC and AVIF with Pillow | ✅ | ✅ | ✅ [Pillow handles AVIF](https://pillow.readthedocs.io/en/stable/handbook/image-file-formats.html#avif) via libavif |
| Read HEIC image collections | ❌ Primary image only | 🟠 May open a non-primary image | ✅ |
| Read animated HEIC sequences | ❌ | ✅ | ❌ |
| Access embedded depth maps | ❌ | ✅ `im.info` | ✅ `im.info` |
| SharpYUV when saving RGB as 4:2:0 | ✅ By default | ❌ | ❌ |
| Bilinear upsampling (4:2:0 HEIC) | ✅ By default (`libheif` 1.23.6+) | ❌ | ❌ |
| Safe memory limits | ✅ Follows `MAX_IMAGE_PIXELS` | ❌ Defaults only | ❌ On/off only |
| Configure thread counts | ✅ `DEFAULT_MAX_THREADS` | 🟠 x265 requires `enc_params` | 🟠 x265 requires `enc_params` |
| Your `libheif` and codecs | ✅ [Install without binary](#use-system-libheif) | ❌ | 🟠 Build from source |
| Python support | ✅ 3.9+ (universal wheels) | 🟠 3.11+ (per-version wheels, limited platforms) | 🟠 3.11+ (per-version wheels) |

Also, `heif-image-plugin` intentionally doesn't support lossless AVIF or HEIC
encoding so you can't use it by accident. Seriously, even [good old PNG](https://github.com/homm/lastpng#other-lossless-image-formats)
can produce much smaller files and encode hundreds of times faster.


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

`HeifImagePlugin.DEFAULT_MAX_THREADS` limits threads for tile decoding and
encoding. By default (`None`), it uses `PIL.AvifImagePlugin.DEFAULT_MAX_THREADS`
if available, otherwise the CPU count. Set `0` to always use the CPU count.

The plugin follows Pillow's `Image.MAX_IMAGE_PIXELS` error threshold. Set it to
`None` to disable pixel and decoding memory limits; `0` rejects nonempty images.

`HeifImagePlugin.MAX_METADATA_BYTES` defaults to 50 MiB and limits opening memory
and individual ICC profiles, not total process memory. Set it before opening an
image; `None` disables it, while `0` is clamped to one byte. These limits require
`libheif` 1.19+. Decoded pixels can exceed this opening budget.

For direct use of `_heif_image_plugin.reader.open()`, `max_pixels` sets the pixel
cap and a decoding memory budget of four bytes per pixel; `max_metadata_bytes`
sets the opening memory budget and ICC-profile cap. Each argument defaults to
`None` (preserve native defaults); `0` disables its limits independently.

Downsampling defaults to `'best'`, which selects `'sharp-yuv'` for RGB/RGBA images
with 4:2:0 subsampling when supported, and `'average'` otherwise.

`concurrency` overrides `DEFAULT_MAX_THREADS` for one save. It limits the
number of AVIF encoder threads or x265 worker threads for HEIC.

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

Run `python -m build` in the repository root to build the source distribution
and the universal wheel. CFFI generates `_heif_image_plugin/_abi.py` from
`bindings/libheif_api.h`. To regenerate it in a local checkout, run
`python bindings/build.py`.

After changing the declarations, run `python -m bindings.check_abi` with
`libheif-binary`, CFFI and a C compiler installed. This checks enum values,
field offsets and function signatures against the bundled headers. For
versioned structures allocated by `libheif`, declare all fields up to the last
one the plugin accesses. Later versions may append fields.


## Releases

Update the version in `pyproject.toml` and the changelog, commit, and push.
After CI passes, push a new tag matching the version, for example:

```sh
git tag v0.9.0
git push origin v0.9.0
```

The Wheels workflow builds the universal wheel from the source distribution,
tests the wheel on each platform and publishes both files with attestations.
Publishing requires a PyPI trusted publisher for `uploadcare/heif-image-plugin`,
workflow `Wheels.yaml`, and GitHub environment `pypi`. Approve the deployment
in GitHub Actions after reviewing the tag and test results.


## Changelog

### 0.9.0

* Reading and saving now use `libheif` directly. The `pyheif` dependency is removed.
  The `heif-enc` executable and `HEIF_ENC_BIN` setting are no longer used.
  Saving no longer uses temporary files or subprocesses.
* Added the `[libheif]` installation extra, which installs `libheif-binary`.
  Without this extra, system `libheif` 1.17 or later is required.
* A single Python wheel loads `libheif` on Linux, macOS and Windows. PyPy,
  free-threaded CPython and Homebrew users can install the same wheel.
* Decoding errors now use `HeifImagePlugin.HeifError` instead of
  `pyheif.error.HeifError`.
* Applied Pillow's pixel error threshold to native opening and decoding limits.
  Added `MAX_METADATA_BYTES` with a default opening memory budget of 50 MiB.
* Changed default chroma downsampling from `average` to `best`: uses `sharp-yuv`
  when possible, and `average` otherwise.
* Enabled bilinear chroma upsampling during decoding for 4:2:2 with `libheif`
  1.19.0+ and for 4:2:0 with `libheif` 1.23.6+.
* `libheif` 1.23.7+ now handles rotations, flips and crops. Fixed double rotation
  from cached EXIF and repeated cropping on decode retries.
* Added `concurrency` support for HEIC encoding with x265.
* Added XMP reading and writing for HEIC and AVIF.
* Added `DEFAULT_MAX_THREADS` for tile decoding and encoding. It inherits
  Pillow's AVIF thread setting when available.
* Added saving of palette images (`P` and `PA` modes), including transparency.
* Grayscale images with alpha (`LA` mode) are now encoded directly, without
  converting to RGBA on older `libheif` versions.
* Saving now preserves the displayed EXIF orientation across supported `libheif` versions.

### 0.8.1

* Added SVT-AV1 support for AVIF encoding with `encoder='svt'` (4:2:0 subsampling only)

### 0.8.0

* Minimal supported Python version is 3.9
* Minimal supported `libheif` version is 1.17.x
* Added `encoder_params` parameter for passing custom encoder parameters when saving
* Changed the default chroma downsampling algorithm from `nn` to `average`
* Default chroma subsampling is now explicitly set to 4:2:0

### 0.7.0

* Depends on pyheif>=0.8.0; dropped support for older versions

### 0.6.2

* Fix for buggy LA mode in `libheif` 1.17.0 - 1.18.2
* Fixed unsupported color conversion for some images

### 0.6.1

* Added compatibility with Pillow 10.1+

### 0.6.0

* Minimal supported pyheif is 0.7.1
* Added `downsampling` parameter for saving. Works only with `subsampling` == 2.
* Transformations support updated to the latest `libheif` and pyheif

### 0.5.1

* Fixed HEIF saving in '1' mode

### 0.5.0

* Added HEIF saving support if `heif-enc` is installed (part of `libheif`)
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
