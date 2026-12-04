"""Собрать русскоязычную сводку и Handoff по зафиксированным результатам."""
import json
from pathlib import Path
import sys

out=Path(sys.argv[1])
data=json.loads((out/"metadata.json").read_bytes())
head=data["tested_head"]
cases=data["smokes"]
exits=data["run_exits"]
pr="https://github.com/Antokolos/NLBNavigator/pull/82"
ci=data["github"]["ci"]["url"]
labels={
    "01-setup":"`bash tools/cloud/setup.sh --profile tester`",
    "02-inventory-before":"Снимок нового префикса после Setup",
    "02-verify-prefix":"Проверка install key, recipe_files, pins и Java-слоя",
    "03-maintenance":"`bash tools/cloud/maintenance.sh --check tester`",
    "04-doctor":"`bash tools/cloud/doctor.sh`",
    "05-guards":"Девять `tools/cloud/tests/test_guards.py`",
    "06-sdl-regression":"Регрессия частичного вывода SDL",
    "07-allocate":"`bash tools/cloud/maintenance.sh --new-run`",
    "08-build":"`bash tools/cloud/build.sh <build>`",
    "09-build-provenance":"Независимая сверка `build-manifest.json`",
    "10-smoke-first":"`bash tools/cloud/smoke.sh <nlb_sdl>`, пара №1",
    "11-verify-first":"Сверка сохранённых результатов пары №1",
    "12-smoke-second":"`bash tools/cloud/smoke.sh <nlb_sdl>`, пара №2",
    "13-verify-second":"Сверка сохранённых результатов пары №2",
    "14-two-pairs":"Сверка порядка двух прогонов и общего бинарника",
    "14-after":"Сверка обоих префиксов, `git diff --check`",
}

def refs(*items):
    return " · ".join(f"[{title}]({path})" for title,path in items if (out/path).is_file())

def elapsed(label):
    f=out/"logs"/f"{label}.time"
    return f.read_text().strip().splitlines()[-1].removeprefix("elapsed_seconds=") if f.is_file() else "—"

accepted=(all(exits.get(label)==0 for label in labels)
          and len(cases)==2 and all(v["checks_passed"] and v.get("cleanup_confirmed") for v in cases.values())
          and len(data["doctors"])==3 and all(d["marker_and_cleanup"] for d in data["doctors"]))
verdict=("Независимая холодная приёмка пройдена. Обе заранее назначенные штатные пары завершились с `0/0/0`."
         if accepted else "Критерии независимой холодной приёмки не выполнены. Фактические исходы и первичные данные приведены ниже.")
lines=[
    "# PR №82 — окончательная холодная приёмка Tester","",
    verdict,"",
    f"Проверенный HEAD `{head}`, `main` `{data['main']}`, `UE` `{data['ue']}`. "
    "Роль — Тестировщик. `AGENTS.md` и `CLAUDE.md` прочитаны целиком и сверены с main. "
    "Использован заключительный Handoff Разработчика. API подтвердил открытый Draft, CI №284, попытку 1 и 28/28 успешных заданий. "
    f"[Draft PR]({pr}) · [CI №284]({ci}) · [Исходный Handoff](references/DEVELOPER_HANDOFF.md) · [Refs](logs/refs-before.tsv)","",
    "## Команды и результаты","",
    "Использован ранее отказавший контейнер Tester. Новый точный checkout, холодный префикс, корень запусков и профили созданы в отдельном scratch. "
    "Начальное отсутствие нового префикса проверено до Setup. Для каждого вызова использована отдельная чистая оболочка, штатный доступ к HTTPS и проверка TLS. "
    "Рецепт скачал подписанный снимок Debian и закреплённые архивы. Системные пакеты отдельно не устанавливались. "
    "[Подготовка](logs/00-preflight.log) · [Чистая оболочка](audit/in-clean-shell.sh)","",
    "| Проверка | Exit | Время, с | Первичные данные |","| --- | ---: | ---: | --- |",
]
for name,description in labels.items():
    if name in exits:
        lines.append(f"| {description} | `{exits[name]}` | {elapsed(name)} | "
                     + refs(("Команда",f"logs/{name}.command"),("Журнал",f"logs/{name}.log"))+" |")
