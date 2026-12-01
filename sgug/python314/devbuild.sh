#!/usr/sgug/bin/bash
# Development (non-RPM) build of Python 3.14 on IRIX with SGUG GCC 9.2.0.
# Usage: devbuild.sh prep|configure|make
set -e -o pipefail
VER=3.14.10
W=$HOME/rpmbuild/dev314
T=$W/Python-$VER
export PATH=/usr/sgug/bin:/usr/sgug/sbin:/usr/sbin:/usr/bsd:/sbin:/usr/bin
export CC=/usr/sgug/bin/gcc CXX=/usr/sgug/bin/g++ LINKCC=/usr/sgug/bin/gcc
export SHELL=/usr/sgug/bin/bash CONFIG_SHELL=/usr/sgug/bin/bash
SGI="-D_SGI_SOURCE -D_SGI_MP_SOURCE -D_SGI_REENTRANT_FUNCTIONS"
RP="-Wl,-z,relro -Wl,-z,now -Wl,-rpath -Wl,/usr/sgug/lib32 -Wl,-rpath -Wl,/usr/lib32"
export CFLAGS="-I/usr/sgug/include/libdicl-0.1 $SGI -O3 -g -D_GNU_SOURCE -fPIC -fwrapv -I/usr/sgug/include"
export OPT="-O3 -g $SGI -fPIC -fwrapv"
export CPPFLAGS="-I/usr/sgug/include"
export LDFLAGS="-ldicl-0.1 $RP -g -L/usr/sgug/lib32"
export PKG_CONFIG_PATH=/usr/sgug/lib32/pkgconfig:/usr/sgug/share/pkgconfig
# posix_spawn lives in libdicl; autoconf misses it. futimens is unusable.
export ac_cv_func_posix_spawn=yes ac_cv_func_futimens=no
# SGUG libreadline.so needs libtinfo but does not link it, so the probes fail.
export LIBREADLINE_CFLAGS="-I/usr/sgug/include"
export LIBREADLINE_LIBS="-L/usr/sgug/lib32 -lreadline -ltinfo"
case "$1" in
prep)
  # configure is pregenerated in the patch (needs autoconf 2.72; SGUG has 2.69)
  cd $W; rm -rf Python-$VER; xz -dc Python-$VER.tar.xz | gtar xf - 2>/dev/null || bsdtar xf Python-$VER.tar.xz
  cd $T; patch -p1 -s < $W/python314-irix.patch; chmod +x configure ;;
configure)
  mkdir -p $T/build-opt; cd $T/build-opt
  ../configure --build=mips-sgi-irix6.5 --host=mips-sgi-irix6.5 \
    --prefix=/usr/sgug --libdir=/usr/sgug/lib32 --with-platlibdir=lib32 \
    --mandir=/usr/sgug/share/man --infodir=/usr/sgug/info --sysconfdir=/usr/sgug/etc \
    --enable-shared --with-computed-gotos=yes --with-dbmliborder=gdbm:ndbm:bdb \
    --with-system-expat --enable-loadable-sqlite-extensions \
    --with-ssl-default-suites=openssl --without-ensurepip --without-mimalloc 2>&1 | tee $W/configure.log ;;
make)
  cd $T/build-opt; make -k -j3 2>&1 | tee $W/make.log ;;
esac
