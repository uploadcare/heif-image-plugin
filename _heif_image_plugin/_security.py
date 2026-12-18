import sys
from contextlib import contextmanager
from math import isqrt
from operator import index

from cffi import FFI

from . import _libheif
from ._native import ffi as native_ffi, lib as native_lib


ffi = FFI()
ffi.cdef("""
    struct heif_context;
    typedef struct heif_security_limits {
        uint8_t version;

        /* Version 1 (libheif 1.19). */
        uint64_t max_image_size_pixels;
        uint64_t max_number_of_tiles;
        uint32_t max_bayer_pattern_pixels;
        uint32_t max_items;
        uint32_t max_color_profile_size;
        uint64_t max_memory_block_size;
        uint32_t max_components;
        uint32_t max_iloc_extents_per_item;
        uint32_t max_size_entity_group;
        uint32_t max_children_per_box;

        /* Version 2 (libheif 1.20). */
        uint64_t max_total_memory;
        // uint32_t max_sample_description_box_entries;
        // uint32_t max_sample_group_description_box_entries;

        /* Version 3 (libheif 1.21). */
        // uint32_t max_sequence_frames;
        // uint32_t max_number_of_file_brands;

        /* Version 4, including additions present in libheif 1.23.6. */
        // uint32_t max_bad_pixels;
        // uint32_t max_iso23001_17_pixel_size_bytes;
        // const struct heif_security_limits* parent;
    } heif_security_limits;

    heif_security_limits* heif_context_get_security_limits(
        const struct heif_context*);
""")
# Windows only exposes symbols exported by the DLL itself.
library_path = 'libheif.dll' if sys.platform == 'win32' else _libheif.__file__
lib = ffi.dlopen(library_path)
try:
    _get_context_limits = lib.heif_context_get_security_limits
except AttributeError:
    _get_context_limits = None


@contextmanager
def opening_limits(context, max_pixels=None, max_metadata_bytes=None):
    """Apply pixel limits and a temporary opening memory budget.

    None preserves native defaults; zero disables a limit. Explicit pixel
    limits set decoding memory to four bytes per pixel. The metadata budget
    temporarily replaces memory limits and sets a persistent ICC-profile cap.
    """
    if max_pixels is not None:
        max_pixels = index(max_pixels)
        if max_pixels < 0:
            raise ValueError('max_pixels must be nonnegative')
    if max_metadata_bytes is not None:
        max_metadata_bytes = index(max_metadata_bytes)
        if max_metadata_bytes < 0:
            raise ValueError('max_metadata_bytes must be nonnegative')

    if max_pixels is None and max_metadata_bytes is None:
        yield
        return

    if _get_context_limits is None:
        if max_pixels is not None:
            maximum_int = (1 << (native_ffi.sizeof('int') * 8 - 1)) - 1
            maximum_width = isqrt(max_pixels - 1) + 1 if max_pixels else maximum_int
            native_lib.heif_context_set_maximum_image_size_limit(
                context, min(maximum_width, maximum_int))
        yield
        return

    context = ffi.cast('struct heif_context*',
                       int(native_ffi.cast('uintptr_t', context)))
    limits = _get_context_limits(context)
    if max_pixels is not None:
        limits.max_image_size_pixels = max_pixels
        limits.max_memory_block_size = max_pixels * 4
        if limits.version >= 2:
            limits.max_total_memory = max_pixels * 4

    if max_metadata_bytes is None:
        yield

    else:
        max_memory_block_size = limits.max_memory_block_size
        limits.max_memory_block_size = max_metadata_bytes
        limits.max_color_profile_size = max_metadata_bytes
        if limits.version >= 2:
            max_total_memory = limits.max_total_memory
            limits.max_total_memory = max_metadata_bytes
        try:
            yield
        finally:
            limits.max_memory_block_size = max_memory_block_size
            if limits.version >= 2:
                limits.max_total_memory = max_total_memory