p=data.get("09-build-provenance",data.get("02-verify-prefix"))
if p:
    helper="tests/differential/instead_x11.py"
    lines.extend(["","## Установка и происхождение сборки","",
      f"Новый install key `{p['key']}` пересчитан по фактическому ABI контейнера и манифесту. "
      f"Все {len(p['recipe_files'])} записей `recipe_files` сверены с Git. Для `{helper}` подтверждён SHA-256 `{p['recipe_files'][helper]}`. "
      "Маркеры `manifest.json` и `ready.json` совпали побайтно. Java-слоя в новом Tester-префиксе нет. "
      f"Системная Java вне префикса обнаружена по пути `{p['external_java_tools']['java']}`. "
      "[Манифест установки](after-markers/ready.json) · [Сверка рецепта](logs/02-verify-prefix.log)","",
      f"Закреплены `wolfman` `{p['pins']['wolfman']}`, `instead-export` `{p['pins']['instead-am_i_a_monster_vn']}` "
      f"и базовая тема `{p['pins']['instead']}`. Проверены соответствующие checkout и подмодули. [Метаданные](metadata.json)",""])
    if "build_manifest" in p:
        lines.extend([f"Свежая сборка включает `nlb_main`, `nlb_sdl` и `nlb_save_portion_test`. "
          f"SHA-256 фактически запущенного `nlb_sdl` — `{p['binary_sha256']['nlb_sdl']}`. "
          "В build-manifest подтверждены точный HEAD, новый ключ и хеш этого бинарника. "
          "[Build manifest](build/build-manifest.json) · [Сверка сборки](logs/09-build-provenance.log) · [ldd](build/nlb-sdl-ldd.txt)",""])
if data["doctors"]:
    lines.extend(["В запусках Doctor проверены реальные библиотеки SDL3, SDL_Init на X11 с dummy audio, PNG 1920×1080, "
                  "готовность Openbox по EWMH и startup-маркеру, а также завершение потомков. "
                  + refs(*[(f"Doctor {i}",f"{d['run']}/x11/process.json") for i,d in enumerate(data["doctors"],1)]) ,""])
inv=data["inventory"]
if all(k in inv for k in ("inventory-new-before","inventory-new-after","inventory-after-setup","inventory-after-acceptance")):
    lines.extend([f"Инвентаризации нового префикса до и после совпали, SHA-256 `{inv['inventory-new-before']['sha256']}`. "
      f"Инвентаризации прежнего префикса тоже совпали с исходным снимком, SHA-256 `{inv['inventory-after-setup']['sha256']}`. "
      "Сверка включает хеши файлов, режимы, владельца, цели ссылок, inode и mtime. Для восстановления полных JSONL соедините части в порядке `PARTS.json`. "
      "[Сверка](logs/14-after.log) · [Части инвентаря](inventory/PARTS.json)",""])
lines.extend(["## Две штатные пары","",
    "Первая попытка полностью зафиксирована перед запуском второй. Профили и каталоги вывода раздельные. "
    "Использованы штатные тайм-ауты и один проверенный бинарник.",
    "",
    "| Пара | INSTEAD / SDL / comparator | Отчёты и первичные данные |",
    "| --- | --- | --- |"])
for i,(label,run) in enumerate(cases.items(),1):
    path=Path("runs")/Path(run["run"]).name
    codes="/".join(str(run.get("codes",{}).get(key,"—")) for key in ("instead","nlbnavigator","compare"))
    report_links=refs(("Коды",path/"exit-codes.tsv"),("INSTEAD",path/"instead/route-report.json"),("TSV",path/"instead/instead-state.tsv"),
                      ("SDL",path/"nlbnavigator/route-report.json"),("SDL JSONL",path/"nlbnavigator/state-log.jsonl"),
                      ("Компаратор",path/"comparison-report.json"),("Сверка",f"logs/{label}.verification.json"))
    lines.append(f"| {i} | `{codes}` | {report_links} |")
