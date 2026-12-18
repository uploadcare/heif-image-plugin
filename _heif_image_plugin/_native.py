import shutil
import subprocess
import sys
import warnings
from pathlib import Path

from ._abi import ffi


# Transformation APIs exist in 1.16, but 1.17 adds heif_properties.h and
# 4:2:2 <-> 4:4:4 color conversion needed for AVIF subsampling='422'.
MIN_VERSION = (1, 17, 0)

INSTALL_HINT = (
    "Try installing 'heif-image-plugin[libheif]' or 'libheif-binary>=1.17.6.5'."
)


def _load_bundled_library():
    try:
        import libheif_binary
    except ModuleNotFoundError as error:
        if error.name != 'libheif_binary':
            raise
    else:
        try:
            handle = libheif_binary.load_library()
        except (OSError, ValueError, AttributeError) as error:
            warnings.warn(
                f'Cannot use libheif_binary: {error}; trying system libheif.',
                RuntimeWarning, stacklevel=2,
            )
        else:
            return handle

    return None


def _system_library():
    if sys.platform == 'win32':
        return 'libheif.dll'
    if sys.platform == 'darwin':
        if brew := shutil.which('brew'):
            try:
                prefix = subprocess.check_output(
                    [brew, '--prefix', '--installed', 'libheif'], text=True,
                    stderr=subprocess.DEVNULL,
                ).strip()
            except subprocess.CalledProcessError:
                pass
            else:
                return str(Path(prefix) / 'lib' / 'libheif.1.dylib')
        return 'libheif.1.dylib'
    if sys.platform == 'linux':
        return 'libheif.so.1'
    from ctypes.util import find_library
    return find_library('heif') or 'libheif.so'


# CFFI borrows the handle. Keep its ctypes owner alive for the module lifetime.
_library_handle = _load_bundled_library()
try:
    if _library_handle is None:
        lib = ffi.dlopen(_system_library())
    else:
        lib = ffi.dlopen(ffi.cast('void *', int(_library_handle._handle)))
except OSError as error:
    raise ImportError(f'Cannot load libheif. {INSTALL_HINT}') from error


version_number = lib.heif_get_version_number()
libheif_version = tuple((version_number >> shift) & 255 for shift in (24, 16, 8))
if libheif_version < MIN_VERSION:
    version_string = '.'.join(map(str, libheif_version))
    raise ImportError(
        f'libheif {version_string} is older than 1.17. {INSTALL_HINT}'
    )
