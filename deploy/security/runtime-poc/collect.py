"""Build only. Preserve Debian records and file ownership evidence for every slice."""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

root = Path('/rootfs')
root.mkdir()
owners = {}
for listing in Path('/var/lib/dpkg/info').glob('*.list'):
    for item in listing.read_text().splitlines():
        owners[item] = listing.stem.split(':')[0]
records = {}
for record in Path('/var/lib/dpkg/status').read_text().strip().split('\n\n'):
    records[record.splitlines()[0].split()[1]] = record

inventory = {}
edges = {}


def include(path, generated=None):
    p = Path(path)
    dst = root / p.relative_to('/')
    dst.parent.mkdir(parents=True, exist_ok=True)
    if p.is_dir():
        shutil.copytree(p, dst, dirs_exist_ok=True)
    else:
        shutil.copy2(p, dst)
    if path.startswith("/lib64/"):
        owners.setdefault(path, owners.get("/usr" + path))
    if path.startswith("/usr/lib/"):
        owners.setdefault(path, owners.get(path[4:]))
    if path.startswith("/lib/"):
        owners.setdefault(path, owners.get("/usr" + path))
    name = generated or owners.get(path) or owners.get(str(p.resolve())) or owners.get(path.removeprefix('/usr'))
    if not name or name not in records:
        raise ValueError(path)
    inventory[path] = name


for path, package in {
    '/etc/passwd': 'base-passwd', '/etc/group': 'base-passwd',
    '/etc/nsswitch.conf': 'libc-bin', '/etc/os-release': 'base-files',
    '/etc/debian_version': 'base-files', '/etc/ssl/certs': 'ca-certificates',
    '/usr/share/zoneinfo': 'tzdata', '/etc/ssl/openssl.cnf': 'openssl',
    '/usr/bin/timeout': 'coreutils', '/usr/bin/cat': 'coreutils',
}.items():
    include(path, package)

for base in ['/usr/local', '/app', '/usr/bin/timeout', '/usr/bin/cat']:
    directory = Path(base)
    for obj in directory.rglob('*') if directory.is_dir() else [directory]:
        if not obj.is_file() or obj.is_symlink():
            continue
        with obj.open('rb') as stream:
            if stream.read(4) != b'\x7fELF':
                continue
            stream.seek(16)
            if int.from_bytes(stream.read(2), "little") == 1:  # ET_REL, link input only
                continue
        result = subprocess.run(['ldd', str(obj)], capture_output=True, text=True)
        if "not found" in result.stdout and obj.parent.name.endswith(".libs"):
            result = subprocess.run(["ldd", str(obj)], capture_output=True, text=True,
                                    env=dict(os.environ, LD_LIBRARY_PATH=str(obj.parent)))
        if result.returncode or 'not found' in result.stdout:
            raise ValueError((obj, result.stdout, result.stderr))
        edges[str(obj)] = re.findall(r'(/[^\s]+) \(0x', result.stdout)
        for lib in edges[str(obj)]:
            if not lib.startswith(('/app/', '/usr/local/')) and lib not in inventory:
                include(lib)
for path in Path('/usr/lib').glob('*/libnss_*.so.2'):
    if path.name in ('libnss_dns.so.2', 'libnss_files.so.2'):
        include(str(path))
packages = sorted(set(inventory.values()))
for name in packages:
    include('/usr/share/doc/' + name + '/copyright', name)
status = root / 'var/lib/dpkg/status'
status.parent.mkdir(parents=True)
status.write_text(''.join(records[name] + '\n\n' for name in packages))
(root / 'inventory.json').write_text(json.dumps(dict(files=inventory, elf=edges, packages=packages)))
for path in ['data', 'run/tw-quant-execution']:
    target = root / path
    target.mkdir(mode=0o750, parents=True)
    shutil.chown(target, 10001, 10001)
