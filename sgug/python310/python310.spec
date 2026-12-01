# Python 3.10 for SGUG-RSE on IRIX, installed beside the system python3 (3.7).
# dnf and friends need 3.7, so nothing here may own an unversioned name.
%global pybasever 3.10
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

Name: python310
Version: 3.10.22
Release: 5%{?dist}
Summary: Version %{pybasever} of the Python programming language
License: Python
URL: https://www.python.org/
Source0: https://www.python.org/ftp/python/%{version}/Python-%{version}.tar.xz
Patch1000: python310-irix.patch

BuildRequires: autoconf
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
Provides: bundled(python3-pip) = 23.0.1
Provides: bundled(python3-setuptools) = 79.0.1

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
rm configure pyconfig.h.in

%build
autoconf
autoheader

SGI="-D_SGI_SOURCE -D_SGI_MP_SOURCE -D_SGI_REENTRANT_FUNCTIONS"
export CC=gcc CXX=g++ LINKCC=gcc
export CFLAGS="-I%{_includedir}/libdicl-0.1 $SGI %{build_cflags} -D_GNU_SOURCE -fPIC -fwrapv -I%{_includedir}"
export CXXFLAGS="$SGI %{build_cxxflags} -fPIC -fwrapv"
export OPT="%{build_cflags} $SGI -fPIC -fwrapv"
export CPPFLAGS="-I%{_includedir}"
export LDFLAGS="-ldicl-0.1 %{build_ldflags} -g -L%{_libdir}"
# posix_spawn lives in libdicl, which autoconf misses; futimens is unusable.
export ac_cv_func_posix_spawn=yes ac_cv_func_futimens=no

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
  --with-system-ffi \
  --enable-loadable-sqlite-extensions \
  --with-ssl-default-suites=openssl \
  --without-ensurepip
make -j3

%install
# Keep timestamp-based .pyc files.
unset SOURCE_DATE_EPOCH
export LD_LIBRARYN32_PATH=$(pwd)/build-opt
make -C build-opt DESTDIR=%{buildroot} INSTALL="install -p" altinstall
rm -f %{buildroot}%{_libdir}/libpython3.so

# Every script must name this interpreter, never python or python3.
build-opt/python Tools/scripts/pathfix.py -i "%{_bindir}/python%{pybasever}" -pn \
  %{buildroot}%{_bindir}/*%{pybasever} %{buildroot}%{pylibdir} >/dev/null 2>&1 || :
for f in 2to3 idle pydoc; do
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
    -x 'bad_coding|badsyntax|site-packages|lib2to3/tests/data' \
    %{buildroot}%{pylibdir} || :
done
mkdir -p %{buildroot}%{pylibdir}/site-packages/__pycache__

# Sort files into packages.
(cd %{buildroot} && find . -type f -o -type l) | sed 's,^\.,,;/share\/man/s/\.gz$//' | sort > all.lst
L=%{pylibdir}
grep -E "^$L/(test|lib2to3/tests|distutils/tests|unittest/test|ctypes/test|sqlite3/test|tkinter/test|idlelib/idle_test)/|/lib-dynload/(_testcapi|_testbuffer|_testimportmultiple|_testmultiphase|_testinternalcapi|_ctypes_test|_xxtestfuzz|xxlimited|xxlimited_35|xxsubtype)\." all.lst > test.lst
grep -vxFf test.lst all.lst | grep -E "^$L/(tkinter|idlelib|turtledemo)/|^$L/turtle\.py|^$L/__pycache__/turtle\.|/lib-dynload/_tkinter\.|/bin/idle" > tk.lst
cat test.lst tk.lst > used.lst
grep -vxFf used.lst all.lst | grep -E "^%{_includedir}/|^$L/config-|pkgconfig/|libpython%{pybasever}\.so$|-config$|/bin/2to3" \
  | grep -vE "/pyconfig\.h$|^$L/config-[^/]*/Makefile$" > devel.lst
cat devel.lst >> used.lst
grep -vxFf used.lst all.lst > main.lst
# Own the directories, each in the first package that has files there.
for p in test tk devel main; do sed -i 's,^\(%{_mandir}/.*\)$,\1*,' $p.lst; done
(cd %{buildroot} && find .%{pylibdir} .%{_includedir}/python%{pybasever} -type d) | sed 's,^\.,%dir ,' | sort > dirs.lst
grep -E "$L/(test|lib2to3/tests|distutils/tests|unittest/test|ctypes/test|sqlite3/test|tkinter/test|idlelib/idle_test)(/|\$)" dirs.lst >> test.lst
grep -E "$L/(tkinter|idlelib|turtledemo)(/|\$)" dirs.lst | grep -vE "tkinter/test|idle_test" >> tk.lst
grep -vE "$L/(test|lib2to3/tests|distutils/tests|unittest/test|ctypes/test|sqlite3/test|tkinter|idlelib|turtledemo)(/|\$)" dirs.lst >> main.lst
wc -l *.lst

%check
export LD_LIBRARYN32_PATH=%{buildroot}%{_libdir}
export PYTHONHOME=%{buildroot}%{_prefix} PYTHONDONTWRITEBYTECODE=1
%{buildroot}%{_bindir}/python%{pybasever} -s - <<'PY'
import sys, os, glob, importlib, asyncio, subprocess, math, time
import ssl, sqlite3, ctypes, hashlib, lzma, bz2, zlib, uuid, readline, curses, mmap
import concurrent.futures, dbm.gnu, _tkinter
assert sys.version_info[:3] == (3, 10, 22), sys.version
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
assert time.strftime("%z", time.gmtime()) == "+0000"
assert os.get_terminal_size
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
%doc Misc/README.valgrind Misc/gdbinit

%files tkinter -f tk.lst

%files test -f test.lst

%changelog
* Mon Nov 30 2026 python310 for IRIX <noreply@invalid> - 3.10.22-5
- python-config: IRIX /bin/sh does not expand $(...), so every relocated
  path came out as literal text; re-run the script under /bin/ksh

* Thu Nov 26 2026 python310 for IRIX <noreply@invalid> - 3.10.22-4
- Use the bundled expat instead of SGUG expat 2.2.8, which crashes on
  deeply nested content models (CVE-2022-25313) and lacks later fixes
- Bundled expat: define PRIdPTR/PRIuPTR, missing from IRIX <inttypes.h>
- signal.NSIG is 65 so SIGRTMAX can be handled

* Wed Nov 25 2026 python310 for IRIX <noreply@invalid> - 3.10.22-3
- Complex power no longer raises ZeroDivisionError for NaN or infinite
  operands (IRIX libm sets errno for them)
- math.modf(-0.0) keeps the sign of the fractional part

* Wed Nov 25 2026 python310 for IRIX <noreply@invalid> - 3.10.22-2
- Supply strftime %z, os.get_terminal_size and the termios window size ioctls
- Fix crash in children forked while another thread waits on a lock

* Tue Nov 24 2026 python310 for IRIX <noreply@invalid> - 3.10.22-1
- First build for IRIX, side by side with the SGUG python3 package
- Forward-port of the SGUG 3.7.7 IRIX patch
- Fix pointer-returning ctypes callbacks, hangs on pipes in asyncio,
  os.set_blocking on pipes, subnormal floats, and math.fmod signed zeros
