# SGUG
These are built using the SGUG-RSE environment:
https://github.com/sgidevnet/sgug-rse


# Licensing
This is licensed under the GPL v3 Open Source License

# Python for IRIX (SGUG-RSE)
These were made using Claude to help create and apply the patches and run the tests to ensure they work.

These are largely untested other than the python unit tests.  My goal is to work with these and build out some sample python code to get a better sense of where these are but I wanted to get this out on github for others to see/use/provide feedback.

I do have a working Django 5.0 with SQLite DB on my Octane that has been tested using both Python 3.12 and Python 3.14.  Aside from being slow, the basic page/app does load and work!

These are newer Pythons for IRIX 6.5 (MIPS, N32), built with SGUG GCC 9.2.0 and
packaged as SGUG RPMs. They install **beside** the SGUG `python3` (3.7), which
`dnf` needs, so no package here owns an unversioned name such as `python3` or
`pip3`. Run them as `python3.10`, `python3.12` or `python3.14`.

| Directory    | Package   | Version | Status |
|--------------|-----------|---------|--------|
| `python310/` | python310 | 3.10.22 | Builds and works. The `python3.10-config` fix is in the patch but hasn't been build-tested yet. |
| `python312/` | python312 | 3.12.16 | Builds and works. The `python3.12-config` fix is in the patch but hasn't been build-tested yet. |
| `python314/` | python314 | 3.14.10 | Builds and works. Known issue: multiprocessing with the `spawn` start method occasionally hangs (see Known issues). |

Each directory holds:

| File | Purpose |
|------|---------|
| `pythonNNN.spec` | RPM spec file |
| `pythonNNN-irix.patch` | All IRIX source changes, as one `-p1` patch against the python.org tarball |
| `devbuild.sh` | Build outside RPM, in `~/rpmbuild/dev*` (for working on the patch) |
| `runtests.sh` | Run the full CPython test suite against the dev build |

Each spec builds four packages:

| Package | Contents |
|---------|----------|
| `pythonNNN` | Interpreter, `libpython3.NN.so`, standard library |
| `pythonNNN-devel` | Headers, `python3.NN-config`, pkg-config files |
| `pythonNNN-tkinter` | tkinter, turtle, IDLE |
| `pythonNNN-test` | The regression test suite |

pip is not installed system-wide, so the SGUG `pip3` is left alone. Either use a
virtual environment (`python3.14 -m venv DIR`) or run
`python3.14 -m ensurepip --altinstall`, which adds `pip3.14` only.

---

# Building the RPMs

## 1. Prerequisites

- IRIX 6.5 with SGUG-RSE installed (`/usr/sgug`).
- A 3.14 build took about 3h15m on an Octane2 (`make -j3`, plus
  byte-compiling at three optimization levels).

Non-interactive shells (for example `ssh host cmd`) do not have `/usr/sgug/bin`
on the PATH. Set it first:

```sh
export PATH=/usr/sgug/bin:/usr/sgug/sbin:/usr/sbin:/usr/bsd:/sbin:/usr/bin
```

Install the build dependencies **as root**:

```sh
dnf install gcc gcc-c++ make findutils tar pkgconfig sgug-rpm-config \
    bzip2-devel gdbm-devel gettext-devel libdicl-devel libffi-devel \
    libX11-devel ncurses-devel openssl-devel readline-devel sqlite-devel \
    tcl-devel tk-devel uuid-devel xz-devel zlib-devel
# python310 only: it regenerates configure at build time
dnf install autoconf
```

The specs require `libdicl >= 0.1.39`, `libffi >= 3.2.1-26`,
`openssl >= 1.1.1` and `sgug-rpm-config >= 3-1`.

## 2. Put the sources in place

Download the source tarball from python.org. If IRIX can't fetch it over https,
download it on another machine and copy it across.

