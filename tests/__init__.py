import os.path
from types import SimpleNamespace
from unittest import mock

from PIL import ImageChops


def respath(*path):
    return os.path.join(os.path.dirname(__file__), 'images', *path)


def avg_diff(im1, im2, *, threshold=0):
    assert im1.size == im2.size
    assert im1.mode == im2.mode

    size = im1.width * im1.height

    histos = [
        ImageChops.difference(ch1, ch2).histogram()
        for ch1, ch2 in zip(im1.split(), im2.split())
    ]
    return [
        sum(i * val for i, val in enumerate(histo[threshold:])) / size / 256
        for histo in histos
    ]


def library_proxy(lib, *, spy=False):
    attributes = {}
    for name in dir(lib):
        # CFFI lists the optional getter even if libheif predates it.
        if name.startswith('_') or name == 'heif_context_get_security_limits':
            continue
        value = getattr(lib, name)
        if spy and callable(value):
            value = mock.Mock(wraps=value)
        attributes[name] = value
    return SimpleNamespace(**attributes)
