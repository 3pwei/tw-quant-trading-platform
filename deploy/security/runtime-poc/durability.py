"""Executed inside each isolated container on the disposable role volume."""
import os, json, sys, ssl, sqlite3, ctypes
from pathlib import Path
import concurrent.futures
import importlib.util
import inspect
import logging
import traceback
import uuid
from tw_quant.auth import SQLiteAuthRepository

image = sys.argv[1]
fixed = image.startswith('min-')
ctx = ssl.create_default_context()
assert ctx.verify_mode == ssl.CERT_REQUIRED and ctx.check_hostname and ctx.get_ca_certs()
source = inspect.getsource(uuid.uuid4)
assert 'urandom' in source
paths = {line.split()[-1] for line in Path('/proc/self/maps').read_text().splitlines()
         if '/libsqlite3.so' in line}
assert len(paths) == 1
if fixed:
    assert sqlite3.sqlite_version == '3.55.0'
    for mod in ('_uuid', '_curses', '_curses_panel', 'readline'):
        assert importlib.util.find_spec(mod) is None
    for pattern in ('libuuid.so*', 'libncurses*.so*', 'libtinfo.so*', 'libreadline.so*'):
        assert not list(Path('/').glob('lib*/**/' + pattern))
        assert not list(Path('/usr').rglob(pattern))
    import hashlib
    hashes = {hashlib.sha256(x.read_bytes()).hexdigest() for root in ['/lib', '/usr', '/app']
              for x in Path(root).rglob('libsqlite3.so*') if x.is_file()}
    assert hashes == {hashlib.sha256(Path(next(iter(paths))).read_bytes()).hexdigest()}
    logging.warning('headless diagnostic')
    try:
        raise ValueError('diagnostic')
    except ValueError:
        assert 'ValueError: diagnostic' in traceback.format_exc()
else:
    assert sqlite3.sqlite_version == '3.46.1'
    assert importlib.util.find_spec('_uuid')
    ctypes.CDLL('libuuid.so.1')

with concurrent.futures.ThreadPoolExecutor(4) as executor:
    ids = list(executor.map(lambda _: uuid.uuid4(), range(256)))
assert len(set(ids)) == 256
assert all(x.version == 4 and uuid.UUID(hex=x.hex) == uuid.UUID(json.loads(json.dumps(str(x)))) == x for x in ids)
auth = SQLiteAuthRepository('/data/auth-poc.sqlite')
auth.bootstrap_admins(('offline@example.invalid',))
user = auth.user_by_email('offline@example.invalid')
assert str(uuid.UUID(user.user_id)) == user.user_id
auth.close()
db = '/data/compat.db'
con = sqlite3.connect(db, isolation_level=None)
assert con.execute('pragma journal_mode=wal').fetchone() == ('wal',)
con.execute('pragma foreign_keys=on')
con.executescript("""
CREATE TABLE IF NOT EXISTS owners(id TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY, owner TEXT REFERENCES owners(id),
    image TEXT, strategy TEXT, idem TEXT UNIQUE, created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX IF NOT EXISTS by_owner ON events(owner);
""")
con.execute('insert or ignore into owners values(?)', (user.user_id,))
assert con.execute('select id from owners').fetchall() == [(user.user_id,)]
previous = con.execute('select image,id,strategy,idem from events order by rowid').fetchall()
assert all(uuid.UUID(x).version == 4 for row in previous for x in row[1:])
if image.startswith('min-') and not image.endswith('fixture'):
    assert any(row[0].startswith('old-') for row in previous)
if image.startswith('old-') and any(row[0].startswith('min-') for row in previous):
    print('ROLLBACK_READ_OK', image, len(previous))
sql = 'insert into events(id,owner,image,strategy,idem) values(?,?,?,?,?)'
row = (str(ids[0]), user.user_id, image, ids[1].hex, ids[2].hex)
other = sqlite3.connect(db, isolation_level=None, timeout=0.05)
con.execute('begin immediate')
con.execute(sql, row)
assert other.execute('select count(*) from events').fetchone()[0] == len(previous)
try:
    other.execute('begin immediate')
except sqlite3.OperationalError as exc:
    assert exc.sqlite_errorcode == sqlite3.SQLITE_BUSY
else:
    raise AssertionError('unexpected concurrent writer')
con.execute('savepoint undo')
con.execute('delete from events')
con.execute('rollback to undo')
con.execute('release undo')
con.execute('commit')
other.execute('begin immediate')
other.execute('update events set image=?', ('discard',))
other.execute('rollback')
for bad in [row, (str(ids[3]), 'invalid', image, ids[4].hex, ids[5].hex)]:
    con.execute('begin')
    con.execute('delete from events where id=?', ('missing',))
    try:
        con.execute(sql, bad)
    except sqlite3.IntegrityError:
        con.execute('rollback')
    else:
        raise AssertionError('constraint violation accepted')
assert con.execute('select count(*) from events where datetime(created) is not null').fetchone()[0] == len(previous)+1
other.close()
print('SQLITE', sqlite3.sqlite_version, con.execute('select sqlite_source_id()').fetchone(),
      sorted(paths), con.execute('pragma compile_options').fetchall())
assert con.execute('pragma wal_checkpoint(truncate)').fetchone()[0] == 0
con.close()
ro = sqlite3.connect('file:'+db+'?mode=ro', uri=True)
for check in ('quick_check', 'integrity_check'):
    assert ro.execute('pragma '+check).fetchall() == [('ok',)]
assert not ro.execute('pragma foreign_key_check').fetchall()
assert ro.execute('select id,owner,image,strategy,idem from events order by rowid desc limit 1').fetchone() == row
ro.close()

# Existing repository contracts, without a broker adapter or any dispatch loop.
from test_broker_contract import TARGET, routed, BrokerOrder, BrokerOrderStatus, SQLiteLiveOrderRepository
from test_paper_broker_adapter import bar
from tw_quant.live.storage import SQLiteBarRepository

orders = SQLiteLiveOrderRepository('/data/storage-contract.sqlite')
fixture = routed()
order, created = orders.reserve(fixture)
if created:
    assert orders.outbox_state('client-1') == 'pending'
    assert orders.claim_next(TARGET) is not None
    accepted = BrokerOrder(order.request, BrokerOrderStatus.ACCEPTED, order.updated_at,
                           broker_order_id='synthetic-1')
    orders.finish_dispatch(accepted)
    assert orders.reserve_cancel(TARGET, 'owner-1', 'client-1')[1]
assert not orders.reserve_cancel(TARGET, 'owner-1', 'client-1')[1]
assert orders.outbox_state('client-1') == 'completed'
assert orders.cancel_outbox_state('client-1') == 'pending'
orders.close()
bars = SQLiteBarRepository('/data/market-contract.sqlite')
sample = bar()
if previous:
    assert bars.tick_seen('test-tick')
    assert bars.latest('TMF', 1)[0].close == sample.close
bars.save(sample)
bars.remember_tick('test-tick', sample.time)
bars.close()
print('OUTBOX_AND_BARS_OK', image)
