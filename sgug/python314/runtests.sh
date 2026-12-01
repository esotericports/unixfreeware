#!/usr/sgug/bin/bash
# Run the CPython test suite against the development build.
export PATH=/usr/sgug/bin:/usr/sgug/sbin:/usr/sbin:/usr/bsd:/sbin:/usr/bin
cd $HOME/rpmbuild/dev314/Python-3.14.10/build-opt || exit 1
export LD_LIBRARYN32_PATH=`pwd`
ulimit -c 0; ulimit -n 1024 2>/dev/null; ulimit -n
unset DISPLAY
# nohup/"&" leave SIGINT ignored, which fails every KeyboardInterrupt test.
# bash cannot undo an inherited SIG_IGN, so restore the default from Python.
./python -E -c 'import os, signal, sys
signal.signal(signal.SIGINT, signal.SIG_DFL)
os.execv(sys.argv[1], sys.argv[1:])' \
  ./python -E -W default -m test -j2 --timeout 1800 "$@" > $HOME/rpmbuild/dev314/test.out 2>&1
echo $? > $HOME/rpmbuild/dev314/test.rc