| Version | Tarball |
|---------|---------|
| 3.10 | https://www.python.org/ftp/python/3.10.22/Python-3.10.22.tar.xz |
| 3.12 | https://www.python.org/ftp/python/3.12.16/Python-3.12.16.tar.xz |
| 3.14 | https://www.python.org/ftp/python/3.14.10/Python-3.14.10.tar.xz |

Then, as a normal user (for example for 3.14):

```sh
mkdir -p ~/rpmbuild/SOURCES ~/rpmbuild/SPECS
cp Python-3.14.10.tar.xz        ~/rpmbuild/SOURCES/
cp python314/python314-irix.patch ~/rpmbuild/SOURCES/
cp python314/python314.spec       ~/rpmbuild/SPECS/
```

## 3. Build

Run the build as a normal user, not root:

```sh
cd ~/rpmbuild/SPECS
rpmbuild -ba python314.spec > ~/rpmbuild/python314-build.log 2>&1
```

The binary RPMs land in `~/rpmbuild/RPMS/mips/` and the source RPM in
`~/rpmbuild/SRPMS/`. Since the build is long, start it with `nohup ... &` if you
log out.

The spec's `%check` step runs a smoke test against the installed tree. It checks
that every extension module in `lib-dynload` imports, and it exercises the IRIX
fixes: FPU subnormals, ctypes callbacks, non-blocking pipes, asyncio
subprocesses, `strftime %z`, `signal.NSIG == 65`, bundled expat, and, for
3.12/3.14, MD5/SHA-3 and `fma`. If any check fails, the build fails.

What the spec does that differs from a stock build:

- `CFLAGS` add `-D_SGI_SOURCE -D_SGI_MP_SOURCE -D_SGI_REENTRANT_FUNCTIONS`,
  `-D_GNU_SOURCE`, the libdicl include directory, and `-fPIC -fwrapv`.
  `LDFLAGS` link `-ldicl-0.1`.
- `ac_cv_func_posix_spawn=yes`: `posix_spawn` is in libdicl, which autoconf
  misses. `ac_cv_func_futimens=no`: IRIX `futimens` is unusable.
- 3.12/3.14: `LIBREADLINE_LIBS="-lreadline -ltinfo"`, because SGUG
  `libreadline.so` needs libtinfo but doesn't link it.
- 3.12/3.14 ship a pre-generated `configure` and `pyconfig.h.in` inside the
  patch. Regenerating them needs autoconf 2.71/2.72, and SGUG has 2.69. 3.10
  runs `autoconf`/`autoheader` itself.
- 3.14 is configured `--without-mimalloc`.
- Bundled expat is used, not SGUG expat 2.2.8 (see below).
- `make altinstall`, so nothing is installed under an unversioned name.
  `libpython3.so` is removed.
- Every script's shebang is rewritten to `/usr/sgug/bin/python3.NN`.
  Non-executable library modules lose their shebang.
- All `.pyc` files are rebuilt with the new interpreter. The stock SGUG
  `__os_install_post` would byte-compile with python 3.7/2.7.

## 4. Install (as root)

```sh
cd /path/to/rpmbuild/RPMS/mips   # the builder's ~/rpmbuild/RPMS/mips
rpm -Uvh python314-3.14.*.mips.rpm python314-devel-3.14.*.mips.rpm \
         python314-tkinter-3.14.*.mips.rpm
# optional: python314-test-3.14.*.mips.rpm
python3.14 -c 'import sys, ssl, sqlite3, ctypes; print(sys.version)'
```

Use `rpm -Uvh` (upgrade) to replace an earlier release of the same version.

## 5. Development build and full test suite (optional)

`devbuild.sh` builds the same configuration outside RPM, which is quicker when
working on the patch. It expects the tarball and the patch in its work directory:
`~/rpmbuild/dev` (3.10), `~/rpmbuild/dev312`, or `~/rpmbuild/dev314`.

```sh
./devbuild.sh prep        # 3.12/3.14: unpack the tarball and apply the patch
./devbuild.sh configure
./devbuild.sh make
./runtests.sh             # full suite, -j2; output in the work dir (test.out)
```

