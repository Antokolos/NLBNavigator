"""Сформировать отчёт с прямыми ссылками на уже сохранённые результаты."""
from pathlib import Path
import json
import sys

out=Path(sys.argv[1]).resolve(strict=True)
metadata=json.loads((out/"metadata.json").read_text())
cases=metadata["smoke"]
refs=metadata["pr"]
build=metadata["build"]["manifest"]
inventory=metadata["inventory"]["files"]
before=inventory["after-setup"]
after=inventory["after-acceptance"]
assert before["sha256"]==after["sha256"]
work=out/"logs"

def link(label,path):
    return f"[{label}]({path})" if (out/path).is_file() else "—"

def duration(label):
    return (work/f"{label}.time").read_text().strip().splitlines()[-1].split("=")[-1]

def run_artifacts(label):
    data=cases[label]
    run=Path("runs")/Path(data["run"]).name
    codes=data.get("codes",{})
    triplet="/".join(str(codes.get(key,"—")) for key in ("instead","nlbnavigator","compare"))
    checks=data["checks"]
    x11=checks.get("x11",{})
    profile=checks.get("profile",{})
    return data,run,triplet,checks,x11,profile

def links(*items):
    return " · ".join(v for label,path in items if (v:=link(label,path))!="—")

complete=all(case["checks_passed"] for case in cases.values())
instead_count=sum(case.get("codes",{}).get("instead")==0 and "profile" in case["checks"] for case in cases.values())
nlb_fail="nlbnavigator_report" in cases["05-smoke-first"]["errors"]
lines=[
    "# PR №82 — окончательная независимая проверка в Tester",
    "",
    "## Вердикт",
    "",
    ("Оба обязательных парных прогона прошли. Критерии локальной функциональной приёмки выполнены."
     if complete else
     f"Локальная функциональная приёмка **заблокирована**. Обязательный парный результат получен не в обоих прогонах. "
     f"INSTEAD подтвердил исправленную последовательность Openbox в {instead_count} из 2 прогонов."),
    "",
    f"Проверенный HEAD `{metadata['head']}`, `main` `{metadata['main']}`, `UE` `{metadata['ue']}`. "
    "Роль — Тестировщик. В точном checkout полностью прочитаны `AGENTS.md` и `CLAUDE.md` и сверены с main. "
    "Отдельно прочитан Handoff Разработчика. GitHub API подтвердил открытый Draft и CI №283 на этом HEAD. "
    "CI завершился с первой попытки, 28/28 jobs. [Draft PR №82](https://github.com/Antokolos/NLBNavigator/pull/82) · "
    "[CI №283](https://github.com/Antokolos/NLBNavigator/actions/runs/47305856936) · [Handoff](references/HANDOFF.md) · [Refs](logs/refs-before.tsv)",
    "",
    "## Среда, сборка и команды",
    "",
    "Использован прежний контейнер Tester и холодный префикс из исходной приёмки. "
    "Сборка выполнена в отдельном новом каталоге из нового чистого checkout. "
    "Каждый smoke запущен из отдельной чистой Bash-оболочки с приватными HOME/XDG/TMPDIR и собственным новым корнем вывода. "
    "Первый результат проверен и записан до вызова второго. В обоих применён штатный `smoke.sh` без искусственной задержки, "
    "диагностического `LD_PRELOAD`, принудительного программного рендерера и автоматических повторов. "
    "[Параметры среды](metadata.json) · [Изоляция оболочки](audit/in-clean-shell.sh) · [Проверка checkout](logs/checkout.log)",
    "",
    "| Команда | Exit | Время, с | Первичные данные |",
    "| --- | ---: | ---: | --- |",
]
labels=(("01-maintenance","`bash tools/cloud/maintenance.sh --check tester`"),("02-new-build-run","`bash tools/cloud/maintenance.sh --new-run`"),
        ("03-build","`bash tools/cloud/build.sh <новый каталог>/build`"),("04-build-provenance","Сверка build-manifest, плеера, ключа и pins"),
        ("05-smoke-first","`bash tools/cloud/smoke.sh <build>/nlb_sdl`, запуск 1"),
        ("06-smoke-second","`bash tools/cloud/smoke.sh <build>/nlb_sdl`, запуск 2"),
        ("07-openbox-tests","Девять целевых тестов Openbox"),("08-static","`git diff --check` и чистота checkout"))
for label,command in labels:
    exit_code=metadata["run_exit_codes"][label]
    lines.append(f"| {command} | `{exit_code}` | {duration(label)} | {links(('Команда',f'logs/{label}.command'),('Журнал',f'logs/{label}.log'))} |")
