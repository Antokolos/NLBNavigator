from pathlib import Path
import json

root = Path(__file__).resolve().parents[1]
result = json.loads((root / "logs/accepted-results.json").read_text())
head = result["head"]
assert head == "9128ff704d1d03d51a951fd0b599d76f75004053"
assert [(result[mode]["total"], result[mode]["passed"]) for mode in ("pressure", "serial")] == [(15, 15)] * 2
catalog = result["catalog"]
assert catalog["pairs"] == catalog["passed"] == 22
assert all(row["codes"] == [0, 0, 0] for row in catalog["routes"])
assert result["D1-D5"]["ok"] and result["D1-D5"]["exit_code"] == 0 and len(result["D1-D5"]["phases"]) == 17
reg = result["regression"]
for name in ("save-load", "instead-save-load", "d1-d5"):
    row = reg[name]
    assert row["exit"] == 0 and row["clean"] and not row["leftover"]
retry = json.loads((root / "out/accepted/save-portion-retry/outcome.json").read_text())
assert retry["exit"] == 0 and retry["clean"] and not retry["leftover"]
assert reg["save-portion"]["exit"] == -15 and reg["save-portion"]["timed_out"]
achievement_retry = json.loads((root / "out/accepted/achievements-retry/outcome.json").read_text())
assert achievement_retry["exit"] == 0 and achievement_retry["clean"] and not achievement_retry["leftover"]
assert reg["achievements"]["exit"] == -15 and reg["achievements"]["timed_out"]
for label in ("static", "probes", "pressure", "serial", "catalog-parallel", "save-portion-retry", "achievements-retry"):
    assert (root / f"logs/accepted-{label}.exit").read_text().strip() == "0", label


def proof(name):
    evidence = (root / f"logs/{name}-evidence-sha").read_text().strip()
    return f"https://github.com/Antokolos/NLBNavigator/blob/{evidence}/REVIEW_REPORT.md"


def timing(mode, key):
    group = result[mode]["metrics"][key]
    return " / ".join(f"{group[stat]:.3f}" for stat in ("p50", "p95", "max"))


def sizes(mode):
    group = result[mode]["metrics"]["png_bytes"]
    return " / ".join(f"{int(group[stat])}" for stat in ("min", "p50", "max"))


