"""Generate reviewer-facing findings and per-edge follow-up from audit outputs."""
import json
import sys
from pathlib import Path


def main():
    root = Path(sys.argv[1])
    def load(name):
        return json.loads((root / name).read_bytes())

    graph = load("transitions.json")["graph"]
    coverage = {r["id"]: r for r in load("coverage-by-transition.json")}
    candidates = load("bounded-search.json")["candidates"]
    pairs = {(r["source"], r["target"]): r for r in load("page-pairs.json")}
    baseline = {p["id"]: p for p in load("coverage-baseline.json")["pages"]}
    source_page = graph["pages"]
    findings = [
        ("P2-01", "Высокий", "Кухня при положительной волчности",
         ["fab7dbf7-e99d-44d0-80dc-a1ddc04088db"],
         ["wolfman-eat-robber", "wolfman-chase-robber"],
         "Переиспользовать префикс eat до положительной page13 и выбрать «Украсть еду с кухни». "
         "Проверить page11 при тех же hp/волчности, затем page10, установку barExit и выход из бара.",
         "Низкая. Достаточно choose и expect в обоих движках. Проверка ID ребра потребует события."),
        ("P2-02", "Высокий для трассировки", "page28 → page35a и выход к page36",
         ["e5d3f8a2-3df3-4a97-996f-420691a64f2a", "return:d6b53c8e-e4ae-492c-8489-89a67cf8d41e",
          "3a91363a-2df7-4b18-a7cc-d9f7dcaa893f", "enter:d5044b52-9786-43aa-b097-67a7b3220d6a"],
         ["wolfman-forest-wolfiness-three-ending37", "wolfman-guard-high-wolves-attack"],
         "На существующей трассе page28 при 3/4 и guardDone=false ведёт к page35a с guardDone=true. "
         "Между наблюдаемыми page35a и page36 отдельно установить возврат в контейнер, приоритет guardDone "
         "и вход к злодею. Дополнительный сюжетный маршрут для 3/4 избыточен.",
         "Средняя. События перехода mode/id, source/target и результат guard до входа."),
        ("P2-03", "Средний", "page36 / 36b и альтернативные пороги",
         ["fee69761-91f3-4060-85dc-17ecc73cf524", "aa535c0e-be02-476d-99ab-0fb3814216a6",
          "58c88025-34cb-47f4-9d4e-286a46e6a9d8", "fe87465e-80fd-415c-8d4f-33f6c0562504",
          "4af3e3a9-2715-42db-a544-4a2be9673d74", "5cd09acb-872e-42d2-bdcf-2e0dff9c05d1"],
         ["wolfman-guard-low-wolfiness-escape", "wolfman-guard-high-wolves-talk-ending38",
          "wolfman-forest-wolfiness-three-ending37", "wolfman-forest-wolfiness-one-hawthorn-ending39",
          "wolfman-police-hospital-corpse-ending41"],
         "Пороги 0/1/2/3 на page36 и hp=1/2 на page40 уже имеют парные наблюдения. Для независимой проверки "
         "внутреннего состояния сопоставить tag HUMAN/WOLF, порядок SPUSH → ACT → POP → IF → TAG и выбор "
         "активной ссылки. Для >3 и отрицательной волчности подтверждённый путь неизвестен.",
         "Средняя. Экспортировать прямой tag комнаты и снимок выбранного guard."),
        ("P2-04", "Высокий для трассировки", "Возвраты, повторный вход и родительские ссылки",
         ["return:e40f707a-3934-43b4-b302-9ea6b4461531",
          "return:86893ac1-6506-4fdd-bbfc-8008d6ad6b31", "enter:34e50ebc-ea2b-4714-81a1-ae8fca22c399",
          "enter:5ce20904-0ac9-422b-b8c6-ad6dbc89d981", "enter:b45ff8f3-4052-467e-bffa-4a420b67a7b3",
          "return:3792ac23-4da9-4539-a393-95780a98771a:93a2e5c6-177f-4c0d-8437-a6691403960b",
          "return:e0d11a50-50d2-4521-be11-10267f8aab92:57bfa54c-a18e-4322-b9ad-2eb6559c4298"],
         ["wolfman-chase-robber", "wolfman-forest-wolfiness-two-page18-bypass",
          "wolfman-forest-wolfiness-one-hawthorn-ending39", "wolfman-forest-wolfiness-one-kalina-ending34"],
         "На существующих префиксах проверить завершение бара и леса и вложенные возвраты с use_mpl. "
         "Фиксировать false перед первым входом и true при возврате. При true ожидается выход через "
         "родительскую auto-ссылку вместо повторного входа. Минимумы для редких комбинаций отмечены "
         "как кандидаты либо неизвестны.",
         "Средняя/высокая. Нужен точный ID родительской ссылки в событии return, scope/stack и причинный ID команды."),
        ("P2-05", "Средний", "Другие исходы guard и ссылки без однозначного события",
         [],
         ["wolfman-guard-high-wolves-talk", "wolfman-guard-high-wolves-attack",
          "wolfman-guard-low-wolfiness-escape", "wolfman-forest-wolfiness-two-page24-bypass"],
         "Сначала усилить наблюдаемость на известных префиксах. Для новых state-комбинаций использовать "
         "кратчайшего кандидата и перепроверить guards/effects из чистого старта; отсутствие кандидата оставить UNKNOWN.",
         "Средняя. Для отдельных присваиваний хватит expect.variables; для служебных переходов нужна трассировка."),
    ]
    grouped = []
    for key, priority, title, ids, routes, expectation, cost in findings:
        grouped.append({"id": key, "priority": priority, "title": title, "edge_ids": ids,
                        "existing_routes": routes, "expected_check": expectation, "cost_and_api": cost,
                        "classification": "coverage gap or trace granularity; no defect reproduced"})
    manual = {e: f["id"] for f in grouped for e in f["edge_ids"]}
    detail = []
    for key, row in coverage.items():
        if row["paired_observed"] and key not in manual:
            continue
        e = graph["edges"][key]
        path = min((c for c in candidates if c["edge"] == key), key=lambda x: len(x["path"]), default=None)
        related = [ref["route"] for ref in row["declared_segment_candidates"]]
        related += [w["case"].split("/", 1)[-1] for w in row["displayed_choice"]]
        related += baseline.get(row["source"], {}).get("routes", [])
        related += baseline.get(row["target"], {}).get("routes", [])
        observed = pairs.get((row["source"], row["target"]), {}).get("observed", [])
        detail.append({"id": key, "source": row["source"], "target": row["target"],
                       "source_caption": source_page[row["source"]]["caption"],
                       "target_caption": source_page[row["target"]]["caption"],
                       "guard": e["guard"], "priority_group": manual.get(key, "P2-05"),
                       "nearest_existing_routes": list(dict.fromkeys(related))[:3],
                       "shortest_model_candidate": path,
                       "shortest_runtime_route": None,
                       "check": "Capture selected link/synthetic ID, guard state, scope and source/target visit effect",
                       "published_projection_count": len(observed),
                       "first_projection_witness": observed[0] if observed else None,
                       "confirmed_runtime_path_scope": ("separate projected endpoints; see page-pairs.json"
                                                        if observed else "no observed endpoint projection")})
    (root / "gaps.json").write_text(json.dumps({"groups": grouped, "edge_followups": detail},
                                               indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    md = ["# Пробелы, приоритеты и ближайшие префиксы", "",
          "Подробные записи содержат ID, guard, кандидаты из начального состояния и ближайшие маршруты.",
          "Кратчайшие цепочки из ограниченного поиска требуют независимой проверки. "
          "Таблица фиксирует качество имеющихся доказательств и запросы к наблюдаемости.", "",
          "| ID | Приоритет | Область |", "| --- | --- | --- |"]
    md += [f"| {g['id']} | {g['priority']} | {g['title']} |" for g in grouped]
    for g in grouped:
        md += ["", f"## {g['id']} · {g['title']}", "",
               "Ближайшие маршруты — " + ", ".join("`" + r + "`" for r in g["existing_routes"]) + ".", "",
               g["expected_check"], "", g["cost_and_api"]]
    (root / "gaps.md").write_text("\n".join(md) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
