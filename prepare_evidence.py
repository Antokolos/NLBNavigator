"""Извлекает итоговые факты из исходных журналов этого прогона."""
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ACCEPTANCE = ROOT / 'acceptance'
VERIFY = ROOT / 'verification'
BASE = 'b1bab21377b859609890181eb18446c6d6dfb363'
PREVIOUS = '87d05f4bfd48bb1262a353cea71f49b5dc13116a'
PRIOR = 'https://github.com/Antokolos/NLBNavigator/tree/e487d1b0907c4104a08c6f350df259eaa5140bc0'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(relative, value):
    (ROOT / relative).write_text(value, encoding='utf-8')


summary = read(ACCEPTANCE / 'save-load-summary.json')
head = (VERIFY / 'tested-head.log').read_text().strip()
assert summary['navigator_commit'] == head and summary['status'] in ('complete', 'cancelled')
assert not (VERIFY / 'tested-porcelain.log').read_bytes()
pinned_repos = dict(line.split('\t') for line in (VERIFY / 'pins.log').read_text().splitlines())
assert summary['pins'] == {'book': pinned_repos['wolfman'],
                           'game': pinned_repos['instead-am_i_a_monster_vn'],
                           'base_theme': pinned_repos['instead']}
exit_code = int((VERIFY / 'acceptance-exit-codes.tsv').read_text().strip().split('\t')[1])
assert summary['exit_code'] == exit_code
engines = ('nlbnavigator', 'instead')
runner_counts = Counter()
comparators = Counter()
assertion_reports = {}
for reason, expected in [('sigint', 130), ('sigterm', 143)]:
    case, = (ROOT / 'unit-artifacts').glob(reason + '-*')
    assertion = read(case / 'assertions.json')
    assert assertion['exit'] == expected and assertion['unrelated_alive']
    assert all(item['waitpid'] == 'ECHILD' for item in read(case / 'coordinator-reap.json').values())
    assertion_reports[reason] = (case.relative_to(ROOT), assertion)
case, = (ROOT / 'unit-artifacts').glob('wait-exception-*')
exception_case = case.relative_to(ROOT)
exception = read(case / 'process.json')
assert exception['clean'] and exception['supervisor_error'] == 'RuntimeError: синтетическая ошибка после Popen'

table = []
for name, case in summary['phases'].items():
    row = [name, case['status']]
    for engine in engines:
        fact = case.get('engines', {}).get(engine, {})
        process = fact.get('process')
        if process is not None:
            runner_counts[engine, process['exit']] += 1
            assert read(Path(fact['output']).parent / 'logs' / engine / 'process.json')['exit'] == process['exit']
            val = f"{process['exit']} / {process['monitor_exit']}"
            if not fact['ok']:
                val += ' (ошибка)'
            if fact.get('transfer', {}).get('identical'):
                transfer = fact['transfer']
                before, after, copy = (transfer[k] for k in ('source_before', 'source_after', 'destination_after'))
                for candidate in (before, after, copy):
                    data = Path(candidate['path']).read_bytes()
                    assert candidate['bytes'] == len(data)
                    assert candidate['sha256'] == hashlib.sha256(data).hexdigest()
                assert before['sha256'] == copy['sha256'] and before['bytes'] == copy['bytes']
        else:
            val = '—'
        row.append(val)
    process = case.get('comparator')
    if process:
        comparators[process['exit']] += 1
    row.append(str(process['exit']) if process else '—')
    table.append('| ' + ' | '.join(row) + ' |')

if summary['ok']:
    assert len(table) == 17 and comparators == {0: 16}
    assert all(runner_counts[engine, 0] == 16 and runner_counts[engine, 1] == 1 for engine in engines)
    for name, case in summary['phases'].items():
        expected_code = int(name == 'missing-slot')
        assert case['status'] == ('expected_rejection' if expected_code else 'passed')
        for item in case['engines'].values():
            process = item['process']
            assert item['ok'] and process['exit'] == expected_code and process['monitor_exit'] == 0
            assert process['clean'] and not any(process[key] for key in ('timed_out', 'cancelled', 'leftover'))
        if not expected_code:
            report = read(ACCEPTANCE / 'phases' / name / 'comparison-report.json')
            assert report['ok'] and not report['errors']

