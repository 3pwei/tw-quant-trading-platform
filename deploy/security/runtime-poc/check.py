import json
import subprocess
import time
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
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


# Passive timestamp sample. This does not invoke healthcheck or affect its deadline.
OBSERVE = """
import json, time
from pathlib import Path
marker = Path('/tmp/tw-quant-execution-generation')
state = Path('/run/tw-quant-execution/health.json')
end = time.monotonic() + 5
while time.monotonic() < end:
    if marker.exists() and state.exists():
        doc = json.loads(state.read_text())
        if doc['generation'] == marker.read_text().strip():
            print(doc['heartbeat_at'])
            break
    time.sleep(0.02)
"""


def check(image, volume):
    worker = image.endswith('worker')
    health = ['python', '-m', 'tw_quant.execution_service', 'healthcheck'] if worker else [
        'python', '-c', "import urllib.request; urllib.request.urlopen('http://localhost:8000/health/live', timeout=3)"]
    info = json.loads(docker('inspect', image))[0]
    assert info['Config']['User'] == '10001:10001'
    mounts = ['-v', volume + ':/data', '-v', volume + '-health:/run/tw-quant-execution' + ('' if worker else ':ro')]
    def probe():
        program = (base / 'probe.py').read_text() + (base / 'durability.py').read_text()
        program += '\nprint(json.dumps({d.name:d.version for d in md.distributions()},sort_keys=True))'
        result = docker('run', '--rm', *safe, *mounts, '-v', f'{Path.cwd()}/tests:/cases:ro', '-e', 'PYTHONPATH=/cases', image, 'python', '-c', program, image)
        with (out / (image+'.sqlite')).open('a') as log:
            print(result, file=log)
        return result
    (out / (image+".python")).write_text(docker("run", "--rm", *safe, image, "python", "-c", "import importlib.metadata as md,json;print(json.dumps({d.name:d.version for d in md.distributions()}))"))
    print(image, "image bytes", info["Size"], flush=True)
    if not image.startswith('base'):
        (out / (image + '.inventory')).write_text(docker('run', '--rm', *safe, image, 'cat', '/inventory.json'))
    packages = json.loads(probe().splitlines()[-1])
    (out / (image + '.python')).write_text(json.dumps(packages))
    if image == 'min-fixture':
        return
    if image.endswith("market"):
        for name in ["test_paper_recovery.py", "test_paper_broker_adapter.py", "test_replay_trading.py"]:
            docker("run", "--rm", *safe, "-v", f"{Path.cwd()}/tests/{name}:/cases/{name}:ro",
                   image, "python", "-m", "unittest", "discover", "-s", "/cases", "-p", name, "-v")
    if image == "min-market":
        for name in ['execution_targets', 'live_aggregator', 'paper_read_model',
                     'broker_contract', 'execution_worker', 'live_recovery_worker']:
            docker('run', '--rm', *safe, '-v', f'{Path.cwd()}/tests/test_{name}.py:/cases/test_{name}.py:ro',
                   image, 'python', '-m', 'unittest', 'discover', '-s', '/cases', '-v')
        suite = 'test_architecture_v2_runtime_data.ArchitectureV2RuntimeDataTests.'
        docker('run', '--rm', *safe, '-v', f'{Path.cwd()}/tests:/cases:ro', '-e', 'PYTHONPATH=/cases',
               image, 'python', '-m', 'unittest', '-v',
               suite+'test_new_backtest_and_runtime_lineage_is_exact_while_old_rows_are_unknown',
               suite+'test_risk_profiles_and_bindings_never_authorize_live_or_clear_kill_switch')
    start = time.monotonic()
    cid = docker('run', '-d', *safe, *mounts, image)
    try:
        for iteration in range(2):
            if iteration:
                docker('restart', cid)
                probe()
            # Use the same initial grace as Compose, with a single health request.
            grace_end = time.monotonic() + (10 if worker else 30)
            if worker:
                first = docker("exec", cid, "python", "-c", OBSERVE, timeout=5)
            time.sleep(max(0, grace_end - time.monotonic()))
            before = time.monotonic()
            docker('exec', cid, *health, timeout=5)
            latency = time.monotonic() - before
            if not worker:
                docker("exec", cid, "python", "-c",
                       "from websockets.sync.client import connect; import json\n"
                       "with connect('ws://127.0.0.1:8000/ws/market/TMF', open_timeout=3, close_timeout=1) as ws:"
                       " assert json.loads(ws.recv(timeout=3))['type']", timeout=5)
            if worker:
                data = json.loads(docker('exec', cid, 'cat', '/run/tw-quant-execution/health.json'))
                if iteration:
                    assert generation != data["generation"]
                generation = data["generation"]
                negative = subprocess.run(["docker", "exec", "-e", "LIVE_EXECUTION_GENERATION_PATH=/tmp/missing-poc", cid, *health], timeout=5)
                assert negative.returncode == 1
                for key, expected in dict(locked=True, enabled=False, connected=False,
                        ordering_enabled=False, execution_state='disabled', recovery_status='locked',
                        external_order_calls=0, external_cancel_calls=0).items():
                    assert type(data[key]) is type(expected) and data[key] == expected, key
            logs = subprocess.check_output(["docker", "logs", "--timestamps", cid],
                                           stderr=subprocess.STDOUT, text=True)
            marker = "live execution service started" if worker else "Application startup complete"
            timestamps = [line.split()[0] for line in logs.splitlines() if marker in line]
            started = docker("inspect", "-f", "{{.State.StartedAt}}", cid)
            def stamp(value):
                return datetime.fromisoformat(value.replace("Z", "+00:00"))
            startup = (stamp(timestamps[-1])-stamp(started)).total_seconds() if timestamps else None
            if worker and first:
                startup = (stamp(first) - stamp(started)).total_seconds()
            print(image, iteration, "startup", startup, "bytes", info['Size'], len(packages), 'health_ms', latency*1000,
                  'healthy_upper_bound_s', time.monotonic()-start,
                  docker('stats', '--no-stream', '--format', '{{.MemUsage}}', cid), flush=True)
            start = time.monotonic()
    except Exception:
        print(docker("logs", cid))
        raise
    finally:
        docker('rm', '-f', cid)


def sequence(role):
    volume = docker('volume', 'create')
    try:
        for prefix in (['min'] if role == 'fixture' else ['base', 'old', 'min', 'old', 'base']):
            check(prefix + '-' + role, volume)
    finally:
        docker('volume', 'rm', volume, volume + '-health')


with ThreadPoolExecutor(max_workers=3) as pool:
    list(pool.map(sequence, ["worker", "market", "fixture"]))
