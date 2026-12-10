# Восстановление кандидата issue #28

Репозиторий — Antokolos/NLBNavigator. База — `6320d47c3ba55ffb7250af7ae80efd2c15a99871`.
Кандидат — `1bb09eae84159944b37fc343814ee5ba89fe36a9`. Дерево — `9e4f903b4a4490a9a6ec48f62a92cdf1837ca217`.
Корень evidence-пакета — корень отдельной ветки `evidence/issue-28-wolves-entry-1bb09ea`.

В изолированном checkout выполните следующие команды. `patch` — абсолютный путь к файлу из evidence-пакета.

```bash
set -eu
patch=/absolute/path/to/wolves-entry.patch
printf '%s  %s\n' '6118240a0e67d61c8923c9795e9b1b9c88cc504e03e9f77847252845be8c8c61' "$patch" | sha256sum -c -
git init repo
git -C repo fetch --no-tags --depth=1 https://github.com/Antokolos/NLBNavigator.git 6320d47c3ba55ffb7250af7ae80efd2c15a99871
git -C repo -c core.autocrlf=false checkout --detach FETCH_HEAD
test "$(git -C repo rev-parse HEAD)" = 6320d47c3ba55ffb7250af7ae80efd2c15a99871
GIT_COMMITTER_DATE='2026-12-11T00:28:18+06:00' \
git -C repo -c core.hooksPath=/dev/null -c core.autocrlf=false -c commit.gpgSign=false \
  -c user.name='NLB Developer' -c user.email='nlb-developer@users.noreply.github.com' \
  am "$patch"
test "$(git -C repo rev-parse HEAD)" = 1bb09eae84159944b37fc343814ee5ba89fe36a9
test "$(git -C repo rev-parse 'HEAD^')" = 6320d47c3ba55ffb7250af7ae80efd2c15a99871
test "$(git -C repo rev-parse 'HEAD^{tree}')" = 9e4f903b4a4490a9a6ec48f62a92cdf1837ca217
```

Имя, адрес и дата автора берутся из патча. Автор — NLB Developer
<nlb-developer@users.noreply.github.com>, дата — `2026-12-11T00:26:57+06:00`.
Коммитер — NLB Developer <nlb-developer@users.noreply.github.com>, дата —
`2026-12-11T00:28:18+06:00`. Локальное применение патча с этими параметрами дало
точные SHA коммита, родителя и дерева с exit 0.

Для проверки имеющихся трасс из полного распакованного пакета запустите
`python3 repro/verify.py .`. [Отчёт Разработчика](REVIEW_REPORT.md) описывает
запуски, исходные отказы, непроверенные случаи и ограничения. [Handoff](HANDOFF.md)
передаёт условия независимой приёмки. [Метаданные](metadata.json) фиксируют
версии, SHA архива и игровые pins.

Исходный архив сохранён отдельно. Все его текстовые файлы, за исключением
исходного манифеста, перенесены побайтно. Веточный `SHA256SUMS.txt` охватывает
также новые файлы метаданных и восстановления.
