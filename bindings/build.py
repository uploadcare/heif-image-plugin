from pathlib import Path

from cffi import FFI


ffibuilder = FFI()
ffibuilder.cdef(Path(__file__).with_name('libheif_api.h').read_text())
ffibuilder.set_source('_heif_image_plugin._abi', None)


if __name__ == '__main__':
    ffibuilder.compile(verbose=True)
