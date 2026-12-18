from __future__ import annotations

import atexit

from . import _security
from ._native import ffi, lib, libheif_version
from .errors import assert_success
from .metadata import read_color_profile, read_metadata
from .transformations import read_transformations


assert_success(lib.heif_init(ffi.NULL))
atexit.register(lib.heif_deinit)


# Fixed by libheif commit 098da51c (AVIF chroma parsing) and PR #1930.
is_buggy_avif_chroma_reporting = libheif_version < (1, 19, 0)
is_buggy_420_bilinear = libheif_version < (1, 23, 6)


def _keep_alive(release, *refs):
    def callback(pointer):
        release(pointer)
    callback._refs = refs
    return callback


def _enable_bilinear_upsampling(handle, options):
    if is_buggy_avif_chroma_reporting:
        return

    source_colorspace = ffi.new('enum heif_colorspace *')
    source_chroma = ffi.new('enum heif_chroma *')
    error = lib.heif_image_handle_get_preferred_decoding_colorspace(
        handle, source_colorspace, source_chroma,
    )
    if error.code != 0 or source_colorspace[0] != lib.heif_colorspace_YCbCr:
        return
    if source_chroma[0] == lib.heif_chroma_420:
        if is_buggy_420_bilinear:
            return
    elif source_chroma[0] not in (lib.heif_chroma_422, lib.heif_chroma_444):
        return

    conversion = options.color_conversion_options
    conversion.preferred_chroma_upsampling_algorithm = (
        lib.heif_chroma_upsampling_bilinear)
    conversion.only_use_preferred_chroma_algorithm = 1


class HeifImage:
    def __init__(self, context, handle, *, apply_transformations):
        self._context = context
        self._handle = handle
        self.apply_transformations = apply_transformations
        if apply_transformations:
            self.size = (lib.heif_image_handle_get_width(handle),
                         lib.heif_image_handle_get_height(handle))
        else:
            self.size = (lib.heif_image_handle_get_ispe_width(handle),
                         lib.heif_image_handle_get_ispe_height(handle))
        self.has_alpha = bool(lib.heif_image_handle_has_alpha_channel(handle))
        self.mode = 'RGBA' if self.has_alpha else 'RGB'
        self.bit_depth = lib.heif_image_handle_get_luma_bits_per_pixel(handle)
        self.transformations = read_transformations(context, handle)
        self.metadata = read_metadata(handle)
        self.color_profile = read_color_profile(handle)
        self.exif = None
        self.data = None
        self.stride = None

    def load(self, *, strict_decoding: bool = True) -> 'HeifImage':
        if self._handle is None:
            return self
        options = ffi.gc(lib.heif_decoding_options_alloc(),
                         lib.heif_decoding_options_free)
        options.ignore_transformations = int(not self.apply_transformations)
        options.convert_hdr_to_8bit = 1
        options.strict_decoding = int(strict_decoding)
        chroma = (lib.heif_chroma_interleaved_RGBA if self.has_alpha
                  else lib.heif_chroma_interleaved_RGB)
        out = ffi.new('struct heif_image **')
        image = None
        try:
            _enable_bilinear_upsampling(self._handle, options)
            assert_success(lib.heif_decode_image(
                self._handle, out, lib.heif_colorspace_RGB, chroma, options,
            ))
            context = self._context

            def release_image(pointer):
                # libheif accounts decoded memory against its originating context.
                lib.heif_image_release(pointer)
                ffi.release(context)

            image = ffi.gc(out[0], release_image)
            self._context = None
            stride = ffi.new('int *')
            plane = lib.heif_image_get_plane_readonly(
                image, lib.heif_channel_interleaved, stride,
            )
            plane = ffi.gc(plane, _keep_alive(lambda pointer: None, image),
                           size=stride[0] * self.size[1])
            self.stride = stride[0]
            self.data = ffi.buffer(plane, self.stride * self.size[1])
        finally:
            # A decoder can return an allocated image alongside an error.
            if out[0] != ffi.NULL and image is None:
                lib.heif_image_release(out[0])
            self.close()
        return self

    def close(self) -> None:
        if self._handle is not None:
            ffi.release(self._handle)
        if self._context is not None:
            ffi.release(self._context)
        self._handle = None
        self._context = None


def open(data: bytes, *, apply_transformations: bool = True,
         decode_threads: int | None = None,
         max_pixels: int | None = None,
         max_metadata_bytes: int | None = None) -> HeifImage:
    """Open an image without decoding its pixels.

    decode_threads: Maximum background threads for tile decoding.
        None preserves the libheif default. 0 decodes tiles in the calling thread.
    max_pixels: Pixel cap and decoding memory budget of four bytes per pixel.
        None preserves native defaults; 0 disables these limits.
    max_metadata_bytes: Opening block/total memory and ICC-profile cap in bytes.
        0 disables these caps; None preserves the native ICC-profile cap and
        uses the pixel-derived memory budget only if max_pixels is explicit.
        After metadata extraction, block/total memory limits return to native
        defaults or the explicit pixel-derived budget. The ICC cap remains.
    """
    buffer = ffi.from_buffer(data)
    context = ffi.gc(lib.heif_context_alloc(),
                     _keep_alive(lib.heif_context_free, buffer), size=len(data))
    out = ffi.new('struct heif_image_handle **')
    handle = None
    try:
        if decode_threads is not None:
            lib.heif_context_set_max_decoding_threads(context, decode_threads)
        with _security.opening_limits(context, max_pixels, max_metadata_bytes):
            assert_success(lib.heif_context_read_from_memory_without_copy(
                context, buffer, len(data), ffi.NULL,
            ))
            assert_success(lib.heif_context_get_primary_image_handle(context, out))
            handle = ffi.gc(out[0], _keep_alive(lib.heif_image_handle_release, context))
            image = HeifImage(context, handle,
                              apply_transformations=apply_transformations)
        return image
    except Exception:
        if handle is not None:
            ffi.release(handle)
        elif out[0] != ffi.NULL:
            lib.heif_image_handle_release(out[0])
        ffi.release(context)
        raise


def check(data: bytes) -> bool:
    return lib.heif_check_filetype(data, len(data)) != lib.heif_filetype_no