routes = "\n".join(f"| {row['route']} | {row['checkpoints']} | 0/0/0 |" for row in catalog["routes"])
report = f"""# Отчёт о локальной приёмке issue #80

Проверенный HEAD `{head}`, база `0ebc446998d627cdfa2d9efa76f88393cd136f2f`.
Роль Разработчик. AGENTS.md и CLAUDE.md прочитаны полностью. Код плееров,
штатный CI, маршруты, каталог, закреплённые данные и Differential gate
сохранены. [Issue #80](https://github.com/Antokolos/NLBNavigator/issues/80).

Изменения затрагивают Linux/X11-раннер и Lua-адаптер, общую изоляцию через
наблюдатель #79, проверки D1/D5a, тесты и документацию. Клиентское окно
1920×1080+0+0 сохраняет исходное разрешение. PNG даёт те же декодированные
RGB на трёх сценах. Лимиты import 5/7 с сохранены. При обычном advance
каждый щелчок подтверждается свежей сценой. Отдельная отметка готовности
отрисовки не меняет семантический TSV. Проверка F9 без слота сохраняет
`game_delivery: unobserved`.

## Контроль и измерения

- 15/15 последовательных маршрутов и 15/15 в пяти нагрузочных тройках,
  каждый INSTEAD с кодом 0. Пять троек с двумя дополнительными
  генераторами CPU-нагрузки на двух ядрах. Последовательная серия
  выполнялась в одном потоке запуска, независимые регрессии и парный
  каталог делили ту же cgroup.
- Опыт после паузы INSTEAD на {result['controls']['pause_ms']:.3f} мс
  дал десять отправок, десять нажатий SDL, десять подтверждённых сцен
  Lua и индекс 10 из 11. Все команды X11, проверка RGB и изолированный
  контрольный маршрут дали код 0. Управляемые xwininfo и import дали
  1/1, соответствующие Тайм-аут и код 124 записаны.
- Историческая причина тайм-аута xwininfo в CI 46390326571 остаётся
  неизвестной. В этих успешных сериях отсутствие естественного
  тайм-аута не заменяет диагностику исторического случая.

| Серия | Кадры | import p50/p95/max, с | Полный захват p50/p95/max, с | Размер PNG min/медиана/max, байт |
|---|---:|---|---|---|
| Последовательная | {result['serial']['metrics']['capture_seconds']['n']} | {timing('serial', 'import_seconds')} | {timing('serial','capture_seconds')} | {sizes('serial')} |
| Нагрузочные тройки | {result['pressure']['metrics']['capture_seconds']['n']} | {timing('pressure', 'import_seconds')} | {timing('pressure','capture_seconds')} | {sizes('pressure')} |

[Нагрузочные журналы]({proof('pressure-pass')}) ·
[Успешные контроли]({proof('controls-pass')}) ·
[Управляемые отказы]({proof('controls-fail')}) ·
[Сводные данные](extra/accepted-results.json).

## Регрессия

Сборка nlb_main, nlb_sdl и тестов свежая, входы Source и CMake идентичны
проверенной ревизии. [Проверка входов и SHA](extra/accepted-build-inputs.txt).
CTest 19/19. Python 193 исполнено успешно, 18 Windows пропущено, всего
211. Lua lifecycle 11/11. Validate_catalog, D1–D5 --check и diff --check
дали 0. Проверки #68, #69 и достижений прошли. Первый набор VN-порций
остановил внешний наблюдатель через 400,480 с, код −15, десять сценариев
успешны. Полный повтор с лимитом 900 с на весь набор дал 0 через
{retry['seconds']:.3f} с. Первый набор достижений остановлен внешним
наблюдателем на reaward через 900,236 с, код −15. Полный повтор четырёх
сценариев дал 0 через {achievement_retry['seconds']:.3f} с.
[Остановка проверки порций]({proof('portion-timeout')}) ·
[Остановка проверки достижений]({proof('achievements-timeout')}).

D1–D5 — 17/17 фаз, 16 сравнений, код 0. В D5a ожидаемый отказ подтверждён
строгой проверкой слота, событий X11 и прогресса, получение игровым
кодом остаётся `unobserved`. [Сводка D1–D5](runs/regression/d1-d5/save-load-summary.json).

Каталог Wolfman — 22/22 пары, {catalog['checkpoints']} контрольных точек,
{catalog['text_pairs']} сравнений текста, {catalog['advance_pairs']} сравнений
advance_until. Компаратор запускался после двух успешных раннеров.

| Маршрут | Контрольные точки | Коды INSTEAD / SDL / сравнение |
|---|---:|---|
{routes}

[Ранний кандидат, кадр до завершения отрисовки]({proof('candidate1-fail')}) ·
[Ранний кандидат, стартовая клавиша]({proof('candidate2-fail')}) ·
[Контроль перед отделением готовности отрисовки]({proof('candidate3-fail')}).

Файлы .part-001 и далее объединяются побайтно по номеру. Первичные журналы
и контрольные суммы опубликованы отдельно согласно AGENTS.md. Полные
профили и лишние игровые ресурсы исключены. Windows GUI, UE и Godot вне
профиля этой приёмки.

Handoff. Issue #80. Рассматривать точный HEAD `{head}` поверх указанного
main, сверить штатный CI на этом SHA. Владелец определяет Ready, merge и
закрытие issue. [Issue #80](https://github.com/Antokolos/NLBNavigator/issues/80).
"""
(root / "work/report-final-pass.md").write_text(report)
