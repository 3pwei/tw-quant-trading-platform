# Offline runtime experiment

Run the branch-only Runtime Security PoC on a disposable Linux x86-64 Docker runner. The workflow prepares the same empty public provider wheel as CI. It uses no deployment credentials. Do not supply a real wheel. Only public reports are suitable for the artifact.

From the repository root, after the workflow fixture preparation step, run each command separately. The final command must return nonzero for any HIGH or CRITICAL, including the control images.

```sh
bash deploy/security/runtime-poc/run.sh
python deploy/staging/shioaji_capability.py image --image min-fixture
P8_PROBE_TEST_IMAGE=min-fixture python -m unittest discover -s tests -p test_p8_probe_timeout.py -v
python deploy/security/runtime-poc/check.py
bash deploy/security/runtime-poc/scan.sh
```

The Dockerfile is a suffix for the original build recipe. The source stage is local to the same build. Only the pinned Python base is pulled. BuildKit metadata, installed distribution metadata, resolved ELF paths, Debian package ownership, CycloneDX and full scan JSON belong in the runner evidence directory. The fixture uses the staging secret mount and digest check. Core is locked by URL and SHA-256 in uv.lock and checked by the tree verifier.

| Class | Inventory and boundary |
|---|---|
| Build | apt, signed Debian repositories, uv, pip, BuildKit secret, ldd and the collector stay outside the final root |
| Runtime | CPython 3.14, standard library, app, Core, native wheels, glibc loader, NSS, DNS configuration supplied by Docker, CA roots, timezone data, OpenSSL, SQLite, libffi, UUID and compiler runtime libraries resolved from ELF |
| Fixture | Shioaji 1.8.1, NumPy and compiled dependencies, empty public provider only |
| Diagnostic | Original GNU timeout and cat, Python health commands. Host Bash orchestrates P8 and P9 |
| Tests | Offline replay, paper and watchdog tests mounted or run on the runner. No production volumes |
| Excluded | Tk extension cannot resolve Tcl/Tk in slim. No application Tk imports. Headers and link inputs excluded from the headless slice |
| Unverified | Private wheel, late-loaded libraries outside exercised paths, external DNS and broker access, complete SBOM reconciliation, full deployment rollback |

The rollback simulation reuses only a fresh role-specific volume across A, B and A. Each new container is network-isolated. Timing uses Docker timestamps for Market and the first observed current-generation heartbeat for Worker. A health upper bound includes the Compose grace interval. Memory is a single Docker stats sample. These are diagnostic measurements, not a benchmark.

## Remediation controls

The old-* targets use the original Dockerfile suffix without any intervention. The min-* targets insert remediate.dockerfile in the disposable collector only. A single amd64 SQLite binary package from Debian sid is verified twice against the Debian download page SHA-256. No repository or key is added. Use only on isolated runners. Rebuild through the existing branch push workflow. Each role uses fresh disposable storage in slim, original, candidate, original, slim order. The candidate writes UUID-bearing rows and checkpoints before the original reopens them. Evidence includes per-image .sqlite logs, .id files, gates, complete JSON and both CycloneDX variants.
