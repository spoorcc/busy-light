# SPDX-License-Identifier: Apache-2.0
"""Run one FreeCAD generator and exit 1 if it raises (used by scripts/ci_mech.sh).

`freecad -c` exits 0 even when the script it reads raises, so a failed model assertion would
pass CI. This wrapper runs the generator named in the environment variable MECH_GEN as
`__main__` and ends the process with os._exit: 1 on any exception, 0 otherwise.
ci_mech.sh feeds it to FreeCAD as: echo "exec(open('scripts/mech_run_generator.py').read())".
"""

import os
import sys
import traceback

_target = os.environ["MECH_GEN"]
try:
    with open(_target, encoding="utf-8") as _fh:
        _code = compile(_fh.read(), _target, "exec")
    exec(_code, {"__name__": "__main__", "__file__": _target})
except BaseException:
    traceback.print_exc()
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(1)
sys.stdout.flush()
sys.stderr.flush()
os._exit(0)