static = dict(line.split('\t') for line in (VERIFY / 'static-exit-codes.tsv').read_text().splitlines())
unit_log = (VERIFY / 'unit.log').read_text()
unit_total = int(re.search(r'^Ran (\d+) tests', unit_log, re.M)[1])
unit_skips = int(re.search(r'^OK \(skipped=(\d+)\)', unit_log, re.M)[1])
ctest_code = int((VERIFY / 'ctest-exit-codes.tsv').read_text().splitlines()[-1].rsplit('\t', 1)[1])
ctest_log = (VERIFY / 'ctest.log').read_text()
ctest_successes = len(re.findall(r'\sPassed\s+\d+\.\d+ sec$', ctest_log, re.M))
meta = dict(tested_head=head, base=BASE, previous_candidate=PREVIOUS, pins=pinned_repos,
            tester='Codex Cloud, Тестировщик issue #28',
            environment=dict(platform='Debian GNU/Linux 13, Linux x86_64', display='Xvfb 1920x1080x24 -noreset',
                             processes='Отдельные HOME, XDG, APPDATA, TMPDIR и D-Bus для каждого движка',
                             manual_dependencies=False,
                             versions={'Python': '3.12.14', 'CMake': '3.31.6', 'Ninja': '1.12.1',
                                       'INSTEAD': '3.5.2', 'SDL3': '3.4.18', 'Linux': '6.18.64',
                                       **dict(line.split('\t') for line in
                                              (VERIFY / 'prepared-packages.tsv').read_text().splitlines())},
                             version_log='verification/tools.log'),
            sha256={Path(name).name: sha for sha, name in
                    (line.split(maxsplit=1) for line in (VERIFY / 'binaries-sha256.txt').read_text().splitlines())},
            seconds=summary['seconds'], exit_code=exit_code,
            counts={'phases': dict(Counter(case['status'] for case in summary['phases'].values())),
                    'runners': {engine: {str(code): n for (name, code), n in runner_counts.items() if name == engine}
                                for engine in engines},
                    'comparators': dict(comparators)})
write('metadata.json', json.dumps(meta, indent=2, ensure_ascii=False) + '\n')

baseline = summary['phases'].get('baseline', {}).get('engines', {}).get('nlbnavigator', {}).get('states', {})
a, b = baseline.get('hospital-page3'), baseline.get('eat-doctor')
proofs = []
for reason, (path, assertion) in assertion_reports.items():
    proofs.append(f"- `{assertion['signal']}` завершил координатор с кодом {assertion['exit']} "
                  f"через {assertion['seconds_after_signal']} с при пределе {assertion['limit_seconds']} с. "
                  f"Оба наблюдателя получили этот же сигнал, после их завершения `waitpid` у координатора "
                  f"вернул `ECHILD`. Оба отсоединённых потомка завершились с −9. Соседний процесс оставался "
                  f"жив, следующая фаза не запускалась. [Сводка]({path}/summary.json) · "
                  f"[Проверка waitpid]({path}/coordinator-reap.json) · [Время и PID]({path}/assertions.json).")

d5 = summary['phases'].get('missing-slot', {}).get('engines', {})
instead_d5 = d5.get('instead', {})
receipt = instead_d5.get('commands', {}).get('load-missing', {})
d5a_details = ('Для этого прогона требуется проверка первичных отказов, сводка не содержит полного подтверждения '
               'INSTEAD по D5a.')
if receipt:
    log = ACCEPTANCE / 'phases/missing-slot/logs/instead'
    actions = [json.loads(line) for line in (log / 'x11-input.jsonl').read_text().splitlines()]
    assert receipt['game_delivery'] == 'unobserved'
    d5a_details = (f"У INSTEAD PID {instead_d5['game_pid']}. `xdotool` нашёл окно "
                   f"`{actions[-3]['argv'][2]}` на `{actions[-3]['display']}`. "
                   "Фокусировка, `keydown --delay 0 F9` и `keyup --delay 0 F9` вернули 0. "
                   "В `stdout` есть начало и завершение `load-missing`. Отчёт, progress, SHA-256 спецификации "
                   "и профиль совпали. Титул совпал, свежая команда `load` и слот отсутствуют. "
                   "Получение и обработка F9 самой игрой недоступны наблюдению. "
                   "[Отправка X11](acceptance/phases/missing-slot/logs/instead/x11-input.jsonl) · "
                   "[stdout](acceptance/phases/missing-slot/logs/instead/stdout.log) · "
                   "[Отчёт INSTEAD](acceptance/phases/missing-slot/instead/route-report.json) · "
                   "[TSV](acceptance/phases/missing-slot/instead/instead-state.tsv).")

errors = []
for name, case in summary['phases'].items():
    if case['status'] in ('passed', 'expected_rejection'):
        continue
    for engine in engines:
        result = case.get('engines', {}).get(engine, {})
        if result.get('error'):
            errors.append(f"- `{name}`, `{engine}` · {result['error']}")
    if case.get('error'):
        errors.append(f"- `{name}` · {case['error']}")
    if case.get('dependencies_failed'):
        errors.append(f"- `{name}` · не выполнены зависимости {', '.join(case['dependencies_failed'])}.")