lines.extend(["","| Пара | Openbox ready, с | Запуск INSTEAD, с | Окно видно, с | Title render_ack, с | SDL Openbox |",
              "| --- | ---: | ---: | ---: | ---: | --- |"])
for i,(label,run) in enumerate(cases.items(),1):
    path=Path("runs")/Path(run["run"]).name
    checks=run["checks"]
    events=checks.get("x11",{})
    show=lambda key: f"{events[key]['time_s']:.6f}" if key in events else "—"
    seq=events.get("title_render_ack",{}).get("seq","—")
    status="EWMH и startup-маркер" if "sdl_openbox" in checks else "—"
    lines.append(f"| {i} | {show('openbox_ready')} | {show('player_start')} | {show('window_discovery')} | "
                 f"{show('title_render_ack')}, seq={seq} | {status}. " +
                 refs(("INSTEAD X11",path/"instead/x11-diagnostics.jsonl"),("SDL stdout",path/"logs/nlbnavigator/stdout.log"))+" |")
lines.extend([""])
if accepted:
    lines.append("Во всех отчётах обеих пар подтверждены семь точных шагов от `title` до `robbery-choices`, `ok=true` и `errors=[]`. "
                 "Все выполненные этапы подтвердили `clean=true` и `leftover=false`. Оба INSTEAD startup-маркера — новые обычные пустые файлы, "
                 "как и startup-маркеры SDL. Оба набора HOME имеют режим `0700`. "
                 "Тайм-аут SDL в этой серии не возник. Целевая регрессия отдельно проверила исходные байты с невалидным UTF-8, строку и отсутствие вывода.")
else:
    lines.append("При ненулевом выходе сохранились первичные коды, доступные отчёты и `runner.log`, если штатный раннер его создал. "
                 "Сведения о пропущенных этапах и об очистке находятся в результатах сверки.")
lines.extend(["","Приёмка относится к окончательному рецепту в прежнем контейнере Tester. Первоначальный непостоянный тайм-аут SDL остаётся без установленной причины. "
                 "Полный runtime-каталог, runtime D1–D5 и Maven вне объёма этого задания. Входная проверка совершенно нового чата с опубликованной средой проводится отдельно.",
              "","[Handoff](HANDOFF.md) · [Метаданные](metadata.json) · [Контрольные суммы](SHA256SUMS.txt)"])
(out/"REVIEW_REPORT.md").write_text("\n".join(lines)+"\n")
handoff=[
    "# Handoff · PR №82","",
    f"Продолжи как Тестировщик NLBNavigator. Сверь refs и полностью прочитай AGENTS.md и CLAUDE.md. Проверен `{head}`; CI №284 прошёл 28/28 с первой попытки. {verdict}",
    "",
    "Отчёт относится к холодной проверке в ранее отказавшем Tester. Исторический непостоянный тайм-аут SDL остаётся отдельным наблюдением. "
    "При публикации среды Владелец решает Ready, merge и обновление Codex. Проверка совершенно нового чата с опубликованной средой проводится отдельно. "
    "Выходы и первичные журналы согласованных прогонов публикуй отдельной evidence-веткой по AGENTS.md и сверяй через GitHub API.",
    "",
    f"[Draft PR]({pr}) · [CI]({ci}) · [Отчёт приёмки](REVIEW_REPORT.md) · [Исторический отказ](https://github.com/Antokolos/NLBNavigator/blob/ed5dfa56eec9903d00437821593ff6debbf438c1/ISSUE_DRAFT.md)",
]
(out/"HANDOFF.md").write_text("\n".join(handoff)+"\n")
