from glob import glob
from io import BytesIO
from unittest import mock

import pytest
from PIL import Image, ImageCms, ImageFile, ImageOps, UnidentifiedImageError

from _heif_image_plugin import reader
from _heif_image_plugin._native import libheif_version
from _heif_image_plugin.errors import HeifError
from _heif_image_plugin.transformations import Transformations
from HeifImagePlugin import check_heif_magic

from . import avg_diff, respath


@pytest.mark.parametrize(
    'image_name',
    ['test1.heic', 'test2.heic', 'test3.heic', 'test4.heif']
)
def test_load_heic(image_name):
    image = Image.open(respath(image_name))
    image.load()


@pytest.mark.parametrize(
    'image_path',
    list(glob(respath('avif-sample-images', '*.avif')))
)
def test_load_avif(image_path, fox_ref_image):
    image = Image.open(image_path)

    if '.monochrome.' in image_path:
        image = image.convert('L')
        fox_ref_image = fox_ref_image.convert('L')

    avg_diffs = avg_diff(image, fox_ref_image, threshold=20)
    assert max(avg_diffs) <= 0.02


def test_open_image_exif():
    image = Image.open(respath('test1.heic'))

    assert image.info['exif'] is not None


def test_open_image_exif_none():
    image = Image.open(respath('test2.heic'))

    assert 'exif' not in image.info


def test_image_color_profile():
    image = Image.open(respath('test3.heic'))

    assert image.info['icc_profile'] is not None

    # Try to parse
    icc_profile = BytesIO(image.info['icc_profile'])
    icc_profile = ImageCms.getOpenProfile(icc_profile)


@mock.patch('_heif_image_plugin.reader.open',
            side_effect=HeifError(code=1, subcode=2, message='Error'))
def test_open_image_error(open_mock):
    with pytest.raises(IOError):
        Image.open(respath('test1.heic'))


@mock.patch('_heif_image_plugin.reader.open')
def test_open_image_ignores_unknown_metadata(open_mock):
    m = mock.MagicMock()
    m.size = (10, 20)
    m.mode = 'RGB'
    m.data = b'rgb' * 10 * 20
    m.transformations = Transformations(10, 20)
    m.metadata = [
        {'type': 'foo', 'data': 'bar'},
        {'type': 'bar', 'data': 'foo'},
    ]
    m.exif = None
    m.color_profile = None
    open_mock.return_value = m

    image = Image.open(respath('test1.heic'))

    assert image.size == (10, 20)
    assert image.mode == 'RGB'
    assert 'exif' not in image.info
    assert 'icc_profile' not in image.info


@mock.patch.object(reader, 'open', wraps=reader.open)
@pytest.mark.parametrize('max_pixels', [1_000_000, None])
def test_open_image_applies_pillow_error_threshold(
    open_mock, monkeypatch, max_pixels
):
    monkeypatch.setattr(Image, 'MAX_IMAGE_PIXELS', max_pixels)
    image = Image.open(respath('test2.heic'))
    try:
        open_mock.assert_called_once()
        assert open_mock.call_args.kwargs['max_pixels'] == (
            0 if max_pixels is None else 2 * max_pixels)
    finally:
        image.heif_file.close()
        image.close()


@mock.patch.object(reader, 'open', wraps=reader.open)
def test_zero_pillow_pixel_threshold_rejects_nonempty_image(open_mock, monkeypatch):
    monkeypatch.setattr(Image, 'MAX_IMAGE_PIXELS', 0)
    # Older libheif versions reject the image before Pillow checks its size.
    with pytest.raises(
        (Image.DecompressionBombError, UnidentifiedImageError)
    ) as caught:
        Image.open(respath('test2.heic'))
    assert open_mock.call_args.kwargs['max_pixels'] == 2
    if isinstance(caught.value, UnidentifiedImageError):
        with pytest.raises(HeifError) as native_error:
            reader.open(*open_mock.call_args.args, **open_mock.call_args.kwargs)
        assert native_error.value.code == 6
        assert native_error.value.subcode == 1000
        assert 'Image size' in native_error.value.message


@pytest.mark.parametrize(
    'magic',
    [
        b'heic', b'heix', b'heim', b'heis', b'hevc', b'hevx',
        b'hevm', b'hevs', b'mif1', b'msf1', b'avif', b'avis'
    ]
)
def test_check_heif_magic(magic):
    assert check_heif_magic(b'    ftyp%b    ' % magic)


def test_check_heif_magic_wrong():
    assert not check_heif_magic(b'    fytphey!    ')


@pytest.mark.parametrize('orientation', list(range(1, 9)))
def test_orientation(orientation, orientation_ref_image):
    image = Image.open(respath('orientation', f'Landscape_{orientation}.heic'))

    # There should be exif in each image, even if Orientation is 0
    assert 'exif' in image.info

    # There should be Orientation tag for each image
    exif = image.getexif()
    assert 0x0112 in exif

    native = libheif_version >= (1, 23, 7)
    assert exif[0x0112] == (1 if native else orientation)

    # Transposed image shoud be Landscape
    transposed = ImageOps.exif_transpose(image)
    assert transposed.size == (600, 450)

    if native:
        assert image.size == transposed.size
        assert image.tobytes() == transposed.tobytes()
    elif orientation != 1:
        assert image != transposed

    # The average diff between transposed and original image should be small
    avg_diffs = avg_diff(transposed, orientation_ref_image, threshold=20)
    assert max(avg_diffs) <= 0.02


def test_not_load_truncated(monkeypatch):
    monkeypatch.setattr(ImageFile, 'LOAD_TRUNCATED_IMAGES', False)
    image = Image.open(respath('test-crop.heic'))
    monkeypatch.setattr(ImageFile, 'LOAD_TRUNCATED_IMAGES', True)
    with pytest.raises(HeifError):
        image.load()


@mock.patch('PIL.ImageFile.LOAD_TRUNCATED_IMAGES', True)
def test_load_truncated(monkeypatch):
    image = Image.open(respath('test-crop.heic'))
    monkeypatch.setattr(ImageFile, 'LOAD_TRUNCATED_IMAGES', False)
    image.load()


def test_verify():
    image = Image.open(respath('test-crop.heic'))
    image.verify()
