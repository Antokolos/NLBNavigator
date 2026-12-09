import hashlib
import json
import sys
from pathlib import Path

data=json.loads(Path(sys.argv[1]).read_bytes())
expected=[
    ('diagnostic','fe44c8bcd93fa3ca7a4205fb50e2a171090e16df',137,4,'61df6a446170da9dfc6389ca72bb6100dba907c7a6248de58119be5ef402610c','d831ed656b80f6f8a5cca68447e941472acc606f2d08bd2af5eb5e8758b9eea9','2cdc37c69e5418095bd89f3976cf4fc947a0971db460ba0d9384d14aaf30afb0'),
    ('acceptance','c2e618c03094cb8e6990ec5e836742aff5196962',325,12,'90ca7066761c579e4c84656f42c4a9d430c967fb1e36bd55868babd2b15c6fc4','af2e330e704820750e02eee4eb222ce04e847db9ad55e37cd6d64ef5377b0b8a','77405e74fa2eaf18139387ea7aa746b7d22400e259cfd5bc9c461e54c0e5242c')]
def digest(rows):
    return hashlib.sha256(''.join('\t'.join(map(str,row))+'\n' for row in sorted(rows)).encode()).hexdigest()
assert data['exit_code']==0 and data['status']=='PASS'
assert data['refs_before']==data['refs_after'] and sorted(data['refs_before'].values())==sorted(x[1] for x in expected)
total=0
for p,(name,commit,n,k,manifest,records,splits) in zip(data['packages'],expected,strict=True):
    assert p['complete'] and p['pass'] and p['commit']==commit and p['name']==name
    assert p['matched']==n and p['tree_files']==n+1 and p['split_matched']==k and p['mismatched']==p['split_mismatched']==0
    a=p['records']; b=p['splits']
    assert len(a)==len({x['path'] for x in a})==n and len(b)==k
    assert all(x['match'] and x['actual_sha256']==x['expected_sha256'] for x in a+b)
    sizes={x['path']:x['bytes'] for x in a}
    assert all(x['expected_bytes']==x['actual_bytes']==sum(sizes[y] for y in x['parts']) for x in b)
    total+=sum(sizes.values())
    h=digest((x['path'],x['oid'],x['bytes'],x['expected_sha256']) for x in a)
    s=digest((x['path'],x['expected_bytes'],x['expected_sha256'],*x['parts']) for x in b)
    print(name,p['manifest_sha256'],h,s)
    assert (p['manifest_sha256'],h,s)==(manifest,records,splits)
assert total==122313295
print('PASS 6/6 fingerprints; bytes',total)
