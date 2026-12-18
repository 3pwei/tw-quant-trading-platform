"""Capture installed source references and native file identities offline."""
import hashlib
import json
import re
import sys
from pathlib import Path

imports = {}
native = {}
pattern = re.compile(r'\b(?:from|import)\s+(?:_?uuid|_?curses(?:_panel)?|readline)\b|\buuid[14678]\(')
for root in ('/usr/local', '/app', '/lib', '/usr/lib'):
    for path in Path(root).rglob('*'):
        if not path.is_file() or path.is_symlink():
            continue
        if path.suffix == '.py':
            rows = [i for i, line in enumerate(path.read_text(errors='replace').splitlines(), 1)
                    if pattern.search(line)]
            if rows:
                imports[str(path)] = rows
        elif '.so' in path.name:
            with path.open('rb') as stream:
                if stream.read(4) == b'\x7fELF':
                    stream.seek(0)
                    native[str(path)] = hashlib.file_digest(stream, 'sha256').hexdigest()
assert native and imports
print(json.dumps({'references': imports, 'native': native, 'python': sys.version}))
