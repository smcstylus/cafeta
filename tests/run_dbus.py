#!/usr/bin/python3
# Cafeta – isolated native D-Bus test runner.
#
# @author    Mihai Calin Simion <simion.mihai.calin@gmail.com> | https://smcstylus.com
# @copyright Copyright (c) 2026 Mihai Calin Simion
# @license   GPL-3.0-or-later, see the LICENSE file
# @link      https://github.com/smcstylus/cafeta
"""Run a native test with both buses redirected to an isolated session bus."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent.parent
if '--inside' not in sys.argv:
    raise SystemExit(subprocess.call(['dbus-run-session', '--', sys.executable, __file__, '--inside'] + sys.argv[1:]))
with tempfile.TemporaryDirectory(prefix='cafeta-dbus-') as directory:
    ready = Path(directory) / 'ready'
    server = subprocess.Popen([sys.executable, str(ROOT / 'tests/mock_power.py'), str(ready)])
    try:
        deadline = time.monotonic() + 10
        while not ready.exists():
            if server.poll() is not None or time.monotonic() > deadline:
                raise RuntimeError('Mock D-Bus services did not start')
            time.sleep(0.02)
        result = subprocess.run(sys.argv[2:], env=dict(os.environ,
            DBUS_SYSTEM_BUS_ADDRESS=os.environ['DBUS_SESSION_BUS_ADDRESS'], QT_QPA_PLATFORM='offscreen'))
    finally:
        server.terminate()
        server.wait(timeout=5)
raise SystemExit(result.returncode)
