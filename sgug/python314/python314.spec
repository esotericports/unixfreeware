# Python 3.14 for SGUG-RSE on IRIX, installed beside the system python3 (3.7).
# dnf and friends need 3.7, so nothing here may own an unversioned name.
%global pybasever 3.14
%global pylibdir %{_libdir}/python%{pybasever}
%global dynload_dir %{pylibdir}/lib-dynload
%global debug_package %{nil}
# The stock list also byte-compiles with the wrong interpreter (3.7/2.7).
%global __os_install_post \
    /usr/sgug/lib/rpm/brp-compress %{_prefix} \
    /usr/sgug/lib/rpm/brp-strip %{__strip} \
    /usr/sgug/lib/rpm/brp-strip-static-archive %{__strip} \
    /usr/sgug/lib/rpm/sgug/brp-mangle-shebangs \
%{nil}

Name: python314
Version: 3.14.10
Release: 4%{?dist}
Summary: Version %{pybasever} of the Python programming language
License: Python
URL: https://www.python.org/
Source0: https://www.python.org/ftp/python/%{version}/Python-%{version}.tar.xz
Patch1000: python314-irix.patch

BuildRequires: bzip2-devel
BuildRequires: findutils
BuildRequires: gcc
BuildRequires: gcc-c++
BuildRequires: gdbm-devel
BuildRequires: gettext-devel
BuildRequires: libdicl-devel >= 0.1.39
BuildRequires: libffi-devel >= 3.2.1-26
BuildRequires: libX11-devel
BuildRequires: ncurses-devel
BuildRequires: openssl-devel >= 1.1.1
BuildRequires: pkgconfig
BuildRequires: readline-devel
BuildRequires: sgug-rpm-config >= 3-1
BuildRequires: sqlite-devel
BuildRequires: tar
BuildRequires: tcl-devel
BuildRequires: tk-devel
BuildRequires: uuid-devel
BuildRequires: xz-devel
BuildRequires: zlib-devel

Requires: libdicl >= 0.1.39
Provides: python%{pybasever} = %{version}-%{release}
Provides: bundled(python3-pip) = 26.2.2

%description
Python %{pybasever} for IRIX. It installs beside the system python3 and does
not replace it: run it as python%{pybasever}. To get pip, create a virtual
environment (python%{pybasever} -m venv DIR), or run
"python%{pybasever} -m ensurepip --altinstall", which adds pip%{pybasever} and
leaves the system pip3 alone.

%package devel
Summary: Headers and build files for Python %{pybasever}
Requires: %{name} = %{version}-%{release}
%description devel
Headers, linker libraries and tools for building Python %{pybasever} extension
modules and for embedding the interpreter.

%package tkinter
Summary: Tk GUI toolkit and IDLE for Python %{pybasever}
Requires: %{name} = %{version}-%{release}
%description tkinter
The tkinter and turtle modules, and the IDLE development environment.

%package test
Summary: Test suite for Python %{pybasever}
Requires: %{name} = %{version}-%{release}
Requires: %{name}-tkinter = %{version}-%{release}
%description test
The Python %{pybasever} regression tests.

%prep
%setup -q -n Python-%{version}
find . -name '*.exe' -print -delete
%patch1000 -p1
# configure and pyconfig.h.in come ready-made in the patch: regenerating them
# needs autoconf 2.72 and SGUG has 2.69.
chmod +x configure

%build
SGI="-D_SGI_SOURCE -D_SGI_MP_SOURCE -D_SGI_REENTRANT_FUNCTIONS"
export CC=gcc CXX=g++ LINKCC=gcc
export CFLAGS="-I%{_includedir}/libdicl-0.1 $SGI %{build_cflags} -D_GNU_SOURCE -fPIC -fwrapv -I%{_includedir}"
export CXXFLAGS="$SGI %{build_cxxflags} -fPIC -fwrapv"
export OPT="%{build_cflags} $SGI -fPIC -fwrapv"
export CPPFLAGS="-I%{_includedir}"
export LDFLAGS="-ldicl-0.1 %{build_ldflags} -g -L%{_libdir}"
# posix_spawn lives in libdicl, which autoconf misses; futimens is unusable.
export ac_cv_func_posix_spawn=yes ac_cv_func_futimens=no
# libreadline.so needs libtinfo but does not link it, so configure's probes fail.
export LIBREADLINE_CFLAGS="-I%{_includedir}"
export LIBREADLINE_LIBS="-L%{_libdir} -lreadline -ltinfo"

