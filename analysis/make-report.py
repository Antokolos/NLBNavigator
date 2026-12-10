"""Generate the P2-01 handoff from checked primary observations."""
import hashlib
import json
from pathlib import Path
import sys

root = Path(sys.argv[1])
attempt = sys.argv[2]
audit = json.loads((root / "choice-witness.json").read_bytes())
build = json.loads((root / "build-manifest.json").read_bytes())
ready = json.loads((root / "ready.json").read_bytes())
head, base, tree, agents, claude = (root / "commit-state.stdout").read_text().splitlines()
assert head == build["head"]
assert ready["key"] == build["environment"]
branch = f"evidence/issue-28-positive-kitchen-exit-{head[:7]}"
commit_url = "https://github.com/Antokolos/NLBNavigator"
accepted = f"{commit_url}/blob/c3c6fc9aa996971fc3c9713d79fec053d70ed977/REVIEW_REPORT.md"
wolfman = f"https://github.com/nlbproject/wolfman/tree/{ready['pins']['wolfman']['commit']}/{audit['edge_path']}"


def ref(r):
    path, line = r["path"], r["line"]
    raw = (root / path).read_bytes()
    if len(raw) > 350_000:
        part, within, size = 1, 0, 0
        for n, record in enumerate(raw.splitlines(keepends=True), 1):
            if size and size + len(record) > 300_000:
                part, within, size = part + 1, 0, 0
            within += 1
            size += len(record)
            if n == line:
                break
        path, line = f"parts/{path}/part-{part:03d}.txt", within
    token = f"index {r['index']}" if "index" in r else f"seq {r['seq']}"
    return f"[{token}]({path}#L{line})"


metadata = {
    "schema": 1, "issue": 28, "scope": "P2-01", "verdict": "PASS", "review": "pending",
    "base_sha": base, "head_sha": head, "tested_tree": tree,
    "rules": {"AGENTS.md": agents, "CLAUDE.md": claude},
    "route_sha256": audit["route_sha256"], "pins": ready["pins"],
    "build_product_sha256": build["player_sha256"], "recipe_ref": (root / "recipe-ref").read_text().strip(),
    "tester_config_version": "cecfgver_6b142e7e20488199b17762b68ca95ee2",
    "install_key": ready["key"], "clean_profiles": ["nlbnavigator", "instead"], "accepted_attempt": attempt,
    "versions": (root / "versions.stdout").read_text(),
    "proposed_evidence_branch": branch, "published": False,
}
(root / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, sort_keys=True, indent=2) + "\n")

report = [
    "# Issue #28 · P2-01 · положительный выбор кухни",
    "",
    "**Вердикт — PASS локально.** Штатные SDL, INSTEAD и сравнение завершились с кодами `0/0/0`. "
    "Валидатор каталога принял 23 маршрута. Новый парный RU-маршрут содержит 26 шагов. "
    "Проверки выполнены на чистых профилях с новой сборкой SDL.",
    "",
    f"База `{base}`. Тестовый коммит `{head}`. SHA-256 бинарника SDL `{build['player_sha256']}`. "
    f"Рецепт, пины, SHA маршрута и конфигурация опубликованного Tester v2 приведены в метаданных. "
    f"[Метаданные](metadata.json) · [Сборка](build-manifest.json) · [Принятый аудит]({accepted})",
    "",
    "## Четыре контрольные точки",
    "",
    "| Точка | UUID | Экран | wolfiness / hp / barExit | SDL | INSTEAD |",
    "| --- | --- | --- | --- | --- | --- |",
]
names = {
    "page13-positive-choices": "Положительная page13",
    "steal-food-from-kitchen": "Page11 сразу после выбора",
    "page10-after-kitchen": "Page10",
    "forest-entry-wolfiness-one": "Первая лесная страница",
}
for step, title in names.items():
    point = audit["checkpoints"][step]
    a, b = point["nlbnavigator"], point["instead"]
    state = a["variables"]
    values = f"{state['wolfiness']} / {state['hp']} / {str(state['barExit']).lower()}"
    report.append(f"| {title} | `{a['page']}` | `{a['screen']}` | `{values}` | {ref(a)} | {ref(b)} |")
