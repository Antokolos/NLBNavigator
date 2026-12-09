#!/usr/bin/env python3
"""Read-only remote PR #86 evidence audit; new local bare repo, no checkout or cleanup."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

URL = 'https://github.com/Antokolos/NLBNavigator.git'
PACKAGES = (
    ('diagnostic', 'refs/heads/evidence/issue-28-page42-diagnostic-8986e01',
     'fe44c8bcd93fa3ca7a4205fb50e2a171090e16df', 137, 4),
    ('acceptance', 'refs/heads/evidence/issue-28-page42-acceptance-2c78be0',
     'c2e618c03094cb8e6990ec5e836742aff5196962', 325, 12),
)
MANIFEST = 'SHA256SUMS.txt'
HEX = re.compile(r'[0-9a-f]{64}\Z')
OID = re.compile(r'[0-9a-f]{40}\Z')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical(path):
    require(isinstance(path, str) and path and '\\' not in path and
            not any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in path) and
            all(p not in ('', '.', '..') and not re.match(r'^[A-Za-z]:', p)
                for p in path.split('/')), f'Unsafe/noncanonical path: {path!r}')
    return path


def git_env():
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
               GIT_TERMINAL_PROMPT='0', GIT_NO_REPLACE_OBJECTS='1')
    return env


def git(repo, *args):
    cmd = ['git', '--no-replace-objects', '-C', str(repo), *args]
    p = subprocess.run(cmd, env=git_env(), stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, timeout=300, check=False)
    if p.returncode != 0:
        raise RuntimeError(f'git {args!r}: exit {p.returncode}\n'
                           + p.stderr.decode('utf-8', errors='replace'))
    return p.stdout


def remote_refs(repo):
    result = git(repo, 'ls-remote', '--exit-code', '--refs', URL,
                 *(r for _, r, _, _, _ in PACKAGES))
    refs = {}
    for line in result.decode('ascii').splitlines():
        oid, ref = line.split('\t')
        require(OID.fullmatch(oid) and ref not in refs, 'Invalid/duplicate remote ref')
        refs[ref] = oid
    expected = {r: sha for _, r, sha, _, _ in PACKAGES}
    require(refs == expected, f'Remote evidence refs differ: {refs!r}')
    return refs


def tree_entries(repo, commit):
    require(OID.fullmatch(commit), 'Invalid commit SHA')
    require(git(repo, 'cat-file', '-t', commit).strip() == b'commit', 'Not a commit')
    entries = {}
    raw = git(repo, 'ls-tree', '-r', '-z', '-l', '--full-tree', commit)
    require(not raw or raw.endswith(b'\0'), 'Invalid ls-tree output')
    for item in raw.split(b'\0')[:-1]:
        meta, name = item.split(b'\t', 1)
        mode, typ, oid, size = meta.decode('ascii').split()
        path = canonical(name.decode('utf-8', errors='strict'))
        require(mode in ('100644', '100755') and typ == 'blob' and OID.fullmatch(oid)
                and size.isdecimal(), f'Unexpected object/mode: {path!r}: {meta!r}')
        require(path not in entries, f'Duplicate tree path: {path!r}')
        entries[path] = (oid, int(size))
    return entries


class BlobReader:
    def __init__(self, repo):
        self.repo = repo
        self.process = None

    def __enter__(self):
        self.process = subprocess.Popen(
            ['git', '--no-replace-objects', '-C', str(self.repo), 'cat-file', '--batch'],
            env=git_env(), stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        return self

    def read(self, entry):
        oid, expected_size = entry
        p = self.process
        p.stdin.write(oid.encode('ascii') + b'\n')
        p.stdin.flush()
        line = p.stdout.readline().decode('ascii').split()
        require(len(line) == 3 and line[0] == oid and line[1] == 'blob' and
                line[2].isdecimal() and int(line[2]) == expected_size,
                f'Unexpected cat-file header for {oid}: {line!r}')
        raw = p.stdout.read(expected_size)
        require(len(raw) == expected_size and p.stdout.read(1) == b'\n',
                f'Invalid blob length or separator for {oid}')
        # Independently check Git object identity as well as SHA-256 below.
        git_hash = hashlib.sha1(b'blob ' + str(expected_size).encode('ascii') + b'\0' + raw).hexdigest()
        require(git_hash == oid, f'Git OID mismatch for {oid}')
        return raw

    def __exit__(self, typ, value, traceback):
        self.process.stdin.close()
        self.process.stdout.close()
        code = self.process.wait(timeout=30)
        if typ is None:
            require(code == 0, f'git cat-file --batch exit={code}')


def parse_manifest(raw):
    entries = {}
    lines = raw.decode('utf-8', errors='strict').split('\n')
    if lines and lines[-1] == '':
        lines.pop()
    for line in lines:
        require(len(line) >= 67 and HEX.fullmatch(line[:64]) and line[64:66] in ('  ', ' *'),
                f'Malformed manifest line: {line[:100]!r}')
        path = canonical(line[66:])
        require(path != MANIFEST and path not in entries, f'Duplicate/self manifest path: {path!r}')
        entries[path] = line[:64]
    return entries


def audit(repo, name, commit, expected_count, expected_splits):
    tree = tree_entries(repo, commit)
    require(MANIFEST in tree and 'SPLIT_FILES.json' in tree, 'Required manifest/split index missing')
    with BlobReader(repo) as read:
        manifest_bytes = read.read(tree[MANIFEST])
        manifest = parse_manifest(manifest_bytes)
        require(len(manifest) == expected_count, f'{name}: unexpected manifest count {len(manifest)}')
        missing = sorted(set(manifest) - set(tree))
        extra = sorted(set(tree) - set(manifest) - {MANIFEST})
        require(not missing and not extra, f'{name}: missing={missing!r}, extra={extra!r}')
        records = []
        for path, expected in sorted(manifest.items()):
            blob = read.read(tree[path])
            actual = hashlib.sha256(blob).hexdigest()
            records.append({'path': path, 'oid': tree[path][0], 'bytes': len(blob),
                            'expected_sha256': expected, 'actual_sha256': actual,
                            'match': actual == expected})
        splits = json.loads(read.read(tree['SPLIT_FILES.json']))
        require(isinstance(splits, list) and len(splits) == expected_splits,
                f'{name}: unexpected split index count')
        split_results = []
        originals, used = set(), set()
        for item in splits:
            original = canonical(item['original_path'])
            require(original not in originals and original not in tree,
                    f'Unexpected original split path: {original!r}')
            originals.add(original)
            expected_size = item['bytes']
            expected_hash = item['sha256']
            require(type(expected_size) is int and expected_size >= 0 and HEX.fullmatch(expected_hash),
                    f'Invalid split metadata for {original}')
            parts = item['parts']
            require(isinstance(parts, list) and len(parts) > 1, f'Invalid parts: {original}')
            sha, total = hashlib.sha256(), 0
            for path in parts:
                canonical(path)
                require(path in manifest and path not in used, f'Missing/duplicate part: {path!r}')
                used.add(path)
                blob = read.read(tree[path]); sha.update(blob); total += len(blob)
            actual_hash = sha.hexdigest()
            split_results.append({'path': original, 'parts': parts, 'expected_bytes': expected_size,
                                  'actual_bytes': total, 'expected_sha256': expected_hash,
                                  'actual_sha256': actual_hash,
                                  'match': actual_hash == expected_hash and total == expected_size})
        # Reject unreferenced split fragments in the conventional parts directory.
        require(used == {p for p in manifest if p.startswith('parts/')}, 'Unindexed split parts')
    bad = sum(not x['match'] for x in records)
    bad_splits = sum(not x['match'] for x in split_results)
    return {'name': name, 'commit': commit, 'tree_files': len(tree),
            'manifest_entries': len(manifest), 'manifest_sha256': hashlib.sha256(manifest_bytes).hexdigest(),
            'complete': True, 'matched': len(records) - bad, 'mismatched': bad,
            'split_files': len(split_results), 'split_matched': len(split_results) - bad_splits,
            'split_mismatched': bad_splits, 'records': records, 'splits': split_results,
            'pass': bad == 0 and bad_splits == 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--parent', required=True, type=Path, help='Existing directory for a new isolated audit folder')
    args = parser.parse_args()
    parent = args.parent.resolve(strict=True)
    require(parent.is_dir(), 'Parent is not a directory')
    work = Path(tempfile.mkdtemp(prefix='NLBNavigator-pr86-review-', dir=parent))
    repo = work / 'objects.git'
    result = {'repository': URL, 'work': str(work), 'method': 'RAW git cat-file --batch + SHA-256',
              'packages': [], 'status': 'FAIL'}
    print('AUDIT_DIR=' + str(work), flush=True)
    try:
        git(work, 'init', '--bare', '--template=', str(repo))
        result['refs_before'] = remote_refs(repo)
        refspecs = [f'{ref}:refs/audit/{name}' for name, ref, _, _, _ in PACKAGES]
        git(repo, 'fetch', '--no-tags', '--depth=1', '--no-recurse-submodules', URL, *refspecs)
        for name, ref, commit, count, splits in PACKAGES:
            require(git(repo, 'rev-parse', f'refs/audit/{name}').decode('ascii').strip() == commit,
                    f'Fetched SHA mismatch: {name}')
            report = audit(repo, name, commit, count, splits)
            result['packages'].append(report)
            print(f'{name}: RAW {report["matched"]}/{count}, mismatch={report["mismatched"]}, '
                  f'splits={report["split_matched"]}/{splits}, complete={report["complete"]}', flush=True)
        result['refs_after'] = remote_refs(repo)
        require(result['refs_before'] == result['refs_after'], 'Remote refs changed during audit')
        require(all(p['pass'] for p in result['packages']), 'RAW or split hash mismatch')
        result['status'] = 'PASS'
    except Exception as error:
        result['error'] = str(error)
        print('ERROR=' + str(error), file=sys.stderr, flush=True)
    finally:
        result['exit_code'] = 0 if result['status'] == 'PASS' else 1
        output = work / 'audit-result.json'
        with output.open('x', encoding='utf-8', newline='\n') as stream:
            json.dump(result, stream, ensure_ascii=False, indent=2)
            stream.write('\n')
        print('AUDIT_RESULT=' + str(output), flush=True)
        print('STATUS=' + result['status'], flush=True)
    return result['exit_code']


if __name__ == '__main__':
    sys.exit(main())
