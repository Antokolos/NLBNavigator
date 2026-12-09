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
    required={'REVIEW_REPORT.md','HANDOFF.md','metadata.json','audit-result.json','SHA256SUMS.txt','logs/raw.stdout','logs/raw.json','logs/start.stderr','logs/doctor.stderr','logs/jobs294.body','logs/gate-connector.log'}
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
