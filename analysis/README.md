# Воспроизведение аудита

`audit.py` использует Python stdlib и штатный `load_route` / `read_instead_trace` из checkout, которому передаётся `--repo`. Укажите checkout точно на `6320d47c3ba55ffb7250af7ae80efd2c15a99871` и книгу/экспорт на пинах из `metadata.json`. Имена и точные evidence commit заданы в `runtime.py`. Запуск не исполняет движки.

```bash
url=https://github.com/Antokolos/NLBNavigator.git
for archive in p1-diagnostic p1-acceptance pr84; do
  git init --bare "$archive.git"
done
git --git-dir=p1-diagnostic.git fetch --no-tags "$url" fe44c8bcd93fa3ca7a4205fb50e2a171090e16df
git --git-dir=p1-acceptance.git fetch --no-tags "$url" c2e618c03094cb8e6990ec5e836742aff5196962
git --git-dir=pr84.git fetch --no-tags "$url" 300cc5a4b0598757420a156e2c964ee87f2ab18b
python3 -B -m unittest discover -s analysis -v
python3 -B analysis/audit.py --repo "$checkout" --book "$wolfman" \
  --export "$instead_export" --pages nlb-pages.json --baseline coverage-baseline.json \
  --archive p1-diagnostic=p1-diagnostic.git --archive p1-acceptance=p1-acceptance.git \
  --archive pr84=pr84.git --out computed
cp coverage-baseline.json computed/
python3 -B analysis/gaps.py computed
(cd computed && sha256sum -c ../reproducibility.outputs.sha256)
```

## Чтение результатов

- `transitions.json` хранит страницы, UUID, книги, объекты и ребра. `conditions.json` хранит определения и читателей/писателей. `coverage-by-transition` связывает каждое ребро с assertions, наблюдениями и ограничениями. `route-checkpoints.json` содержит реальные определения всех шагов после загрузки фрагментов.
- `state-classes.json` хранит наблюдаемые снимки представления, предыдущие UUID в журнале и отдельные assertions. Специфичный для движка фон, выбор и инвентарь не нормализуются в общий класс. Путь-предшественник здесь является проекцией видимых страниц, а `bounded-search.json` содержит синтетическую цепочку кандидатов по модели.
- `sources.json` хранит provenance и точные URL для части или файла. `row` указывает `index` в JSONL SDL либо `seq` в TSV INSTEAD. Разные опубликованные случаи не объединяются в paired. Порядок и хеш частей проверяет анализатор при открытии архива.
- Метрики корректировки и четыре возврата описаны в `REVIEW_REPORT.md`. `choice-coverage.json` перечисляет множества рёбер, а `metric-reconciliation.json` содержит сравнение с опубликованными результатами и выдержку из первичных трасс. При необходимости команды фактической проверки доступны в `logs/`.
- Большие JSON и TSV опубликованы частями. Реальные пути и SHA-256 находятся в [индексе частей](../SPLIT_FILES.json). `reproducibility.outputs.sha256` относится к несегментированным результатам. `SHA256SUMS.txt` покрывает опубликованные файлы и части за вычетом самого манифеста.

Файлы `entry.sh`, `audit-run.sh`, `verify-analysis.sh` и `final-repeat.sh` сохраняют фактически использованные команды с путями исследовательского каталога. Для переносимого запуска используйте пример выше.

Проверка опубликованных Git-объектов из evidence checkout выполняется `python3 -B analysis/evidence-bytes.py verify /path/to/separately-fetched.git <evidence-commit> analysis/required.txt`. Для ручного чтения несегментированного файла можно объединить перечисленные в `parts` файлы в указанном порядке и сравнить `bytes` и `sha256`. [Перечень обязательных путей](required.txt)
