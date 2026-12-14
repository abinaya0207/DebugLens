# Container dependency review

Reviewed on 14 December 2026 for the Debian Trixie API image. The last private
[container job](https://github.com/abinaya0207/DebugLens/actions/runs/49111184054)
reported **47 high-severity package matches across 11 advisories**, zero critical
matches and zero listed fixes. These are counts from that build. The report
does not establish the exact versions on a later rebuild or on Render.

## Applicability

Each advisory link below goes to the Debian Security Tracker. On review, Debian
marked Trixie vulnerable for every entry. The fixed versions shown are examples
from Debian sid. They are **not** recommendations to install unstable packages
in the production image.

| Advisory | Matches | Affected functionality and assessment for this service | Example fixed Debian build |
| --- | ---: | --- | --- |
| [CVE-2026-76642](https://security-tracker.debian.org/tracker/CVE-2026-76642) | 9 | util-linux mount helper failure handling. No request path mounts filesystems. Keep mounts under host control. | 2.42.4-1 |
| [CVE-2026-78408](https://security-tracker.debian.org/tracker/CVE-2026-78408) | 9 | util-linux privileged nsenter cgroup handling. DebugLens uses prlimit and never launches nsenter. Avoid privileged namespace operations. | 2.42.4-1 |
| [CVE-2026-78409](https://security-tracker.debian.org/tracker/CVE-2026-78409) | 9 | util-linux subdirectory mount resolution. No user-configurable fstab entries or mounts are required. | 2.42.4-1 |
| [CVE-2026-78410](https://security-tracker.debian.org/tracker/CVE-2026-78410) | 9 | util-linux restricted bind mounts. Keep the service unprivileged and avoid user-writable mount configuration. | 2.42.4-1 |
| [CVE-2026-54369](https://security-tracker.debian.org/tracker/CVE-2026-54369) | 1 | libacl1 pathname handling. The API has no ACL management interface. Keep per-analysis temporary directories private and avoid privileged changes to user-controlled paths. | 2.4.0-1 |
| [CVE-2025-69720](https://security-tracker.debian.org/tracker/CVE-2025-69720) | 4 | ncurses infocmp utility. No terminal databases or infocmp invocations in the analysis pipeline. Keep the service noninteractive. | 6.6+20260608-2 |
| [CVE-2026-119373](https://security-tracker.debian.org/tracker/CVE-2026-119373) | 1 | SQLite FTS5 index merging. Production requires PostgreSQL. DebugLens does not use FTS5. | 3.55.0-1 |
| [CVE-2026-119374](https://security-tracker.debian.org/tracker/CVE-2026-119374) | 1 | SQLite FTS5 secure deletion. No SQLite uploads or user-provided indexes. Keep SQLite restricted to trusted development data. | 3.55.0-1 |
| [CVE-2026-119379](https://security-tracker.debian.org/tracker/CVE-2026-119379) | 1 | SQLite session changeset processing. No changeset import interface. Keep arbitrary database imports disabled. | 3.55.0-1 |
| [CVE-2026-16742](https://security-tracker.debian.org/tracker/CVE-2026-16742) | 2 | systemd-homed account management. API accounts are application records. The container does not start homed or provision OS accounts at runtime. | 263~rc3-1 |
| [CVE-2026-9538](https://security-tracker.debian.org/tracker/CVE-2026-9538) | 1 | Perl Archive::Tar resource consumption. No Perl archive extraction in the submission flow. Continue to accept individual source files only. | 5.44.0-3 |

The four util-linux advisories each matched bsdutils, libblkid1, liblastlog2-2,
libmount1, libsmartcols1, libuuid1, login, mount and util-linux. The ncurses
matches were libncursesw6, libtinfo6, ncurses-base and ncurses-bin. SQLite
matched libsqlite3-0 three times. The remaining matches were libacl1,
libsystemd0, libudev1 and perl-base.

## Controls and follow-up

The Dockerfile uses a dedicated non-root account. The parser launcher rejects
root, sets no-new-privileges, limits file access through Landlock and denies
mount and namespace operations through seccomp. These controls apply to parser
processes. They do not repair the underlying system packages. This review
found no direct application path to the affected operations. Reassess if the
service gains shell access, archive imports, additional privileges or new
database features.

Keep all findings visible in CI. Before the next backend release, refresh the
base image and package indexes without cached layers, install stable security
updates and review a new Trivy report. Compare installed versions against
Debian's Trixie status, repeat the constrained startup and four-engine tests,
and verify database migrations and parser isolation. If stable patches remain
unavailable, evaluate a smaller supported image with the same compiler and
sandbox capabilities in an isolated test environment. Recheck when Debian
publishes fixes or when application exposure changes. No ignore list or
severity override was added.
