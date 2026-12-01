# Python 3.14.10 on IRIX: test failure triage

Source: full run 2026-11-26 (413 pass / 41 fail), then a verbose rerun of the 41
with the forkserver fix applied (6 more pass, 35 still fail, 174 test cases).
Logs on octane2: `~/rpmbuild/dev314/test.out`, `testv.out`.

## Bugs to fix

| # | Problem | Tests | Fix | Status |
|---|---------|-------|-----|--------|
| 1 | `multiprocessing.get_all_start_methods()` lists `forkserver` without fd passing (no `SCM_RIGHTS`). Upstream bug. | concurrent_futures x5, multiprocessing_main_handling, mp test_misc | `Lib/multiprocessing/context.py` | **fixed** in patch |
| 2 | Linked against SGUG expat **2.2.8**: recursive `build_model` overflows the C stack (CVE-2022-25313) and misses other expat CVE fixes. | test_pyexpat (**segfault**) | Drop `--with-system-expat`, use bundled 2.9.0. Also do this for python310/python312. The bundled expat needs `PRIdPTR`/`PRIuPTR`, which IRIX's `<inttypes.h>` lacks, so the patch defines them in `Modules/expat/internal.h` (the first -2 build failed on this). | **fixed** in 3.14.10-2 (test_pyexpat passes); 3.12.16-3, 3.10.22-4 built |
| 3 | `signal.NSIG` is 64, IRIX's is 65: `_XOPEN_SOURCE 700` disables `_SGIAPI`, which hides `NSIG`, so `SIGRTMAX` (64) can't be handled. | test_signal test_valid_signals | `Py_NSIG (SIGRTMAX + 1)` for `__sgi` in `pycore_signal.h`; check 3.12/3.10 | **fixed** in 3.14.10-2 (test_valid_signals passes); 3.12.16-3/3.10.22-4 built |
| 4 | Upstream tests assume forkserver / `O_DIRECTORY` exist | mp test_mixed_startmethod, test_cprofile, test_glob (1 real + 21 cascade) | skip when unavailable | **fixed** in 3.14.10-3 (second loop of test_mixed_startmethod missed in -2) |
| 4a | **glob hangs on a FIFO**: without `O_DIRECTORY`, `glob` calls `os.open()` on each path and blocks opening a FIFO. Real bug, not just a test. | test_glob_named_pipe (30 min timeout) | add `O_NONBLOCK` in `Lib/glob.py` when `O_DIRECTORY` is missing | **fixed** in 3.14.10-3 (test_glob passes, 17 s) |
| 5 | Intermittent **hangs** in multiprocessing spawn: `Queue.put`/`Event.wait` (rerun) and SharedMemoryManager (full run), 30 min timeout each. 3.12 passed this file. | test_multiprocessing_spawn.test_processes | The old "lost wakeup in our semaphore timed-wait patch" theory is wrong: we have no timed-wait patch (IRIX lacks `sem_timedwait`, so upstream polling is used), `semaphore.c` is the same as 3.12, and the test_put hang is the parent in an **untimed** `Event.wait()` waiting for a spawned child. The child was never dumped. 2026-11-30: isolated test_put pattern 200/200 OK; real spawn+fork test_processes under -j2, 3 rounds: **no hang** (spawn file 13-15 min each). Round 3 had one new failure: SharedCTypes test_synchronize `7 != 14`, so the spawned child never doubled the value and left no traceback (the test does not check exitcode). Possibly the same cause: a spawned child that dies or never runs its target. Isolated sharedctypes pattern: 400/400 OK. Next: run the full suite on -4, and record child exit codes when it recurs | open, rare |
| 6 | pdb readline tests over a pty: one fails, next hangs 30 min | test_pdb | IRIX ptys default to SVR4 ERASE=^H, INTR=DEL. Input written before readline enters raw mode is edited by the line discipline, which eats the test's `\x08`s; pdb is left at a `...` prompt and `run_pty` (no timeout) waits forever. `test.support.pty_helper` sets ERASE=DEL, INTR=^C on IRIX | **fixed** in 3.14.10-4 (all 9 PdbTestReadline pass; test_readline still passes) |
| 7 | `posix_spawn` with scheduler attrs: child exits 127 (libdicl) | test_posix setscheduler x4 | Not a bug: unprivileged IRIX processes get EPERM from `sched_setparam`/`sched_setscheduler`, even for their current values. Tests skip when that probe fails | **fixed** in 3.14.10-4 (skipped with reason) |
| 8 | `python-config` (sh) is **broken on IRIX for all options**: `/bin/sh` passes `$(...)` through literally (it handles it only when invoked as ksh). Affects 3.10 and 3.12 too | test_sysconfig x6 | Script re-execs itself under `/bin/ksh` when `$(...)` does not expand | **fixed** in 3.14.10-4 (built; test_sysconfig 39/39); added to 3.12.16-4 / 3.10.22-5 specs, **not built yet** |
| 9 | `socket.CMSG_SPACE()` overflow near socklen_t limit | test_socket testCMSG_SPACE | Test assumption only: IRIX cmsghdr is 12 bytes with 8-byte alignment, the same as Solaris SPARC (gh-91214); extend that `toobig -= 3` case to IRIX | **fixed** in 3.14.10-4 |

## IRIX limits (expected; skip in tests or document)

- **C locale reports ISO8859-1, not ASCII**: test_c_locale_coercion (50), test_utf8_mode (2)
- **Old tzdata**: test_datetime Lord Howe (4), test_email MSK
- **Locale data** (no en_US grouping): test_locale (5), test_strptime
- **libc time/strftime**: test_time (negative/large years, mktime range), test_support has_strftime_extensions
- **No ns-precision timestamp setting** (no utimensat): test_filecmp (15), test_pathlib preserve_metadata (5)
- **PATH_MAX 1024**: test_pathlib long symlink (3), test_tarfile (3 + 10 cascade)
- **Non-root chown giveaway allowed** (rstchown off): test_posix chown x3, test_mailbox (3)
- **POSIX-permitted variants**: lockf gives EACCES not EAGAIN (test_fcntl); rmdir of cwd is EINVAL (test_import); trailing slash ignored like AIX (test_shutil copyfile); no dir_fd chown (test_shutil chown)
- **Sockets**: no SCM_RIGHTS (2), MSG_TRUNC not reported (2), lax inet_aton
- **AF_UNIX getsockname / FIFO semantics**: test_asyncio test_events (6), same as 3.12
- **pty/tty**: ptsname vs ttyname naming (test_os), tcflush (test_termios)
- **Signals/process**: pending-signal delivery on unblock (test_signal x2, same as 3.12), no SIGFPE fatal trace (test_faulthandler), wait3 rusage, close_fds after lowering RLIMIT_NOFILE (test_subprocess)
- **mmap**: madvise without MADV_NORMAL
- **Slow machine timeouts**: concurrent_futures max_tasks_per_child (3), mp_fork test_event, test_venv Pool().get(3)
