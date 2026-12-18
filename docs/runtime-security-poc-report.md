# Python runtime security experiment

Base 9b14d05378565c07299dcf8a3e5f21d7560f4d02. [Security 198](https://github.com/3pwei/tw-quant-trading-platform/actions/runs/50200550438/job/154820517888) recorded the same 49 HIGH findings in each public Python image. The Gateway separately has CVE-2026-116587 in go-jose/v3 v3.0.5. All release decisions remain blocked. No private integration was performed.

## Architecture

A uses the existing signed Debian updates on digest-pinned Python slim. It is the rollback control, retains package management and shell diagnostics and has the lowest maintenance overhead. B is a custom Debian 13 distroless experiment assembled from A in scratch. Reusing its exact interpreter avoids changing CPython ABI, glibc, wheel hashes and lock resolution. No package manager can update the final slice. Rebuild on every upstream update, review native edges, copyright and status records and retest. The retained coreutils package includes the original timeout and cat commands. Deployment Bash scripts run on the host. The full shell orchestration test still uses A. C (Ubuntu Chiseled) would require a second distribution security feed, matching Python build, new library resolution, package attribution and licensing evidence. Those costs and C's actual CVE count are unmeasured. No Alpine compatibility assumption.

## Original findings per image

Versions from the Trivy table. U covers bsdutils 1:2.41.5-0+deb13u1, login 1:4.16.0-2+really2.41.5-0+deb13u1, libblkid1, liblastlog2-2, libmount1, libsmartcols1, libuuid1, mount and util-linux 2.41.5-0+deb13u1. Each U row accounts for nine findings. No fixed version was shown. A blank fix field alone cannot establish upstream status.

| CVE | Original binary and version | Proposed handling | Status |
|---|---|---|---|
| CVE-2026-76642 | U | retain required UUID ABI | UNVERIFIED |
| CVE-2026-78408 | U | retain required UUID ABI | UNVERIFIED |
| CVE-2026-78409 | U | retain required UUID ABI | UNVERIFIED |
| CVE-2026-78410 | U | retain required UUID ABI | UNVERIFIED |
| CVE-2026-91094 | dpkg 1.22.22 | omit executable, retain package records | UNVERIFIED |
| CVE-2026-54369 | libacl1 2.3.2-2+b1 | check watchdog linkage | UNVERIFIED |
| CVE-2025-69720 | libncursesw6, libtinfo6, ncurses-base 6.5+20250216-2 | check curses linkage | UNVERIFIED |
| CVE-2026-119373 | libsqlite3-0 3.46.1-7+deb13u2 | retain SQLite pending update | UNVERIFIED |
| CVE-2026-119374 | libsqlite3-0 3.46.1-7+deb13u2 | retain SQLite pending update | UNVERIFIED |
| CVE-2026-119379 | libsqlite3-0 3.46.1-7+deb13u2 | retain SQLite pending update | UNVERIFIED |
| CVE-2026-119586 | libsqlite3-0 3.46.1-7+deb13u2 | retain SQLite pending update | UNVERIFIED |
| CVE-2026-16742 | libsystemd0, libudev1 257.13-1~deb13u1 | check native closure | UNVERIFIED |
| CVE-2026-9538 | perl-base 5.40.1-6+deb13u1 | omit Perl runtime | UNVERIFIED |

Retained binary versions are inherited unchanged from A. No fixes credited without comparative evidence.
