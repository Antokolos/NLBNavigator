"""Публикует исходные файлы приёмки из известных каталогов."""
import hashlib
import json
import shutil
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
out = Path(sys.argv[1]).resolve(strict=True)
assert out.is_relative_to(root) and out.is_dir() and not any(out.iterdir())
inputs = ('acceptance', 'verification', 'check', 'unit-artifacts', 'unit-diagnostic', 'probe-D5a')
paths = [path for name in inputs for path in (root / name).rglob('*')]
paths += [root / name for name in ('REVIEW_REPORT.md', 'metadata.json', 'DRAFT_PR.md',
                                 'collect_evidence.py', 'prepare_evidence.py')]
frames = {
    'baseline': {'05-hospital-page3.png', 'hospital-page3-last.png', '07-eat-doctor.png'},
    'a1-restart': {'load-a.png'},
    'b2-restart': {'load-a.png'},
    'b3-restart': {'load-a.png'},
    'missing-slot': {'00-title.png', 'load-missing.png'},
    'choices-live': {'save-choices.png', 'load-choices.png', 'resave-choices.png'},
    'choices-restart-doctor': {'load-choices.png', 'choose-eat-doctor.png'},
    'choices-restart-corpse': {'load-choices.png', 'choose-eat-corpse.png'},
    'ending': {'load-ending.png', 'second-page31-to-ending34-end-screen.png'},
}
parts = []
for source in sorted(paths):
    if not source.is_file() or source.is_symlink() or source.resolve() != source:
        continue
    relative = source.relative_to(root)
    names = relative.parts
    if any(name in ('profile', 'instead-home', 'diff', '__pycache__') for name in names):
        continue
    if 'nlbnavigator-home' in names and source.name != 'slot1.sav':
        continue
    if 'instead-appdata' in names and source.name != 'save9':
        if not (source.name == 'insteadrc' and names[:3] == ('acceptance', 'phases', 'baseline')):
            continue
    if 'instead-game-overlay' in names and 'instead-appdata' not in names:
        if source.name != '.nlb-test-trace.tsv':
            continue
        if any((source.parent.parent / name).is_file()
               for name in ('instead-state.tsv', 'instead-state.incomplete.tsv')):
            continue
    if source.suffix == '.png':
        if names[:2] != ('acceptance', 'phases') or source.name not in frames.get(names[2], ()):
            continue
    elif source.name not in ('save9', 'insteadrc', 'instead-without-autosave', 'session-bus.conf',
                             'xdotool', 'supervisor.ready') and source.suffix not in {
        '.log', '.json', '.jsonl', '.tsv', '.sh', '.sav', '.py', '.md', '.script', '.txt',
    }:
        continue
    target = out / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    data = source.read_bytes()
    if source.suffix not in ('.json', '.jsonl', '.tsv', '.log', '.txt') or len(data) < 780_000:
        shutil.copyfile(source, target)
        continue
    position, chunks = 0, []
    while position < len(data):
        end = min(position + 750_000, len(data))
        if end < len(data):
            end = data.rfind(b'\n', position, end) + 1
            assert end > position, source
        part = target.with_name(f'{target.name}.part-{len(chunks)+1:03d}.txt')
        part.write_bytes(data[position:end])
        chunks.append(str(part.relative_to(out)))
        position = end
    assert data == b''.join((out / name).read_bytes() for name in chunks)
    parts.append(dict(original=str(relative), parts=chunks, sha256=hashlib.sha256(data).hexdigest()))
if parts:
    (out / 'PARTS.json').write_text(json.dumps(parts, ensure_ascii=False, indent=2) + '\n')
    (out / 'PARTS.md').write_text(
        '# Исходные файлы по частям\n\nОбъедините части побайтово по порядку в PARTS.json. '
        'Для каждого восстановленного файла проверьте указанный SHA-256.\n')
files = sorted(path for path in out.rglob('*') if path.is_file())
(out / 'SHA256SUMS.txt').write_text(''.join(
    f'{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(out)}\n' for path in files))
print(f'Файлы: {len(files)}, разбитые источники: {len(parts)}')