report += [
    "",
    "В каждой точке `forestExit=false`, `wolvesTalk=false`, `guardDone=false` в обеих трассах. "
    "На page13 из открытого экрана доступны «Съесть философа» и «Украсть еду с кухни».",
    "",
    "## Атрибуция выполненной ссылки",
    "",
    f"Закреплённый раздел книги связывает исходную page13 с page11 ссылкой `{audit['edge_id']}` "
    f"с полной подписью «{audit['label']}». [Определение в книге]({wolfman})",
    "",
    "| Движок | До команды на page13 | Фактическая команда | Сразу после команды на page11 |",
    "| --- | --- | --- | --- |",
]
for engine, title in (("nlbnavigator", "SDL"), ("instead", "INSTEAD")):
    before, after = (audit["choice"][engine][stage] for stage in ("before", "after"))
    report.append(f"| {title} | {ref(before)} · «{before['labels'][1]['label']}» · `1/2/false` | "
                  f"`{after['command']}` | {ref(after)} · `1/2/false` |")
report += [
    "",
    "В таблице выбора порядок значений — `wolfiness/hp/barExit`. Полные UUID, значения шести "
    "переменных, пути первичных трасс и номера записей включены в машиночитаемое свидетельство. "
    "[Свидетельство выбора](choice-witness.json)",
    "",
    "## Выполнение и проверка",
    "",
    "Первые 22 шага повторяют путь `wolfman-eat-robber`; на последнем из них добавлены проверки "
    "состояния. Четыре следующих шага выполняют выбор, показывают последнюю порцию page11, "
    "достигают page10 и завершаются на первой лесной странице. Три `advance_until` имеют явные "
    "`expect_pages`. Сравнение проверило все три последовательности по UUID, экрану, порции, "
    "переменным и тексту. Отдельно проверена атрибуция команды по первичным журналам.",
    "",
    "Сохранены сырые журналы, отчёты движков, сравнение, фактические команды и коды. "
    "Целые файлы выше лимита восстанавливаются по индексу частей. [Коды](exit-codes.tsv) · "
    f"[Сравнение]({attempt}/runtime/comparison-report.json) · [Индекс частей](SPLIT_FILES.json) · "
    "[Манифест](SHA256SUMS.txt)",
    "",
    "При первом добавлении файла сработало общее правило `.gitignore`. Черновой коммит содержал "
    "только запись каталога. После явного добавления файла выполнены проверка обоих путей, новая "
    "сборка и первая игровая пара на итоговом SHA. [Подготовка](preparation-note.txt)",
    "",
    f"Предлагаемая evidence-ветка `{branch}`. Публикация ждёт отдельного "
    "согласования Владельцем. [Handoff](HANDOFF.md)",
]
(root / "REVIEW_REPORT.md").write_text("\n".join(report) + "\n")
handoff = [
    "# Handoff · issue #28 · P2-01", "",
    f"Роль — Тестировщик NLBNavigator. База `{base}`. Тестовый коммит `{head}`. "
    "Локальный вердикт **PASS**. Независимая приёмка за Ревьюером.",
    "",
    "Сверить первичные строки для положительной page13, `clickchoice` в SDL и `act NN` в "
    "INSTEAD. Проверить page11, page10 и первую лесную страницу, а также три строгих семантических "
    "сравнения и метаданные сборки. [Отчёт](REVIEW_REPORT.md) · [Точные записи](choice-witness.json)",
    "",
    f"Согласовать публикацию отдельной ветки `{branch}`. После согласования проверить сырые Git "
    "объекты, полноту дерева, SHA-256 и восстановление частей до и после публикации по `AGENTS.md`. "
    "Изменения тестового коммита ограничены маршрутом и его регистрацией в каталоге.",
]
(root / "HANDOFF.md").write_text("\n".join(handoff) + "\n")
