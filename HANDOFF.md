# Передача доказательств входной приёмки

Ревьюер принял предварительный PASS профиля Developer. Проверены NLBNavigator `d0a4b7cd843dc073f4944eca404cb9cf58390f24` и NLB `c81a500a96c0389486ac9abe301297d44c676975`. Пакет подготовлен для отдельной ветки `evidence/pr-82-codex-entry-developer-d0a4b7c`. Продолжение только по поручению Владельца.

Для сверки возьми SHA указанной ветки через GitHub API и прочитай по нему [REVIEW_REPORT.md](REVIEW_REPORT.md), [metadata.json](metadata.json) и [SHA256SUMS.txt](SHA256SUMS.txt). Ключевые первичные данные есть в [отчёте сравнения smoke](smoke/comparison-report.json), [TSV INSTEAD](smoke/instead/instead-state.tsv), [JSONL SDL](smoke/nlbnavigator/state-log.jsonl) и [журнале Maven](maven/maven.log). Сопоставь рабочие refs с [предпубликационным снимком](environment/publication-refs-before.tsv). Регламент публикации и хранения доказательств — [AGENTS.md на проверенном SHA](https://github.com/Antokolos/NLBNavigator/blob/d0a4b7cd843dc073f4944eca404cb9cf58390f24/AGENTS.md).

Подтверждённая опубликованная версия — `cecfgver_6b141e040d3c819688da6c450ae4766d`. Поля Install script и Start skill опубликованной версии и журнал автоматического Setup недоступны. Мотив выбора merge-коммита для recipe-ref не установлен, соответствие Git-деревьев проверено. Объём runtime smoke ограничен одним маршрутом `wolfman-opening`.
