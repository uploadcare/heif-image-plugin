import libheif_binary

from _heif_image_plugin import _native
from HeifImagePlugin import libheif_version


assert _native._library_handle is not None, 'Unexpected fallback to system libheif'
expected = libheif_binary.get_version()
assert libheif_version == expected, (libheif_version, expected)
