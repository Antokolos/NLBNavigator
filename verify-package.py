"""Recalculate all Git blob SHA-256 values at a full evidence commit."""
import hashlib
import re
import subprocess
import sys

def require(test, message):
    if not test:
        raise ValueError(message)

def audit(repo, commit):
    def git(*args):
        return subprocess.check_output(['git','--no-replace-objects','-C',repo,*args])
    require(re.fullmatch('[0-9a-f]{40}',commit) and git('cat-file','-t',commit)==b'commit\n','invalid commit')
    entries={}
    raw=git('ls-tree','-r','-z','-l','--full-tree',commit)
    require(raw.endswith(b'\0'),'invalid tree')
    for entry in raw[:-1].split(b'\0'):
        meta,name=entry.split(b'\t',1)
        mode,kind,oid,size=meta.decode('ascii').split()
        path=name.decode('utf-8')
        require(all(part not in ('','.','..') and not re.match(r'^[A-Za-z]:',part) for part in path.split('/'))
                and '\\' not in path and not any(ord(c)<32 or 127<=ord(c)<=159 for c in path),'unsafe path')
        require(path not in entries and mode in ('100644','100755') and kind=='blob','unexpected entry')
        value=git('cat-file','blob',oid)
        require(len(value)==int(size) and hashlib.sha1(b'blob '+size.encode()+b'\0'+value).hexdigest()==oid,'bad object')
        entries[path]=value
    required = {
        'REVIEW_REPORT.md', 'HANDOFF.md', 'metadata.json', 'SHA256SUMS.txt',
        'ready.json', 'recipe-ref', 'environment.json', 'connector.json', 'refs-before.tsv',
        'verify-opening.py','verify-package.py','snapshot-origin/published-version.json',
        'build-manifest.json','nlb-sdl-ldd.txt','logs/previous-package.log','exits.tsv',
        'logs/ready-sha.log','logs/verify-data.log','logs/installed-pins.tsv','logs/github-api.json',
        'logs/start.log','logs/maintenance.log','logs/doctor.log','logs/build.log',
        'logs/ctest.log','logs/ctest-detail.log','logs/python.log','logs/guards.log',
        'logs/lua.log','logs/catalog.log','logs/static-d1-d5.log','logs/smoke.log',
        'opening/comparison-report.json','opening/exit-codes.tsv','opening/semantics.tsv',
        'opening/instead/route-report.json','opening/instead/instead-state.tsv',
        'opening/nlbnavigator/route-report.json','opening/nlbnavigator/state-log.jsonl',
        'opening/nlbnavigator/state-log-validation.txt','opening/instead/isolation/process.json',
        'lua/exit-codes.tsv','logs/final-status.log','logs/diff.log',
    }
    for engine in ('instead','nlbnavigator','compare'):
        for name in ('command.json','process.json','stdout.log','stderr.log'):
            required.add('opening/logs/'+engine+'/'+name)
    for name in ('unchanged','cmd','fmt','both','nested','scene','repeat','inflight','global-reset','append','new-file'):
        required.add('lua/'+name+'/result.log')
    for name in ('baseline','corpse-baseline','ending','cycles','a0-write','a1-roundtrip','b2-roundtrip','b3-roundtrip','missing-slot','choices-live','a0-restart','resave','a1-restart','b2-restart','b3-restart','choices-restart-doctor','choices-restart-corpse'):
        required.add('matrix-specs/'+name+'.json')
    require(required<=entries.keys(),'missing required files')
    manifest=entries.pop('SHA256SUMS.txt')
    expected={}
    for line in manifest.decode('utf-8').splitlines():
        m=re.fullmatch(r'([0-9a-f]{64})  (.+)',line)
        require(m and m[2] not in expected,'malformed or duplicate record')
        expected[m[2]]=m[1]
    require(entries.keys()==expected.keys(),'manifest/tree differ')
    for path,value in entries.items():
        require(hashlib.sha256(value).hexdigest()==expected[path],path)
    print(f'{commit} tree={len(entries)+1} RAW={len(entries)}/{len(entries)} mismatch=0 complete=True manifest_sha256={hashlib.sha256(manifest).hexdigest()}')
if __name__=='__main__':
    audit(*sys.argv[1:])
