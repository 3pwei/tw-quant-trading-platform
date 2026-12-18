import json
import subprocess
import time
from pathlib import Path
import os

out = Path(os.environ['RUNNER_TEMP']) / 'evidence'
base = Path(__file__).resolve().parent
replay = out.parent / 'replay.csv'
replay.write_text('exchange_time,symbol,contract,price,volume,sequence\n' + ''.join(
    f'2026-08-24T15:00:{i:02}+08:00,TMF,TMFTEST,100,1,{i}\n' for i in range(60)))
safe = ['--network', 'none', '--read-only', '--cap-drop', 'ALL', '--security-opt',
        'no-new-privileges', '--pids-limit', '256', '--cpus', '1', '--memory', '768m',
        '--tmpfs', '/tmp:rw,noexec,nosuid,nodev,size=64m,uid=10001,gid=10001,mode=1770',
        '-e', 'PLATFORM_ENVIRONMENT=test', '-e', 'MARKET_DB_PATH=/data/market.sqlite3', '-e', 'MARKET_DATA_PROVIDER=replay',
        '-e', 'MARKET_REPLAY_CSV=/replay.csv', '-v', str(replay)+':/replay.csv:ro',
        '-e', 'BROKER_PROVIDER=disabled', '-e', 'LIVE_TRADING_ENABLED=false']


def docker(*args, timeout=60):
    return subprocess.check_output(['docker', *args], text=True, timeout=timeout).strip()


def check(image, volume):
    worker = image.endswith('worker')
    health = ['python', '-m', 'tw_quant.execution_service', 'healthcheck'] if worker else [
        'python', '-c', "import urllib.request; urllib.request.urlopen('http://localhost:8000/health/live', timeout=3)"]
    info = json.loads(docker('inspect', image))[0]
    assert info['Config']['User'] == '10001:10001'
    mounts = ['-v', volume + ':/data', '-v', volume + '-health:/run/tw-quant-execution' + ('' if worker else ':ro')]
    def probe():
        return docker(
            'run', '--rm', *safe, *mounts, image, 'python', '-c', (base / 'probe.py').read_text())
    packages = json.loads(probe().splitlines()[-1])
    (out / (image + '.python')).write_text(json.dumps(packages))
    if image.startswith('min'):
        (out / (image + '.inventory')).write_text(docker('run', '--rm', *safe, image, 'cat', '/inventory.json'))
    if image == 'min-fixture':
        return
    start = time.monotonic()
    cid = docker('run', '-d', *safe, *mounts, image)
    try:
        for iteration in range(2):
            if iteration:
                docker('restart', cid)
                probe()
            # Use the same initial grace as Compose, with a single health request.
            time.sleep(10 if worker else 30)
            before = time.monotonic()
            docker('exec', cid, *health, timeout=5)
            latency = time.monotonic() - before
            if worker:
                data = json.loads(docker('exec', cid, 'cat', '/run/tw-quant-execution/health.json'))
                for key, expected in dict(locked=True, enabled=False, connected=False,
                        ordering_enabled=False, execution_state='disabled', recovery_status='locked',
                        external_order_calls=0, external_cancel_calls=0).items():
                    assert type(data[key]) is type(expected) and data[key] == expected, key
            print(image, iteration, info['Size'], len(packages), 'health_ms', latency*1000,
                  'healthy_upper_bound_s', time.monotonic()-start,
                  docker('stats', '--no-stream', '--format', '{{.MemUsage}}', cid), flush=True)
            start = time.monotonic()
    except Exception:
        print(docker("logs", cid))
        raise
    finally:
        docker('rm', '-f', cid)


for role in ['worker', 'market', 'fixture']:
    volume = docker('volume', 'create')
    try:
        for prefix in (['min'] if role == 'fixture' else ['base', 'min', 'base']):
            check(prefix + '-' + role, volume)
    finally:
        docker('volume', 'rm', volume, volume + '-health')
