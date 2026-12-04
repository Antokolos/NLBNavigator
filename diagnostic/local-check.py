"""Проверка --startup и обычного managed-окна в отдельном Xvfb, без запуска игры."""
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time

repo, out, observer, openbox = map(Path, sys.argv[1:5])
sys.path.insert(0, str(repo / 'tests/differential'))
from instead_x11 import OPENBOX_CONFIG, openbox_window, run_command


def wait_until(call, deadline):
    while time.monotonic() < deadline:
        if result := call():
            return result
        time.sleep(0.012)
    raise RuntimeError('Не подтверждён этап барьера в локальной проверке')


def stop(process):
    if process.poll() is None:
        process.terminate()
    return process.wait(timeout=2)


def examine():
    start = time.monotonic()

    def event(kind, **fields):
        print(json.dumps({'event': kind, 'monotonic': time.monotonic(),
                          'elapsed': time.monotonic()-start, **fields}), flush=True)

    def prop(*args):
        return run_command(['xprop', *args], 1).stdout

    def listed():
        return re.findall(r'0x[0-9a-f]+', prop('-root', '_NET_CLIENT_LIST').partition(' # ')[2])

    def managed():
        for window in listed():
            p = prop('-id', window, 'WM_CLASS', 'WM_STATE')
            if 'NLBOpenboxProbe' not in p or 'Normal' not in p:
                continue
            geometry = run_command(['xwininfo', '-id', window], 1).stdout
            if 'Map State: IsViewable' in geometry:
                return window
        return None

    assert openbox_window(run_command) is None
    config = out / 'probe-openbox.xml'
    config.write_text(OPENBOX_CONFIG)
    ready = out / 'startup.marker'
    with (out / 'openbox.log').open('xb') as log:
        wm = subprocess.Popen([openbox, '--sm-disable', '--config-file', config,
                               '--startup', shlex.join(['touch', '--', str(ready)])],
                              env=dict(os.environ, LD_PRELOAD=str(observer)), stdout=log, stderr=log)
        try:
            deadline = start+5
            win = wait_until(lambda: openbox_window(run_command, require_openbox=True), deadline)
            event('ewmh', xid=win, startup_present=ready.is_file())
            wait_until(ready.is_file, deadline)
            assert re.search(rf'=\s*{wm.pid}\s*$', prop('-root', '_OPENBOX_PID'))
            event('startup', pid=wm.pid)
            with (out / 'client.log').open('xb') as client_log:
                client = subprocess.Popen(['xmessage', '-name', 'NLBOpenboxProbe', '-geometry',
                                           '180x80+4+4', 'Контрольное окно Openbox'],
                                          stdout=client_log, stderr=client_log)
                try:
                    xid = wait_until(managed, time.monotonic()+2)
                    event('managed-viewable', xid=xid)
                finally:
                    event('client-wait', exit=stop(client))
            wait_until(lambda: xid not in listed() and
                       run_command(['xwininfo', '-id', xid], 1).returncode != 0, time.monotonic()+2)
            assert wm.poll() is None and openbox_window(run_command, require_openbox=True) == win
            event('removed', xid=xid)
        finally:
            event('openbox-wait', exit=stop(wm))


if len(sys.argv) == 6:
    examine()
else:
    from save_load_process import Cancellation, run_command as supervised
    with Cancellation().watch() as cancellation:
        result = supervised([sys.executable, '-B', __file__, *sys.argv[1:], 'inside'],
                            out / 'supervised', repo, 12, display=199, cancellation=cancellation)
    print(json.dumps(result, ensure_ascii=False))
    sys.exit(not (result['exit'] == 0 and result['clean'] and not result['leftover']))