topdir=$(pwd)
mkdir -p build-opt
cd build-opt
%global _configure $topdir/configure
$topdir/configure --build=mips-sgi-irix6.5 --host=mips-sgi-irix6.5 \
  --prefix=%{_prefix} \
  --libdir=%{_libdir} \
  --with-platlibdir=%{_lib} \
  --mandir=%{_mandir} \
  --infodir=%{_infodir} \
  --sysconfdir=%{_sysconfdir} \
  --enable-shared \
  --with-computed-gotos=yes \
  --with-dbmliborder=gdbm:ndbm:bdb \
  --enable-loadable-sqlite-extensions \
  --with-ssl-default-suites=openssl \
  --without-ensurepip \
  --without-mimalloc
make -j3

%install
# Keep timestamp-based .pyc files.
unset SOURCE_DATE_EPOCH
export LD_LIBRARYN32_PATH=$(pwd)/build-opt
make -C build-opt DESTDIR=%{buildroot} INSTALL="install -p" altinstall
rm -f %{buildroot}%{_libdir}/libpython3.so

# Every script must name this interpreter, never python or python3.
find %{buildroot}%{pylibdir} -name '*.py' -perm -u+x | while read f; do
  sed -i '1s,^#!.*python.*,#!%{_bindir}/python%{pybasever},' "$f"
done
for f in idle pydoc; do
  sed -i '1s,^#!.*python.*,#!%{_bindir}/python%{pybasever},' %{buildroot}%{_bindir}/${f}*%{pybasever}
done
# Library modules are not commands: no shebang without the execute bit.
find %{buildroot}%{pylibdir} -name '*.py' ! -perm -u+x -exec grep -l '^#!' {} + | while read f; do
  case "$(head -1 "$f")" in '#!'*) sed -i '1d' "$f";; esac
done
find %{buildroot}%{pylibdir} -name '*.py' -perm -u+x | while read f; do
  case "$(head -1 "$f")" in '#!'*) ;; *) chmod a-x "$f";; esac
done
find %{buildroot} -name '*.bat' -delete
find %{buildroot} -name '*~' -delete
find %{buildroot} -type f -perm 555 -exec chmod 755 {} +

# The edits above changed sources, so recompile everything, recording the
# installed path rather than the buildroot path.
find %{buildroot}%{pylibdir} -name __pycache__ -type d -prune -exec rm -rf {} +
for o in "" -O -OO; do
  build-opt/python -E $o -m compileall -q -f -d %{pylibdir} \
    -x 'bad_coding|badsyntax|site-packages' \
    %{buildroot}%{pylibdir} || :
done
mkdir -p %{buildroot}%{pylibdir}/site-packages/__pycache__

# Sort files into packages.
(cd %{buildroot} && find . -type f -o -type l) | sed 's,^\.,,;/share\/man/s/\.gz$//' | sort > all.lst
L=%{pylibdir}
grep -E "^$L/(test|idlelib/idle_test)/|/lib-dynload/(_testcapi|_testlimitedcapi|_testbuffer|_testimportmultiple|_testmultiphase|_testsinglephase|_testclinic|_testclinic_limited|_testinternalcapi|_ctypes_test|_xxtestfuzz|xxlimited|xxlimited_35|xxsubtype)\." all.lst > test.lst
grep -vxFf test.lst all.lst | grep -E "^$L/(tkinter|idlelib|turtledemo)/|^$L/turtle\.py|^$L/__pycache__/turtle\.|/lib-dynload/_tkinter\.|/bin/idle" > tk.lst
cat test.lst tk.lst > used.lst
grep -vxFf used.lst all.lst | grep -E "^%{_includedir}/|^$L/config-|pkgconfig/|libpython%{pybasever}\.so$|-config$" \
  | grep -vE "/pyconfig\.h$|^$L/config-[^/]*/Makefile$" > devel.lst
cat devel.lst >> used.lst
grep -vxFf used.lst all.lst > main.lst
# Own the directories, each in the first package that has files there.
for p in test tk devel main; do sed -i 's,^\(%{_mandir}/.*\)$,\1*,' $p.lst; done
(cd %{buildroot} && find .%{pylibdir} .%{_includedir}/python%{pybasever} -type d) | sed 's,^\.,%dir ,' | sort > dirs.lst
grep -E "$L/(test|idlelib/idle_test)(/|\$)" dirs.lst >> test.lst
grep -E "$L/(tkinter|idlelib|turtledemo)(/|\$)" dirs.lst | grep -v "idle_test" >> tk.lst
grep -vE "$L/(test|tkinter|idlelib|turtledemo)(/|\$)" dirs.lst >> main.lst
wc -l *.lst

