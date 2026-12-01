#!/usr/sgug/bin/bash
# Development (non-RPM) build of Python 3.10 on IRIX with SGUG GCC 9.2.0.
# Usage: devbuild.sh configure|make
set -e -o pipefail
VER=3.10.22
W=$HOME/rpmbuild/dev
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
cd $W/Python-$VER
case "$1" in
configure)
  autoconf >$W/autoconf.log 2>&1; autoheader >>$W/autoconf.log 2>&1
  mkdir -p build-opt; cd build-opt
  ../configure --build=mips-sgi-irix6.5 --host=mips-sgi-irix6.5 \
    --prefix=/usr/sgug --libdir=/usr/sgug/lib32 --with-platlibdir=lib32 \
    --mandir=/usr/sgug/share/man --infodir=/usr/sgug/info --sysconfdir=/usr/sgug/etc \
    --enable-shared --with-computed-gotos=yes --with-dbmliborder=gdbm:ndbm:bdb \
    --with-system-expat --with-system-ffi --enable-loadable-sqlite-extensions \
    --with-ssl-default-suites=openssl --without-ensurepip 2>&1 | tee $W/configure.log ;;
make)
  cd build-opt; make -k -j3 2>&1 | tee $W/make.log ;;
esac
