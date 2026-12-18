import subprocess
import sys


def test_native_writer_does_not_import_pillow():
    result = subprocess.run(
        [sys.executable, '-c',
         'import sys; from _heif_image_plugin import writer; '
         'assert not any(name == "PIL" or name.startswith("PIL.") '
         'for name in sys.modules)'],
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
