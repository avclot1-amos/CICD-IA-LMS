#!/usr/bin/env python3
from pathlib import Path
import os,stat
root=Path('.')
assert (root/'public/.htaccess').is_file()
for p in (root/'public').rglob('*'):
    assert not p.is_symlink(),f'Symlink in document root: {p}'
    assert p.name not in {'.env','composer.json','composer.lock'},f'Secret/dependency file exposed: {p}'
    assert not p.name.endswith(('.sql','.bak','.key','.pem')),f'Private extension: {p}'
    assert not (p.stat().st_mode & stat.S_IWOTH),f'World writable: {p}'
assert not list((root/'public').rglob('vendor'))
print('PASS document-root inventory, symlinks, extensions, permissions')
