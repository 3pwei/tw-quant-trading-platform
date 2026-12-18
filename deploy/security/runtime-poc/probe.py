import asyncio
import ctypes
import importlib.metadata as md
import json
import multiprocessing
import os
import socket
import sqlite3
import ssl
import sys
import zoneinfo
from pathlib import Path

assert sys.version_info[:2] == (3, 14)
assert os.getuid() == os.getgid() == 10001
assert ssl.create_default_context().get_ca_certs()
assert socket.getaddrinfo('localhost', 8000)
assert zoneinfo.ZoneInfo('Asia/Taipei')
asyncio.run(asyncio.sleep(0))
child = multiprocessing.Process(target=int, args=('1',))
child.start()
child.join(3)
assert child.exitcode == 0
import numpy
import websockets
from tw_quant.strategy_registry import get_strategy_services

assert get_strategy_services().catalog() == []
p = Path('/data/poc.db')
os.umask(0o077)
a = sqlite3.connect(p)
assert a.execute('pragma journal_mode=wal').fetchone() == ('wal',)
b = sqlite3.connect(p)
if p.stat().st_size and a.execute("select count(*) from sqlite_master where name='probe'").fetchone()[0]:
    assert b.execute('select * from probe').fetchall() == [(2,)]
else:
    a.execute('create table probe(n)')
    a.execute('insert into probe values(1)')
    a.execute('update probe set n=2')
    a.commit()
a.execute('update probe set n=3')
assert b.execute('select * from probe').fetchall() == [(2,)]
a.rollback()
backup = sqlite3.connect('/tmp/backup')
a.backup(backup)
restored = sqlite3.connect(':memory:')
backup.backup(restored)
assert restored.execute('pragma integrity_check').fetchone() == ('ok',)
assert restored.execute('select * from probe').fetchall() == [(2,)]
assert p.stat().st_uid == 10001 and not p.stat().st_mode & 0o077
inv = Path('/inventory.json')
if inv.exists():
    for obj, libs in json.loads(inv.read_text())['elf'].items():
        for filename in [obj, *libs]:
            assert Path(filename).is_file(), filename
    assert not any(Path(x).exists() for x in ['/bin/sh', '/bin/bash', '/usr/bin/apt'])
    for lib in ['libsqlite3.so.0', 'libffi.so.8', 'libuuid.so.1']:
        ctypes.CDLL(lib)
if Path("/app/staging_composition.py").exists():
    from types import SimpleNamespace
    from tw_quant.broker.shioaji_production import ShioajiProductionExecutionClient as Client
    assert md.version("shioaji") == "1.8.1"
    contract = SimpleNamespace(code="TMFTEST")
    api = SimpleNamespace(Contracts=SimpleNamespace(Futures={contract.code: contract}))
    assert Client._contract(api, contract.code) is contract
print(json.dumps({d.name: d.version for d in md.distributions()}, sort_keys=True))