lines += [
    "",
    f"Собраны `nlb_main`, `nlb_sdl` и `nlb_save_portion_test`. Ключ среды `{build['environment']}` "
    f"совпадает с `ready.json`. SHA-256 `nlb_sdl` `{build['player_sha256']}` подтверждён независимым чтением бинарника. "
    "[Манифест](build/build-manifest.json) · [Сверка](logs/04-build-provenance.log) · [Реальные пути библиотек](build/nlb-sdl-ldd.txt)",
    "",
    f"Инвентаризации до и после совпали побайтно, включая хеши файлов и метаданные кроме `atime`. "
    f"Обе содержат {before['records']} записей и имеют SHA-256 `{before['sha256']}`. "
    f"У `ready.json` и `manifest.json` одинаковый SHA-256 `{metadata['build']['ready_and_manifest_sha256']}`. "
    f"Проверены `wolfman` `{metadata['build']['pins']['wolfman']}`, `instead-export` `{metadata['build']['pins']['instead-am_i_a_monster_vn']}` и "
    f"базовая тема `{metadata['build']['pins']['instead']}`. [До](logs/prefix-before.log) · [После](logs/prefix-after.log) · [Порядок частей](inventory/PARTS.json)",
    "",
    "## Результаты двух штатных smoke",
    "",
    "| Запуск | INSTEAD / NLBNavigator / comparator | Отчёты и первичные состояния |",
    "| --- | --- | --- |",
]
for index,label in enumerate(cases,1):
    data,run,triplet,checks,x11,profile=run_artifacts(label)
    items=links(("Коды",run/"exit-codes.tsv"),("Отчёт INSTEAD",run/"instead/route-report.json"),
                ("TSV",run/"instead/instead-state.tsv"),("Отчёт SDL",run/"nlbnavigator/route-report.json"),
                ("JSONL SDL",run/"nlbnavigator/state-log.jsonl"),("Компаратор",run/"comparison-report.json"),
                ("stderr SDL",run/"logs/nlbnavigator/stderr.log"),("Сверка",f"logs/{label}.verification.json"))
    lines.append(f"| {index} | `{triplet}` | {items} |")
lines += [
    "",
    "| Запуск | Openbox ready, с | Старт INSTEAD, с | Окно видно, с | `title render_ack`, с | Маркер и HOME |",
    "| --- | ---: | ---: | ---: | --- | --- |",
]
for index,label in enumerate(cases,1):
    data,run,triplet,checks,x11,profile=run_artifacts(label)
    def event(key):
        return f"{x11[key]['time_s']:.6f}" if key in x11 else "—"
    seq=x11.get("title_render_ack",{}).get("seq")
    owner=f"`{profile['home_mode']}`, обычный файл `{profile['marker_mode']}`, 0 байт" if profile else "—"
    lines.append(f"| {index} | {event('openbox_ready')} | {event('player_start')} | {event('window_discovery')} | "
                 f"{event('title_render_ack')}, seq={seq} | {owner}. {links(('X11 JSONL',run/'instead/x11-diagnostics.jsonl'),('Маркер',run/'startup-marker/.openbox-started'))} |")
lines += ["","Время X11 указано относительно старта внутреннего раннера. Путь каждого настоящего маркера содержится в `openbox_ready.startup_marker`. При наличии успешного отчёта проверены семь точных идентификаторов шагов и `ok=true`, `errors=[]`. Коды очистки взяты из наблюдателей каждого выполненного процесса.",""]
if not complete:
    lines += [
        "Код `—` означает, что этап компаратора не запускался. Его отсутствие в неуспешной паре соответствует штатному `smoke.sh`.",
        "",
        "Симптом SDL зарегистрирован по штатному тайм-ауту и отсутствию `state-log.jsonl`. "
        "Пассивное чтение `/proc` во время первой пары подтвердило живой процесс без журнала состояния. "
        "Доступ к его `maps` вернул `EACCES`. Причина блокировки SDL и связь с изменением Openbox остаются неустановленными. "
        "[Черновик issue для Разработчика](ISSUE_DRAFT.md) · [Пассивное наблюдение](logs/05-smoke-first-proc.log)",
        "",
    ]
lines += [
    "Первая проверка моей обёртки выявила отсутствие `/usr/bin/time`, код `1` до запуска Maintenance. "
    "Для длительностей использован встроенный Bash `time`. Все фактические функциональные запуски сохранены. [Журнал preflight](logs/wrapper-timer-preflight.log)",
    "",
    "Объём этой проверки — две пары `wolfman-opening` и девять целевых регрессий Openbox. "
    "Полный runtime-каталог, Maven и runtime D1–D5 остались за пределами задания. "
    "Вывод относится к прежнему контейнеру и прежнему префиксу. Для нового чата с опубликованной средой нужна отдельная входная проверка.",
    "",
    "## Handoff",
    "",
    "Продолжить как Тестировщик PR №82. Сверить refs и прочитать целиком AGENTS.md и CLAUDE.md. "
    "Передать первичные журналы Ревьюеру. Для окончательной парной приёмки требуются два штатных прогона exact HEAD в ранее отказавшем Tester "
    "с `0/0/0`, семью шагами и подтверждённым завершением. Публиковать первичные результаты отдельной evidence-веткой и проверять её через GitHub API. "
    "Вопросы Ready, merge и изменения настроек относятся к Владельцу.",
    "",
    "[metadata.json](metadata.json) · [SHA256SUMS.txt](SHA256SUMS.txt)",
]
(out/"REVIEW_REPORT.md").write_text("\n".join(lines)+"\n")
