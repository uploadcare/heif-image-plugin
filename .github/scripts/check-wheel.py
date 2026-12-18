import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

from packaging.utils import parse_wheel_filename


wheel = Path(sys.argv[1])
platform = sys.argv[2]
_, _, _, tags = parse_wheel_filename(wheel.name)
assert tags
assert all(tag.interpreter == 'cp39' and tag.abi == 'abi3'
           and tag.platform == platform for tag in tags), tags

with ZipFile(wheel) as archive, tempfile.TemporaryDirectory() as directory:
    metadata, = [name for name in archive.namelist()
                 if name.endswith('.dist-info/WHEEL')]
    metadata_tags = {line.removeprefix('Tag: ') for line in
                     archive.read(metadata).decode().splitlines()
                     if line.startswith('Tag: ')}
    assert metadata_tags == {str(tag) for tag in tags}
    filename = '_libheif.pyd' if platform.startswith('win_') else '_libheif.abi3.so'
    extension, = [name for name in archive.namelist()
                  if name.endswith('/' + filename)]
    assert not any('libheif_binary/' in name or name.endswith(('.dylib', '.dll'))
                   or 'libheif.so' in name for name in archive.namelist())
    path = Path(directory) / filename
    path.write_bytes(archive.read(extension))
    path = str(path)
    if platform.startswith('win_'):
        import pefile

        with pefile.PE(path) as binary:
            machine = {'win_amd64': 0x8664, 'win_arm64': 0xaa64}[platform]
            assert binary.FILE_HEADER.Machine == machine
            imports = {entry.dll.lower() for entry in binary.DIRECTORY_ENTRY_IMPORT}
            assert b'libheif.dll' in imports, imports
            assert {dll for dll in imports if dll.startswith(b'python')} == {
                b'python3.dll'}, imports
    elif platform.endswith('universal2'):
        archs = subprocess.check_output(['lipo', '-archs', path], text=True)
        assert set(archs.split()) == {'arm64', 'x86_64'}, archs
        dependencies = subprocess.check_output(
            ['otool', '-arch', 'all', '-L', path], text=True)
        print(dependencies)
        assert dependencies.count('@rpath/libheif.1.dylib ') == 2, dependencies
        for line in dependencies.splitlines()[1:]:
            if line.endswith(':'):
                continue
            dependency = line.strip().split()[0]
            assert dependency.startswith(('@', '/usr/lib/', '/System/Library/'))
        commands = subprocess.check_output(
            ['otool', '-arch', 'all', '-l', path], text=True)
        for line in commands.splitlines():
            if line.strip().startswith('path '):
                assert line.strip().split()[1].startswith('@')
    else:
        header = subprocess.check_output(['readelf', '-h', path], text=True)
        assert ('AArch64' if platform.endswith('aarch64') else
                'Advanced Micro Devices X86-64') in header
        dynamic = subprocess.check_output(['readelf', '-d', path], text=True)
        print(dynamic)
        assert 'Shared library: [libheif.so.1]' in dynamic
        for line in dynamic.splitlines():
            if '(RPATH)' in line or '(RUNPATH)' in line:
                paths = line.split('[', 1)[1].split(']', 1)[0].split(':')
                assert all(value.startswith('$ORIGIN') for value in paths)