For 3.10 there is no `prep` step: unpack the tarball into `~/rpmbuild/dev` and
apply the patch with `patch -p1` yourself. `configure` then runs autoconf.

Notes:

- The dev scripts still pass `--with-system-expat` (and 3.10 passes
  `--with-system-ffi`). The RPMs use the bundled expat, so remove that option to
  match the packaged build.
- To run the build tree's interpreter by hand, point the runtime linker at it:
  ``cd build-opt; LD_LIBRARYN32_PATH=`pwd` ./python``.
- `nohup` and `&` start the tests with SIGINT ignored, which fails every
  KeyboardInterrupt test. `runtests.sh` restores the default handler before
  starting the test runner.
- A full run takes about 6 hours for 3.14. The remaining failures are listed in
  `python314/TRIAGE.md`. Most are IRIX limits, such as the C locale, old tzdata,
  PATH_MAX 1024 and no `SCM_RIGHTS`.

---

# IRIX patches

Every change is guarded by `#ifdef __sgi` (C) or a `sys.platform` check
(Python), so the patches don't affect other platforms. The 3.10 patch began as a
forward-port of SGUG's `python3-3.7.7-4` IRIX patch. 3.12 was ported from 3.10,
and 3.14 from 3.12.

Legend: ● = in this version's patch, — = not needed or not applicable.

## Build and configure

| File | Change | 3.10 | 3.12 | 3.14 |
|------|--------|:---:|:---:|:---:|
| `configure.ac` (+ `configure`, `pyconfig.h.in`) | Define `_SGI_SOURCE`. Add IRIX shared-library rules (`libpython3.NN.so`, `-Wl,-R`, `RUNSHARED` with `LD_LIBRARYN32_PATH`, `LDSHARED='$(CC) -shared'`). The `sem_open` probes use `/tmp/...` names. Keep `_XOPEN_SOURCE`: dropping it selects the pre-XPG5 `snprintf`, `wcstok` and socket calls. | ● | ● | ● |
| `setup.py` | Search `/usr/sgug/lib32` and `/usr/sgug/include` first; termcap path | ● | — (no setup.py) | — |
| `Include/pyport.h` | IRIX `<inttypes.h>` lacks the `PRId64`/`PRIdPTR` family, so define them. Declare `copysign`, `round`, `log2` (and `exp2` in 3.12+), which libm has but `<math.h>` hides. 3.12+: also define the C99 `NAN`, `INFINITY`, `isnan`, `isinf` and `isfinite`, which are missing in this mode. | ● | ● | ● |
| `Misc/python-config.sh.in` | IRIX `/bin/sh` doesn't expand `$(...)`, so every `python3.NN-config` option printed literal text. The script now re-runs itself under `/bin/ksh`. | ● | ● | ● |
| `Modules/_hacl/.../krml/internal/target.h` | Define `SIZE_MAX` when missing | — | ● | ● |
| `Modules/expat/internal.h` | Bundled expat needs `PRIdPTR`/`PRIuPTR`. The packages use bundled expat 2.x because SGUG expat 2.2.8 segfaults on deeply nested content models (CVE-2022-25313) and lacks later CVE fixes. | ● | ● | ● |

## Floating point and math

