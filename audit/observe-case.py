"""Наблюдение без отправки ввода на собственном изолированном дисплее."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

root = Path(__file__).resolve().parent
attempt, mode = Path(sys.argv[1]), sys.argv[2]
old = Path('/workspace/scratch/pr82-tester-acceptance.mnkvHIO0')
repo, prefix = old/'checkout', old/'prefix-tester'
control = Path('/workspace/nlb-environment')
engine = (control if mode == "control-old" else prefix)/'instead/bin/sdl-instead'
out = attempt/'logs'
if mode == "control-old":
    run = attempt/'runs'/'control'
    run.mkdir(mode=0o700)
    argv = ['bash', str(root/'control-old.sh'), str(run)]
else:
    argv = ['bash', str(attempt/'run-probe.sh'), mode, str(repo), str(prefix)]
command=['env','-u','BASH_ENV','bash','--noprofile','--norc',str(root/'clean-shell.sh'),str(attempt),*argv]
(out/'command.json').write_text(json.dumps(command,ensure_ascii=False,indent=2)+'\n')
begin=time.monotonic()
last={}
xev=None
xevents=None
xenv=None
game=None

def emit(event):
    with (out/'observer.jsonl').open('a') as f:
        f.write(json.dumps(dict(age_s=round(time.monotonic()-begin,3),**event),ensure_ascii=False)+'\n')

def observe_file(path):
    try:
        return path.read_text(errors='replace')
    except FileNotFoundError:
        return ''

def command_read(args, env):
    try:
        x=subprocess.run(args,env=env,text=True,capture_output=True,timeout=1.5)
        return dict(argv=args,exit_code=x.returncode,stdout=x.stdout,stderr=x.stderr)
    except subprocess.TimeoutExpired:
        return dict(argv=args,timed_out=True)

def inspect(game, run):
    global xev,xevents,xenv
    if not game:
        return
    diag=observe_file(game/'x11-diagnostics.jsonl')
    started=[j for line in diag.splitlines() if line.endswith('}') and
             (j:=json.loads(line)).get('kind')=='started' and j.get('phase')=='player_start']
    if not started:
        return
    pid=started[-1]['pid']
    proc=Path('/proc')/str(pid)
    try:
        # Путь executable и ownership защищают наблюдение от чужих процессов и переназначения PID.
        if proc.stat().st_uid != os.getuid() or Path(os.readlink(proc/'exe')).resolve() != engine.resolve():
            return
        if str(game/'instead-game-overlay').encode() not in (proc/'cmdline').read_bytes():
            return
        envs = dict(part.split(b'=',1) for part in (proc/'environ').read_bytes().split(b'\0') if b'=' in part)
    except FileNotFoundError:
        return
    if not xenv:
        display=envs.get(b'DISPLAY',b'').decode()
        authority=Path(envs.get(b'XAUTHORITY',b'').decode())
        if re.fullmatch(r':\d+(?:\.\d+)?',display) and authority.is_file() and authority.resolve().is_relative_to(run):
            xenv=dict(os.environ,DISPLAY=display,XAUTHORITY=str(authority))
            emit(dict(kind='display',pid=pid,display=display))
            xevents=(out/'x11-passive-events.log').open('xb')
            xev=subprocess.Popen(['stdbuf','-oL','xev','-root','-event','substructure'],env=xenv,
                                 stdout=xevents,stderr=subprocess.STDOUT)
        elif 'authority-unknown' not in last:
            emit(dict(kind='no-verified-display',pid=pid,
                      authority_under_run=authority.is_absolute() and authority.resolve().is_relative_to(run)))
            last['authority-unknown']=time.monotonic()
    now=time.monotonic()
    session=observe_file(game/'session.log')
    entered='SDL_CreateWindow enter' in session
    left='SDL_CreateWindow leave' in session
    stage='create-pending' if entered and not left else 'create-returned' if left else 'started'
    # Пишем полный maps, пока процесс жив, в том числе до возврата CreateWindow.
    if now-last.get(('maps',stage),0)>1.25 and sum(key.stat().st_size for key in out.glob('maps-*.txt'))<3_000_000:
        try:
            data=(proc/'maps').read_bytes()
            if data and Path(os.readlink(proc/'exe')).resolve()==engine.resolve():
                count=1+len(list(out.glob('maps-*.txt')))
                name=f'maps-{count:02d}-{stage}.txt'
                (out/name).write_bytes(data)
                emit(dict(kind='maps',pid=pid,stage=stage,file=name,sha256=hashlib.sha256(data).hexdigest()))
                last['maps',stage]=now
        except FileNotFoundError:
            pass
    if not xenv or now-last.get('xprops',0)<1.2:
        return
    tree=command_read(['xwininfo','-root','-tree'],xenv)
    wm=command_read(['xprop','-root','_NET_SUPPORTING_WM_CHECK','_NET_CLIENT_LIST','_NET_ACTIVE_WINDOW'],xenv)
    samples=[tree,wm]
    wid=re.search(r'^\s*(0x[0-9a-f]+).*"Am I a Monster\?"',tree.get('stdout',''),re.M)
    if wid:
        samples.extend([command_read(['xwininfo','-id',wid[1],'-stats'],xenv),
                        command_read(['xprop','-id',wid[1],'_NET_WM_PID','WM_STATE','_NET_WM_STATE','WM_CLASS'],xenv)])
    manager=re.search(r'_NET_SUPPORTING_WM_CHECK\(WINDOW\): window id # (0x[0-9a-f]+)',wm.get('stdout',''))
    if manager:
        samples.append(command_read(['xprop','-id',manager[1],'_NET_WM_NAME','_NET_WM_PID'],xenv))
    emit(dict(kind='X11',pid=pid,stage=stage,wid=wid[1] if wid else None,commands=samples))
    last['xprops']=now

with (out/'launch.log').open('xb') as trace:
    process=subprocess.Popen(command,stdout=trace,stderr=subprocess.STDOUT)
    try:
        while process.poll() is None:
            try:
                if mode=="control-old":
                    game=run/'game'
                    inspect(game,run)
                else:
                    pointer=observe_file(out/(mode+'.path')).strip()
                    if pointer:
                        run=Path(pointer)
                        if run.resolve()==run and run.is_relative_to(attempt/'runs'):
                            game=run/'game'
                            inspect(game,run)
            except (OSError, ValueError) as exc:
                emit(dict(kind='observer-error',detail=str(exc)))
            time.sleep(0.045)
    finally:
        if xev is not None:
            if xev.poll() is None: xev.terminate()
            try: xev.wait(timeout=2)
            except subprocess.TimeoutExpired: xev.kill(); xev.wait()
            xevents.close()
rc=process.wait()
item=dict(mode=mode, directory=str(attempt.relative_to(root)), exit_code=rc, seconds=round(time.monotonic()-begin,3))
(out/'attempt.json').write_text(json.dumps(item,ensure_ascii=False,indent=2)+'\n')
with (root/'logs'/'attempts.jsonl').open('a') as stream:
    stream.write(json.dumps(item,ensure_ascii=False)+'\n')
print(mode, rc, item['seconds'], attempt, flush=True)
raise SystemExit(rc)
