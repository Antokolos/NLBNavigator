import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

root = Path(__file__).resolve().parent
old = Path('/workspace/scratch/pr82-tester-acceptance.mnkvHIO0')
prefix = old / 'prefix-tester'
logs = root / 'logs'
def read(p): return json.loads(p.read_text())
def records(p): return [json.loads(l) for l in p.read_text().splitlines()]
def digest(p):
    with p.open('rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()
identity = read(logs/'identity-before.json')
assert all(digest(Path(f)) == checksum for f,checksum in identity['binary_checksums'].items())
cmd = subprocess.check_output(['git','--no-optional-locks','-C',str(old/'checkout'),'rev-parse','HEAD'],text=True).strip()
assert cmd == identity['build_manifest']['head']
assert not subprocess.check_output(['git','--no-optional-locks','-C',str(old/'checkout'),'status','--porcelain'],text=True)
assert (root/'inventory-after-setup.jsonl').read_bytes() == (old/'inventory-after-setup.jsonl').read_bytes()
assert (logs/'reverse-required.txt').read_text().strip()=='no'
del identity['boot_id']
a = root/'a0'
a0 = Path(re.search(r'^Парный smoke: (.*)$',(a/'logs/smoke.log').read_text(),re.M)[1])
a0_codes=dict(line.split('\t') for line in (a0/'exit-codes.tsv').read_text().splitlines())
a0_sdl=read(a0/'nlbnavigator/route-report.json')
assert a0_codes == {'instead':'1','nlbnavigator':'0'}
assert not (a0/'comparison-report.json').exists()
assert a0_sdl['ok'] and len(a0_sdl['steps'])==7 and a0_sdl['errors']==[]
a0_f,=records(a0/'instead/failure.jsonl')
assert a0_f['phase']=='window_discovery'
identity.update(a0={'path':str(a0.relative_to(root)),'codes':a0_codes,'outer_exit':int((a/'logs/smoke.exit').read_text()),
                    'compare':'not-run','SDL_steps':7,'failure':a0_f})
items = records(logs/'attempts.jsonl')
cases=[]
for row in items:
    case = root/row['directory']
    m = row['mode']
    o = case/'runs/control' if m=='control-old' else Path((case/f'logs/{m}.path').read_text().strip())
    assert o.is_relative_to(case/'runs')
    assert int((o/'route.exit').read_text())==row['exit_code']==1
    game = o/'game'
    f,=records(game/'failure.jsonl')
    proc=read(game/'isolation/process.json')
    assert proc['exit']==1 and proc['clean'] and not proc['leftover'] and proc['reaped']
    startup=records(game/'x11-diagnostics.jsonl')
    player,=[s for s in startup if s.get('kind')=='started' and s.get('phase')=='player_start']
    obs=records(case/'logs/observer.jsonl')
    window_ids=sorted({u['wid'] for u in obs if u['kind']=='X11' and u['wid'] is not None})
    cmd_outputs=[s['stdout'] for u in obs if u['kind']=='X11' for s in u['commands'] if 'stdout' in s]
    states=[v for t in cmd_outputs for v in re.findall(r'Map State: (\w+)',t) if 'window id' in t.lower() or 'Window id' in t]
    # Для размеров/Visual используем только дочерний запрос с -id, не дерево root.
    attrs = [s['stdout'] for u in obs if u['kind']=='X11'
             for s in u['commands'] if s['argv'] and s['argv'][0]=='xwininfo' and '-id' in s['argv']
             and 'stdout' in s]
    visuals=sorted({v for t in attrs for v in re.findall(r'Visual: (0x[0-9a-f]+)',t)})
    all_libs={}
    for maps in sorted((case/'logs').glob('maps-*.txt')):
        if m=='stack-default' or 'create-pending' in maps.name or m=='control-old':
            for line in maps.read_text().splitlines():
                fields=line.split(maxsplit=5)
                if len(fields)==6:
                    lib=fields[5]
                    if re.search(r'/(libSDL2-2\.0|libGL[^/]*\.so|libEGL|libgallium|[^/]*_dri\.so)',lib):
                        fname=Path(lib)
                        if fname.is_file():
                            all_libs[lib]=digest(fname)
    session = (game/'session.log').read_text()
    def matching(s): return next((line for line in session.splitlines() if s in line),None)
    create=[line for line in session.splitlines() if ' SDL_CreateWindow ' in line]
    if m in ('default','software-flag','software-hint') and not case.name.startswith('wire'):
        assert len(create)==1 and create[0].endswith('enter')
        assert f['phase']=='window_discovery' and set(states)=={'IsUnMapped'}
        assert list((case/'logs').glob('maps-*-create-pending.txt'))
    if m=='control-old':
        assert f['phase']=='window_discovery' and set(states)=={'IsUnMapped'}
    if m=='stack-default':
        assert 'IsViewable' in states and len(create)==2 and f['phase']=='render_ready'
        raw=(o/'poll-stack.txt').read_text().splitlines()
        at=next(i for i,line in enumerate(raw) if 'xcb_wait_for_event' in line
                and any('XIfEvent' in line for line in raw[i:i+5])
                and any('SDL_CreateWindow' in line for line in raw[i:i+13]))
        (logs/'stack-xifevent-excerpt.txt').write_text('\n'.join(raw[at-6:at+16])+'\n')
    cases.append(dict(**row,path=str(o.relative_to(root)),failure=f,process=proc,player_pid=player['pid'],
                      game_windows=window_ids,visuals=visuals,map_states=sorted(set(states)),
                      create_window=create,flags=matching('SDL2-WINDOW flags='),
                      renderer=matching('SDL2-RENDER actual='),first_present=matching('SDL_RenderPresent leave'),
                      libraries=all_libs))
wire=next(c for c in cases if c['directory'].startswith('wire-default.'))
wirefile=root/wire['directory']/'logs/x11-wire.log'
wid,=wire['game_windows']
specific=[line for line in wirefile.read_text().splitlines() if line.endswith('window='+wid)]
assert any('request opcode=8 client=0xa00000' in line for line in specific)
assert any('delivered type=20 recipient=0x200000' in line for line in specific)
assert not any('delivered type=19 ' in line or 'request opcode=8 client=0x200000' in line for line in specific)
assert wire['map_states']==['IsUnMapped']
identity.update(cases=cases,wire={'log':str(wirefile.relative_to(root)), 'window':wid,'records':specific},
                prefix_inventory_sha256=digest(root/'inventory-after-setup.jsonl'),
                developer_protocol='a8624828c1beab8a5ef830ea62b9dcb7653b02f2',
                previous_evidence='cdee6fe38d32ce79fcc17a4553ace0d0dfff7991',
                comparison={'reversed_runs_required':False,'classification':'default, software-flag, software-hint blocked in SDL_CreateWindow'})
(logs/'analysis.json').write_text(json.dumps(identity,ensure_ascii=False,indent=2)+'\n')
print('Все исходы, window events, maps и повторное использование префикса проверены')