| File | Change | 3.10 | 3.12 | 3.14 |
|------|--------|:---:|:---:|:---:|
| `Programs/python.c` | IRIX starts processes with the FPU in flush-to-zero mode, so subnormals became 0.0. The interpreter clears the flush bit at startup. This is done in `main()`, not the library, so programs that embed Python keep their own FPU mode. | ● | ● | ● |
| `pyport.h` (3.10) / `pycore_pymath.h` (3.12+) | `_Py_SET_53BIT_PRECISION_*` for MIPS: no flush-to-zero and round to nearest during float/string conversion | ● | ● | ● |
| `Include/internal/pycore_pymath.h` | IRIX `atan2()` sets `errno=EDOM` for zeros and NaNs while returning the correct value. A wrapper hides that `errno`. | — | — | ● |
| `Modules/mathmodule.c` | `fmod()` returns -0.0 for exact multiples of positive x, so the sign of x is kept. `erf()`/`erfc()` set `errno` for NaN. `modf(-0.0)` loses the sign. | ● | ● | ● |
| `Modules/mathmodule.c` | IRIX libm `fma()` is broken: it returns 0 for `fma(x, y, -x*y)` and prints "__round_d: bad mantissa". 3.12 marks it `UNRELIABLE_FMA` (used by `sumprod`). 3.14 also adds a correctly rounded software `fma()` for `math.fma`. | — | ● | ● (+ software fma) |
| `Objects/complexobject.c` | IRIX libm sets `errno` for NaN and infinite operands, which turned NaN `**` into `ZeroDivisionError`. `errno` is now saved and restored around the libm calls, and NaN is screened out before `floor()`. | ● | ● | ● |

## Processes, threads, signals

| File | Change | 3.10 | 3.12 | 3.14 |
|------|--------|:---:|:---:|:---:|
| `Python/thread_pthread.h`, `Modules/posixmodule.c` | **fork() crash fix.** IRIX keeps the queue of waiting threads inside the condition variable, so a forked child crashed in `_SGIPT_pt_dequeue()` when it woke a lock another thread had been waiting on. Locks now carry a fork generation, and inherited locks get a fresh mutex or condition variable. | ● | ● | ● |
| `Python/thread_pthread.h` | Default thread stack is 2 MiB: the IRIX default is too small for 1000 recursive calls | ● | ● | ● |
| `Python/ceval.c` | C stack limit (`Py_C_STACK_SIZE`) set to match the 2 MiB thread stacks | — | — | ● |
| `pycore_pylifecycle.h` (3.10) / `pycore_signal.h` (3.12+) | `signal.NSIG` is 65 (`SIGRTMAX + 1`), so SIGRTMAX can be handled. IRIX hides `NSIG` under `_XOPEN_SOURCE`. | ● | ● | ● |
| `Modules/posixmodule.c` | Declare `initgroups`, `seteuid` and `setegid`. Count CPUs with `sysconf(_SC_NPROC_ONLN)`. Add `struct winsize`/`TIOCGWINSZ` (hidden under `_XOPEN_SOURCE`) for `os.get_terminal_size`. | ● | ● | ● |
| `Modules/posixmodule.c` | `os.login_tty` without `TIOCSCTTY`, using the System V method: opening the tty as session leader makes it the controlling terminal | — | ● | ● |
| `Modules/_multiprocessing/semaphore.c` | IRIX treats the semaphore name as a literal path, so named semaphores are created under `/tmp` | ● | ● | ● |
| `Modules/_multiprocessing/posixshmem.c` | Same for `shm_open`/`shm_unlink` (otherwise it tries to create files in `/`) | ● | ● | ● |
| `Lib/multiprocessing/context.py` | `get_all_start_methods()` omits `forkserver` when fd passing (`SCM_RIGHTS`) is unavailable. This is an upstream bug; it broke `concurrent.futures`. | — | — | ● |
| `Lib/compileall.py` | Fall back to the `spawn` start method when `forkserver` is unavailable | — | ● | ● |

## I/O, sockets, terminals, time

