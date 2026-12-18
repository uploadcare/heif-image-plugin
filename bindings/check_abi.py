"""Check the CFFI declarations against the installed libheif-binary headers."""

import os
import platform
import re
import subprocess
import sys
from pathlib import Path

import libheif_binary

from .build import ffibuilder as ffi


version = libheif_binary.get_version()
header = Path(__file__).with_name('libheif_api.h').read_text()
checks = [
    '#include <stddef.h>',
    '#include <libheif/heif.h>',
    '#include <libheif/heif_properties.h>',
]


def check(expression, expected):
    checks.append(f'_Static_assert({expression} == {expected}, "{expression}");')


for name in re.findall(r'^enum (\w+) \{', header, re.MULTILINE):
    enum = ffi.typeof('enum ' + name)
    check(f'sizeof(enum {name})', ffi.sizeof(enum))
    for value, constant in enum.elements.items():
        check(constant, value)

for name in ffi.list_types()[1]:
    if name == 'heif_security_limits' and version < (1, 19):
        continue
    struct = ffi.typeof('struct ' + name)
    if struct.fields is None:
        continue
    # Only these structures are returned by value, allocated here or embedded.
    # libheif can append fields to the other structures it allocates.
    if name in ('heif_error', 'heif_writer', 'heif_color_conversion_options'):
        check(f'sizeof({struct.cname})', ffi.sizeof(struct))
    for field, info in struct.fields:
        if field == 'max_total_memory' and version < (1, 20):
            continue
        check(f'offsetof({struct.cname}, {field})', info.offset)
        check(f'sizeof((({struct.cname} *)0)->{field})', ffi.sizeof(info.type))

# Redeclare the functions so the compiler also checks their signatures.
for declaration in re.findall(r'^[\w *]+ heif_\w+\([^;]+\);', header, re.MULTILINE):
    if 'heif_context_get_security_limits(' in declaration and version < (1, 19):
        continue
    checks.append(declaration)

compiler = ['clang' if sys.platform == 'win32' else 'cc']
if sys.platform == 'darwin':
    # Check the Python ABI even when the compiler runs outside Rosetta.
    compiler.extend(['-arch', platform.machine()])
    if os.environ.get('MACOS_HOST_ARCH') == 'arm64':
        compiler = ['arch', '-arm64', *compiler]
include = libheif_binary.get_build_config()['include_dirs'][0]
subprocess.run([*compiler, '-std=c11', '-fsyntax-only', '-x', 'c', '-I', include, '-'],
               input='\n'.join(checks), text=True, check=True)
