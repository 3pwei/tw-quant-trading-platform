"""Measure unmanaged CPython files inside the image, without fetching packages."""
import hashlib
import json
import platform
import sys
import sysconfig
from pathlib import Path

assert platform.python_implementation() == 'CPython' and sys.version_info[:2] == (3, 14)
exe = Path(sys.executable).resolve(strict=True)
shared = (Path(sysconfig.get_config_var('LIBDIR')) / (sysconfig.get_config_var('INSTSONAME') or sysconfig.get_config_var('LDLIBRARY'))).resolve(strict=True)
assert exe.is_relative_to('/usr/local') and shared.is_relative_to('/usr/local')
print(json.dumps(dict(version=platform.python_version(), files={
    str(item): hashlib.sha256(item.read_bytes()).hexdigest() for item in (exe, shared)
})))