| File | Change | 3.10 | 3.12 | 3.14 |
|------|--------|:---:|:---:|:---:|
| `Modules/selectmodule.c` | Don't use `/dev/poll`: IRIX never reports pipes readable through it, which hung `selectors` and asyncio. `poll()`/`select()` are used instead. | ● | ● | ● |
| `Python/fileutils.c` | `os.set_blocking` uses `fcntl()`, because `FIONBIO` has no effect on IRIX pipes | ● | ● | ● |
| `Python/pytime.c` | `time.monotonic()` uses `CLOCK_SGI_CYCLE` | ● | ● | ● |
| `Modules/socketmodule.c` | Declare the `if_nameindex` family and `sethostname`. IRIX `getaddrinfo` rejects a numeric port with no socket type, so stream and datagram are asked for separately and the results joined. | ● | ● | ● |
| `Modules/socketmodule.h`, `Modules/addrinfo.h` | Include `<sys/bsd_types.h>`. Use the system `addrinfo`/`sockaddr_storage`. | ● | ● | ● |
| `Modules/termios.c` | `struct winsize`, `TIOCGWINSZ`, `TIOCSWINSZ` for the termios window-size calls | ● | ● | ● |
| `Modules/mmapmodule.c` | Declare `madvise`. Only `MADV_DONTNEED` is accepted by the kernel. | ● | ● | ● |
| `Modules/timemodule.c` | IRIX `strftime` has no `%z`, so it is expanded to `+hhmm` before calling `wcsftime`. `%y` needs year >= 1900, as on AIX and Solaris. | ● | ● | ● |
| `Python/sysmodule.c` | Without `O_NOFOLLOW`, the perf map file (`/tmp/perf-PID.map`) is opened with `O_EXCL`, which also refuses symlinks | — | ● | ● |
| `Lib/glob.py` | Without `O_DIRECTORY`, opening a FIFO blocked `glob` forever, so `O_NONBLOCK` is added | — | — | ● |

## ctypes and hashing

| File | Change | 3.10 | 3.12 | 3.14 |
|------|--------|:---:|:---:|:---:|
| `Modules/_ctypes/callbacks.c` | N32 callers expect integer results to fill the 64-bit register, with 32-bit values sign-extended. libffi got pointer returns wrong (it loaded the high word), so the result is moved into the right part of the return slot. 3.14 reworked this code upstream and only needs the 32-bit sign extension. | ● | ● | ● |
| `Modules/_hacl/include/krml/lowstar_endianness.h` | Upstream bug in the generic big-endian `htole64` (it used `htobe32`), which broke the built-in MD5 and SHA-3. Not yet reported upstream. | — | ● | ● |

## Test-suite adjustments

These change only tests, to match documented IRIX behavior.

| File | Change | 3.10 | 3.12 | 3.14 |
|------|--------|:---:|:---:|:---:|
| `Lib/test/test_strftime.py` | IRIX, like AIX and Solaris, doesn't support the extra strftime directives | ● | ● | ● |
| `Lib/test/support/pty_helper.py` | IRIX ptys start with SVR4 keys (ERASE=^H, INTR=DEL), and the line discipline ate the test's backspaces, which hung `test_pdb`. Set ERASE=DEL and INTR=^C. | — | — | ● |
| `Lib/test/test_posix.py` | Skip the `posix_spawn` scheduler tests when `sched_setparam` gives EPERM. Unprivileged IRIX processes may not set even their current scheduling values. | — | — | ● |
| `Lib/test/test_socket.py` | IRIX `CMSG_SPACE` padding matches Solaris SPARC (gh-91214) | — | — | ● |
| `Lib/test/_test_multiprocessing.py`, `test_cprofile.py`, `test_glob.py` | Skip `forkserver` and `O_DIRECTORY` cases where unavailable | — | — | ● |

---

# Known issues

- **3.14, rare:** multiprocessing tests with the `spawn` start method occasionally
  hang or lose a child (`test_multiprocessing_spawn`). It doesn't reproduce in
  isolation. See bug 5 in `python314/TRIAGE.md`.
- Tests that fail because of IRIX limits are expected. They include the C locale
  being ISO8859-1, old tzdata, PATH_MAX 1024, no `SCM_RIGHTS`, no `utimensat`,
  and no `forkserver`. The full list is in `python314/TRIAGE.md`.
- Release history for each version is in the `%changelog` of its spec.