%check
export LD_LIBRARYN32_PATH=%{buildroot}%{_libdir}
export PYTHONHOME=%{buildroot}%{_prefix} PYTHONDONTWRITEBYTECODE=1
%{buildroot}%{_bindir}/python%{pybasever} -s - <<'PY'
import sys, os, glob, importlib, asyncio, subprocess, math, time, pty
import ssl, sqlite3, ctypes, hashlib, lzma, bz2, zlib, uuid, readline, curses, mmap
import concurrent.futures, dbm.gnu, _tkinter
assert sys.version_info[:3] == (3, 14, 10), sys.version
import signal, pyexpat
assert signal.NSIG == 65 and signal.SIGRTMAX < signal.NSIG, signal.NSIG
assert pyexpat.version_info >= (2, 8), pyexpat.EXPAT_VERSION
assert 5e-324 > 0.0, "FPU is flushing subnormals"
assert math.copysign(1, math.fmod(4.0, 1.0)) == 1.0
P = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p)
assert P(lambda a: a)(0x1234) == 0x1234
r, w = os.pipe(); os.set_blocking(r, False); assert os.get_blocking(r) is False
async def go():
    p = await asyncio.create_subprocess_exec("/bin/echo", "ok", stdout=asyncio.subprocess.PIPE)
    return (await p.communicate())[0]
assert asyncio.run(asyncio.wait_for(go(), 60)) == b"ok\n"
import _md5, _sha3
assert _md5.md5(b"abc").hexdigest() == "900150983cd24fb0d6963f7d28e17f72"
assert _sha3.sha3_256(b"abc").hexdigest().startswith("3a985da74fe225b2")
assert math.isnan(math.erf(math.nan)) and math.sumprod([1e16, 1.0, -1e16], [1.0, 1.0, 1.0]) == 1.0
assert time.strftime("%z", time.gmtime()) == "+0000"
assert os.login_tty and os.get_terminal_size
assert math.fma(0.1, 0.1, -(0.1 * 0.1)) != 0.0, "fma() is not fused"
assert math.fma(2.0, 3.0, 1.0) == 7.0
assert ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int)(lambda a: a)(-5) == -5
assert math.isnan((complex(math.nan, 1) ** 1.5).real)
assert math.atan2(0.0, -0.0) == math.pi
bad = []
d = [p for p in sys.path if p.endswith("lib-dynload")][0]
for f in glob.glob(d + "/*.so"):
    m = os.path.basename(f).split(".")[0]
    try: importlib.import_module(m)
    except Exception as e: bad.append((m, e))
assert not bad, bad
print("smoke test ok:", sys.version)
PY

%files -f main.lst
%doc README.rst
%license LICENSE

%files devel -f devel.lst
%doc Misc/README.valgrind

%files tkinter -f tk.lst

%files test -f test.lst

%changelog
* Mon Nov 30 2026 python314 for IRIX <noreply@invalid> - 3.14.10-4
- python-config: IRIX /bin/sh does not expand $(...), so every relocated
  path came out as literal text; re-run the script under /bin/ksh
- test_posix: skip posix_spawn scheduler tests when the process may not set
  scheduling parameters (IRIX, unprivileged)
- test_socket: IRIX CMSG_SPACE padding matches Solaris SPARC (gh-91214)
- test.support.pty_helper: give the pty ERASE=DEL, INTR=^C on IRIX; the SVR4
  defaults (ERASE=^H) let the line discipline eat input meant for readline,
  which failed one test_pdb readline test and hung the next

* Thu Nov 26 2026 python314 for IRIX <noreply@invalid> - 3.14.10-3
- glob: open directories with O_NONBLOCK when O_DIRECTORY is missing, so a
  FIFO in the tree no longer blocks glob forever
- test_mixed_startmethod: also skip forkserver as the queue start method

* Thu Nov 26 2026 python314 for IRIX <noreply@invalid> - 3.14.10-2
- Use the bundled expat instead of SGUG expat 2.2.8, which crashes on
  deeply nested content models (CVE-2022-25313) and lacks later fixes
- Bundled expat: define PRIdPTR/PRIuPTR, missing from IRIX <inttypes.h>
- signal.NSIG is 65 so SIGRTMAX can be handled
- Tests skip forkserver and O_DIRECTORY where unavailable

* Thu Nov 26 2026 python314 for IRIX <noreply@invalid> - 3.14.10-1
- First build for IRIX, based on the python312 port; built without mimalloc
- Correctly rounded software math.fma (IRIX libm fma() is broken)
- Hide errno set by IRIX libm atan2(), erf(), erfc() and floor() for
  valid arguments; fmod() keeps the sign of an exact-multiple zero
- ctypes callbacks returning 32-bit ints sign-extend them as N32 requires
- multiprocessing.get_all_start_methods() omits forkserver when fd passing
  is unavailable; compileall falls back to spawn
- C stack limit matches the 2 MiB thread stacks