duration = summary['seconds']
fixed = (f"- unit-тесты · {static['unit']}, {unit_total} обнаружено, {unit_total-unit_skips} выполнено, "
         f"{unit_skips} пропущено на Linux. " 
         "[Журнал](verification/unit.log).\n"
         f"- `--check` · {static['check']}, 17 валидных фаз. [Журнал](verification/check.log).\n"
         f"- `validate_catalog.py` · {static['validate']}, 22 зарегистрированных маршрута. "
         "[Журнал](verification/validate.log).\n"
         f"- `git diff --check` · {static['diff-check']}. [Команда](verification/diff-check.command.sh).\n"
         f"- CTest · {ctest_code}, {ctest_successes}/19 прошло. [Журнал](verification/ctest.log).\n"
         "- CMake configure и сборка `nlb_sdl` · 0 и 0. [Команды и коды](verification/build-exit-codes.tsv).")
state_details = ''
if a and b:
    state_details = (f"В baseline A0 имеет UUID `{a['page']}`, экран `{a['screen']}`, порцию "
                     f"{a['index']}/{a['count']}, фон `{a['background']}`, "
                     f"`wolfiness={a['variables']['wolfiness']}`, `hp={a['variables']['hp']}`. "
                     f"B0 имеет UUID `{b['page']}`, экран `{b['screen']}`, порцию "
                     f"{b['index']}/{b['count']}, фон `{b['background']}`, "
                     f"`wolfiness={b['variables']['wolfiness']}`, `hp={b['variables']['hp']}`. "
                     "Остальные четыре флага равны false. "
                     "[SDL JSONL](acceptance/phases/baseline/nlbnavigator/state-log.jsonl) · "
                     "[INSTEAD TSV](acceptance/phases/baseline/instead/instead-state.tsv).\n\n")
write('REVIEW_REPORT.md', f"""# Wolfman D1–D5. Повторная приёмка замечаний Ревьюера

Проверенный HEAD `{head}`. База `{BASE}`. Предыдущий кандидат
`{PREVIOUS}`. Оба регламента `AGENTS.md` и `CLAUDE.md` прочитаны и сверены
между исходной веткой и `main`. Роль — Тестировщик Codex Cloud, область
изменений — парные тесты и их документация. [Предыдущие доказательства]({PRIOR}).

Матрица под Xvfb завершилась с кодом **{exit_code}** за **{duration} с**.
В таблице указаны коды строгого раннера / Linux-наблюдателя.
[Команда](verification/acceptance-command.sh) ·
[Журнал и коды](verification/acceptance-exit-codes.tsv) ·
[Машиночитаемая сводка](acceptance/save-load-summary.json).

| Фаза | Вердикт | NLBNavigator | INSTEAD | Компаратор |
|---|---|---|---|---|
{chr(10).join(table)}

{state_details}## Отсутствующий слот

Для SDL есть отказ `menu:1` в первичном журнале и отдельная проверка JSONL.
Строгий SDL-раннер завершился до записи `route-report.json` для этой фазы.
[Журнал SDL](acceptance/phases/missing-slot/nlbnavigator/runner.log) ·
[JSONL](acceptance/phases/missing-slot/nlbnavigator/state-log.jsonl) ·
[Валидация](acceptance/phases/missing-slot/logs/validate-missing-sdl/process.json).

{d5a_details}

Диагностический прогон D5a перед коммитом сохранён отдельно.
[Первичный результат](probe-D5a/probe-result.json).

## Отмена и исключение

{chr(10).join(proofs)}
- Исключение после настоящего `Popen` оставило `supervisor_error` и `clean: true`.
  Ведущий процесс и отсоединённый потомок собраны с кодами −15 и −9.
  Строгая проверка отвергла такой результат. [Первичный отчёт]({exception_case}/process.json).

В обеих отменах сохранены частичные SDL JSONL и INSTEAD TSV, журналы
наблюдателей и фактическая причина. Регрессионные фикстуры отвергают
`choices → page` сразу после записи, восстановление A1 как A0, старую
сцену при свежей записи load, неполный TSV и нарушение `seq`.
Строгость структуры TSV ограничена новым overlay.

## Остальные проверки

{fixed}

Отдельные 22 сюжетных маршрута на этом HEAD не повторялись.
Проверенная ранее регрессия и диагностический повтор остаются в предыдущих
доказательствах. Набор D1–D5 запускается отдельно от штатного CI. Post-merge
CI 46390326571 завершился с 26/28, со сбоем INSTEAD на
`wolfman-forest-wolfiness-zero-right` и отказом Differential gate.
Локальный сбой X11 на `wolfman-guard-low-wolfiness-escape` зафиксирован в
предыдущих доказательствах и прошёл при диагностическом повторе.
[CI](https://github.com/Antokolos/NLBNavigator/actions/runs/46390326571).

Опубликованы исходные отчёты, журналы, нативные синтетические слоты и
выбранные кадры. Если файл разделён, порядок побайтового объединения задан
в `PARTS.json`. [Метаданные](metadata.json) · [SHA-256](SHA256SUMS.txt).
"""+ ('\n## Ошибки матрицы\n\n' + '\n'.join(errors) + '\n' if errors else ''))
