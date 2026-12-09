from pathlib import Path
import hashlib, json, os, shutil
roots=['/','/workspace','/workspace/nlb-cloud','/workspace/nlb-cloud/v1','/workspace/nlb-cloud/runs','/workspace/nlb-environment','/workspace/nlb-developer-env-v1','/tmp/nlb-cloud-env-v1']
for item in roots:
    path=Path(item)
    print('path',item,'exists',path.exists(),'link',path.is_symlink(),'directory',path.is_dir())
for prefix in sorted(Path('/workspace').glob('nlb-setup-check.*/v1')):
    for name in ('profile','recipe-ref','manifest.json','activate.sh','ready.json','base-packages.tsv','debian-packages.tsv','bin/nlb_sdl','instead/bin/sdl-instead'):
        path=prefix/name
        print('alternate',path,'exists',path.is_file(),end=' ')
        if name in ('profile','recipe-ref') and path.is_file(): print(path.read_text().strip(),end='')
        if name=='manifest.json' and path.is_file(): print('key',json.loads(path.read_bytes())['key'],end='')
        print()
    for name in ('src','build','debian','apt/lists','apt/archives'):
        path=prefix/name
        print(path, 'regular_files',sum(f.is_file() for f in path.rglob('*')))
for folder in sorted(Path('/workspace').glob('nlb-*-check.*')):
    print('existing-check',folder.name, sorted(x.name for x in folder.iterdir()))
for exe in ('sdl-instead','nlb_sdl','cmake','ctest','ninja','Xvfb','xdotool'):
    print('inherited-PATH',exe,shutil.which(exe))
for root in ('/workspace','/tmp','/opt','/home/agent','/usr/local','/usr/bin','/usr/lib','/srv','/var/tmp'):
    for current,dirs,files in os.walk(root,followlinks=False):
        dirs[:]=[d for d in dirs if d not in ('.git','.codex','.aws','.agents','objects')]
        for name in sorted(files):
            if name in ('ready.json','sdl-instead','nlb_sdl','recipe-ref') or name.startswith('libSDL3.so'):
                print('marker-or-binary',os.path.join(current,name))
