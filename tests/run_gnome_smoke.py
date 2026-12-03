#!/usr/bin/python3
# Cafeta – headless GNOME Shell integration test.
#
# @author    Mihai Calin Simion <simion.mihai.calin@gmail.com> | https://smcstylus.com
# @copyright Copyright (c) 2026 Mihai Calin Simion
# @license   GPL-3.0-or-later, see the LICENSE file
# @link      https://github.com/smcstylus/cafeta
"""Real GNOME 46/GJS in a headless, isolated desktop; mocked session power API."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

ROOT = Path(__file__).resolve().parent.parent
if '--inside' not in sys.argv:
    raise SystemExit(subprocess.call(['dbus-run-session', '--', sys.executable, __file__, '--inside']))

import dbus

with tempfile.TemporaryDirectory(prefix='cafeta-gnome-') as temporary:
    base = Path(temporary)
    runtime = base / 'runtime'
    runtime.mkdir(mode=0o700)
    extensions = base / 'data/gnome-shell/extensions'
    extensions.mkdir(parents=True)
    with zipfile.ZipFile(ROOT / 'dist/cafeta-gnome-modern.zip') as archive:
        archive.extractall(extensions / 'keepawake@local')
    shutil.copytree(ROOT / 'tests/gnome-smoke', extensions / 'cafeta-smoke@local')
    env = dict(os.environ, XDG_RUNTIME_DIR=str(runtime), XDG_CONFIG_HOME=str(base/'config'),
               XDG_DATA_HOME=str(base/'data'), XDG_CACHE_HOME=str(base/'cache'),
               GSETTINGS_BACKEND='keyfile', LIBGL_ALWAYS_SOFTWARE='1',
               CAFETA_TEST_RESULT=str(base/'result'))
    logpath = ROOT / 'dist/gnome-smoke.log'
    with logpath.open('w') as log:
        server = subprocess.Popen([sys.executable, str(ROOT/'tests/mock_power.py'), str(base/'ready')], stdout=log, stderr=log)
        shell = None
        try:
            deadline = time.monotonic() + 10
            while not (base/'ready').exists():
                if server.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError('Mock service failed to start')
                time.sleep(0.02)
            subprocess.run(['gsettings','set','org.gnome.shell','enabled-extensions',
                            "['keepawake@local', 'cafeta-smoke@local']"],env=env,check=True)
            shell = subprocess.Popen(['gnome-shell','--headless','--wayland','--no-x11',
                                      '--virtual-monitor','1280x720','--sm-disable'], env=env, stdout=log, stderr=log)
            deadline = time.monotonic() + 45
            while not (base/'result').exists():
                if shell.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError('Headless GNOME test failed; see ' + str(logpath))
                time.sleep(0.1)
            result = (base/'result').read_text()
            if result != 'ready-disable':
                raise RuntimeError(result)
            subprocess.run(['gnome-extensions','disable','keepawake@local'],env=env,check=True)
            control = dbus.Interface(dbus.SessionBus().get_object('com.smcstylus.Cafeta.Test','/test'),
                                     'com.smcstylus.Cafeta.Test')
            deadline = time.monotonic() + 5
            while any(control.State()):
                if time.monotonic() > deadline:
                    raise RuntimeError('GNOME leaked an inhibitor after disable')
                time.sleep(0.02)
            print('PASS: real GNOME 46 loading, GJS/D-Bus, native checkmarks, five languages, About, timer and disable cleanup')
        finally:
            for process in (shell,server):
                if process is not None:
                    process.terminate()
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
