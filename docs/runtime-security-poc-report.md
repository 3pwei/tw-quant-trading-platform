# Python runtime security experiment

Base 9b14d05378565c07299dcf8a3e5f21d7560f4d02. [Security 198](https://github.com/3pwei/tw-quant-trading-platform/actions/runs/50200550438/job/154820517888) recorded the same 49 HIGH findings in each public Python image. The Gateway separately has CVE-2026-116587 in go-jose/v3 v3.0.5. All release decisions remain blocked. No private integration was performed.

## Architecture

A uses the existing signed Debian updates on digest-pinned Python slim. It is the rollback control, retains package management and shell diagnostics and has the lowest maintenance overhead. B is a custom Debian 13 distroless experiment assembled from A in scratch. Reusing its exact interpreter avoids changing CPython ABI, glibc, wheel hashes and lock resolution. No package manager can update the final slice. Rebuild on every upstream update, review native edges, copyright and status records and retest. The retained coreutils package includes the original timeout and cat commands. Deployment Bash scripts run on the host. The full shell orchestration test still uses A. C (Ubuntu Chiseled) would require a second distribution security feed, matching Python build, new library resolution, package attribution and licensing evidence. Those costs and C's actual CVE count are unmeasured. No Alpine compatibility assumption.

## Original findings per image

Versions from the Trivy table. U covers bsdutils 1:2.41.5-0+deb13u1, login 1:4.16.0-2+really2.41.5-0+deb13u1, libblkid1, liblastlog2-2, libmount1, libsmartcols1, libuuid1, mount and util-linux 2.41.5-0+deb13u1. Each U row accounts for nine findings. No fixed version was shown. A blank fix field alone cannot establish upstream status.

| CVE | Original binary and version | Proposed handling | Status |
|---|---|---|---|
| CVE-2026-76642 | U | retain required UUID ABI | STILL_AFFECTED |
| CVE-2026-78408 | U | retain required UUID ABI | STILL_AFFECTED |
| CVE-2026-78409 | U | retain required UUID ABI | STILL_AFFECTED |
| CVE-2026-78410 | U | retain required UUID ABI | STILL_AFFECTED |
| CVE-2026-91094 | dpkg 1.22.22 | omit executable, retain package records | REMOVED |
| CVE-2026-54369 | libacl1 2.3.2-2+b1 | no ACL linkage in cat or timeout | REMOVED |
| CVE-2025-69720 | libncursesw6, libtinfo6, ncurses-base 6.5+20250216-2 | retain curses ABI | STILL_AFFECTED |
| CVE-2026-119373 | libsqlite3-0 3.46.1-7+deb13u2 | retain SQLite pending update | STILL_AFFECTED |
| CVE-2026-119374 | libsqlite3-0 3.46.1-7+deb13u2 | retain SQLite pending update | STILL_AFFECTED |
| CVE-2026-119379 | libsqlite3-0 3.46.1-7+deb13u2 | retain SQLite pending update | STILL_AFFECTED |
| CVE-2026-119586 | libsqlite3-0 3.46.1-7+deb13u2 | retain SQLite pending update | STILL_AFFECTED |
| CVE-2026-16742 | libsystemd0, libudev1 257.13-1~deb13u1 | no systemd or udev ELF edges | REMOVED |
| CVE-2026-9538 | perl-base 5.40.1-6+deb13u1 | omit Perl runtime | REMOVED |

Retained binary versions are inherited unchanged from A. No fixes credited without comparative evidence.

## First paired scan

[Run 3](https://github.com/3pwei/tw-quant-trading-platform/actions/runs/50209910527) used Trivy 0.70.0 and DB SHA-256 d563217f3507c7eeb92b7c56ea3a55543e6da4bbd9d43f4b6d872feb88cc9e0e. All five images built. Offline Shioaji and watchdog passed. The minimal SSL default context loaded no CA roots. This run is useful for package analysis only. Package removals above reflect absent binaries in the slice recipe and absence from both Trivy JSON and CycloneDX. No vulnerability was patched.

| Per public role | Slim | Slice | Difference |
|---|---:|---:|---:|
| Debian packages | 87 | 23 | -64 |
| Unique Python package names | 37 | 37 | 0 |
| CRITICAL | 0 | 0 | 0 |
| HIGH | 49 | 10 | -39 |
| Unique HIGH or CRITICAL CVEs | 13 | 9 | -4 |
| Fixable CVEs | 0 | 0 | 0 |
| Without a listed fix | 13 | 9 | -4 |

The fixture contains 39 Python package names including Shioaji and the empty provider. NumPy is 2.5.3. All scanned package names and full versions were present in the corresponding CycloneDX files. Four util-linux findings survive on libuuid1, two ncurses findings on libncursesw6 and libtinfo6 and four SQLite findings on libsqlite3-0. Removing flagged shared libraries would break the native closure. Await signed distribution fixes or evaluate a separately pinned glibc distribution. Keep the Gateway fix independent.

## Paired validation after restoring CA discovery

[Run 5 logs](https://github.com/3pwei/tw-quant-trading-platform/actions/runs/50210693671/job/154854170181) at 94d336ae38bf1f24c5c72f53885f49b0320922b2. [Public evidence](https://github.com/3pwei/tw-quant-trading-platform/actions/runs/50210693671/artifacts/17189495172) includes JSON, CycloneDX, distribution metadata, native edges and BuildKit provenance. Trivy 0.70.0 used one frozen DB (SHA-256 0a727b8d6191a334f86fa28b8b44217f0f5c9d39a568075f12b7bc07ab9ca3a1) for all five images. This independent pair reproduced every package and vulnerability count above. The comparison uses only matching scans within a run.

| First start, single sample | Baseline | PoC | Difference |
|---|---:|---:|---:|
| Market image bytes | 145032572 | 86275683 | -58756889 |
| Worker image bytes | 145032325 | 86275599 | -58756726 |
| Market startup, seconds | 2.380 | 2.436 | +0.056 |
| Worker time to verified healthy, upper bound in seconds | 11.210 | 11.306 | +0.096 |
| Market memory, MiB | 94.77 | 94.56 | -0.21 |
| Worker memory, MiB | 69.38 | 69.38 | 0 |
| Market health, ms | 241.58 | 253.69 | +12.11 |
| Worker health, ms | 488.47 | 557.80 | +69.33 |

Docker inspect reports local image size. Health latency includes docker exec. Worker INFO startup logs were absent, so the bounds include a 10 second grace and cannot measure exact startup. Later runs sample the first current-generation heartbeat separately. Do not infer a performance regression or improvement from one shared runner.

The public runtime tests passed. The SSL fix explicitly points OpenSSL at the Debian CA bundle. SQLite CRUD, WAL, overlapping connections, rollback, backup, restore, integrity, ownership, application schema reuse and restart ran on disposable volumes. Both roles passed A to B to A with restarts. Market replay, WebSocket, registry, paper and replay tests ran offline. The worker rejected a missing generation marker and changed generation after restart. It reported locked true, enabled false, ordering_enabled false, connected false, execution_state disabled, recovery_status locked and zero external orders and cancels.

The native inventory records 199 ELF objects for the public slice and 201 for the fixture. Shioaji adds its CLI and _core.abi3.so. The latter links libm, libc, pthread, dl, rt and the glibc loader. NumPy uses wheel-bundled OpenBLAS, gfortran and quadmath plus system libstdc++ and libgcc. CPython _uuid, _curses and _sqlite3 retain libuuid1 2.41.5-0+deb13u1, libncursesw6 and libtinfo6 6.5+20250216-2, and libsqlite3-0 3.46.1-7+deb13u2 respectively. The original timeout and cat link only libc and the loader. No libacl1 is required. Shioaji capability, synthetic contract lookup and the container-local watchdog passed without an account.

**Decision.** Public fixture feasibility passed. Security failed. Promotion remains blocked. Continue testing B only as an isolated option. A private provider check, full release provenance, deployment diagnostics, independent license review of redistributed slices and release rollback acceptance remain outstanding. No private artifacts, published images, deployment or approval changes are part of this experiment.

## SBOM scope

The original Trivy CycloneDX files enumerate OS packages and wheels but omit unmanaged CPython. Subsequent runs also retain an additive CycloneDX copy with the observed CPython version and SHA-256 of both the executable and libpython. This improves inventory only. It does not add independent CVE matching for CPython or statically bundled native code. Review upstream interpreter security before promotion.

## Remediation experiment

[Run 8](https://github.com/3pwei/tw-quant-trading-platform/actions/runs/50306655852/job/155174042804) at 3248d6895df931ff7d2deb706a643f630fbee38f used Trivy 0.70.0, linux/amd64 and DB SHA-256 6e5e24f6085fd612f1af2cbd996c32e260d39c1b60a56ba36ef2b1cf29be5eb8. The [artifact](https://github.com/3pwei/tw-quant-trading-platform/actions/runs/50306655852/artifacts/17232600520) includes per-image IDs, BuildKit metadata, complete JSON, CycloneDX, SHA-256, inventory and SQLite output. Reproduce with the branch workflow and the commands in the PoC README. Every HIGH gate returned failure. The control uses the unchanged Dockerfile suffix at 99283a4bdf78d1e9d964ada9894ffe8ff8d41ef2.

Values separated by a slash are Market / Worker. Times and memory use the first sample per role. Health includes docker exec. Worker startup measures first observed current-generation heartbeat. Performance comparisons are indicative only.

| Metric | Slim | Original PoC | Remediated PoC |
|---|---:|---:|---:|
| Image bytes | 145032862 / 145032615 | 86276036 / 86275952 | 85939640 / 85939556 |
| Debian packages | 87 | 23 | 19 |
| Python packages | 37 | 37 | 37 |
| HIGH findings | 49 | 10 | 4 |
| Unique HIGH CVEs | 13 | 9 | 4 |
| CRITICAL | 0 | 0 | 0 |
| SQLite version | 3.46.1 | 3.46.1 | 3.55.0 |
| Startup s | 2.394 / 1.869 | 2.544 / 2.109 | 2.399 / 2.020 |
| Memory MiB | 94.82 / 69.89 | 94.60 / 69.61 | 95.21 / 69.91 |
| Health ms | 266.4 / 472.1 | 228.5 / 500.6 | 218.9 / 491.4 |
| Supplemented CycloneDX components | 128 | 64 | 60 |

The Shioaji fixture measured 121868788 bytes, 19 OS packages, 39 Python distributions, 197 dynamic ELF objects and 62 supplemented components. It also returned 4 HIGH and 0 CRITICAL. The public slices have 195 dynamic objects each, down from 199. All seven scanner inventories reconciled to the installed Python metadata. CPython and libpython hashes are additive inventory, without separate CVE matching.

### CVE disposition

| CVE | Source and original binary | Affected area and evidence | Release gate |
|---|---|---|---|
| CVE-2026-76642 | util-linux, libuuid1 2.41.5-0+deb13u1 | mount post-hooks, UUID extension removed | REMOVED |
| CVE-2026-78408 | same | nsenter, no UUID linkage remains | REMOVED |
| CVE-2026-78409 | same | mount subdirectory handling, no UUID linkage remains | REMOVED |
| CVE-2026-78410 | same | bind mounts, no UUID linkage remains | REMOVED |
| CVE-2025-69720 | ncurses, libncursesw6 and libtinfo6 6.5+20250216-2 | infocmp, both libraries absent | REMOVED |
| CVE-2026-119373 | sqlite3, libsqlite3-0 3.46.1-7+deb13u2 | FTS5, sid fixed, Trivy affected on 3.55.0-1 | STILL_AFFECTED |
| CVE-2026-119374 | same | FTS5 index, same scanner conflict | STILL_AFFECTED |
| CVE-2026-119379 | same | session changesets, same conflict | STILL_AFFECTED |
| CVE-2026-119586 | same | shell recovery, same conflict | STILL_AFFECTED |

The last column reflects scanner enforcement. It is not a finding of exploitability. The [util-linux tracker](https://security-tracker.debian.org/tracker/source-package/util-linux) and [ncurses tracker](https://security-tracker.debian.org/tracker/source-package/ncurses) distinguish trixie from corrected sid versions. Application code uses UUID4, which takes randomness from os.urandom in [CPython](https://github.com/python/cpython/blob/3.14/Lib/uuid.py). Only _uuid linked libuuid. Excluding _uuid, _curses, _curses_panel and readline before collection also removed libreadline8t64. No dpkg record was edited to simulate absence. Import discovery, filesystem checks, dependency edges and Trivy agree. This decision applies to headless public workloads only.

### SQLite provenance and residual risk

The [Debian tracker](https://security-tracker.debian.org/tracker/source-package/sqlite3) lists the original four issues as fixed in sid and vulnerable in trixie. No supported trixie update was identified. The [official amd64 download](https://packages.debian.org/sid/amd64/libsqlite3-0/download) confirmed SHA-256 ffc824ffcf0031d997987da0fcca9991bf0e58b650e96f7f1625bef18d1ebfb0. Only that deb was installed in the isolated collector. No sid repository was configured. The runtime remains Debian 13 and Trivy recognizes libsqlite3-0 3.55.0-1 but still flags all four. Do not relabel the OS or suppress the findings.

The loaded path was /lib/x86_64-linux-gnu/libsqlite3.so.0, with one distinct library hash. Source ID 2026-12-07 14:18:39 c63252be05c68d554991a6c822b67595ea358916c16f2c27d1c611000e56alt1. ENABLE_FTS5 and ENABLE_SESSION are active. The repository search found no direct FTS5, changeset or CLI recovery use. That does not exclude indirect use. Debian also lists CVE-2026-154739, CVE-2026-154740, CVE-2026-154741, CVE-2026-154742 and CVE-2026-152923 against 3.55.0. The frozen scan lists the last with UNKNOWN severity and misses the other four. Treat this coverage discrepancy as a blocker independently of the HIGH count.

### Compatibility and rollback

Run 8 completed the seven builds, Shioaji offline capability, watchdog and isolated runtime comparison. The application phase ran 104 unittest executions including repeated controls. Python 3.14 tested UUID4 concurrency, parsing, persisted auth identity, TLS CA loading, headless exception output, SQLite WAL, reader visibility, writer contention, savepoints, constraint rejection, rollback, backup, restore, read-only reopen, checks and checkpoint. Both roles recorded ROLLBACK_READ_OK with six then seven prior rows when the original image reopened candidate writes. No schema migration is proposed. BuildKit metadata records build inputs. Registry publication, private integration, exhaustive late-loaded library coverage and production rollback remain untested.

Keep optional module removal as a candidate. Do not promote the mixed-suite SQLite experiment. Prefer a supported trixie update with verified security metadata or evaluate another maintained glibc base in a separately reviewed comparison. Require new matching scans, complete private integration and deployment acceptance before any release.
