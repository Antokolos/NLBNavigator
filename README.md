# Проверка архивного участка

`extract.py` принимает каталог Git принятой матрицы, каталог Git архива PR84, checkout книги Wolfman, checkout экспорта INSTEAD, checkout NLBNavigator с базой и каталог результата. Commit SHA заданы в скрипте. Достаточно доступа к объектам указанных архивов. Повторного запуска движков нет.

```bash
python3 -B extract.py "$matrix_git" "$pr84_git" "$wolfman_git" "$export_git" "$nlbnavigator_git" verified
(cd verified && sha256sum -- *)
```

Сравните пять сгенерированных файлов с одноимёнными файлами пакета. В `integrity.json` есть порядок частей, размеры и SHA‑256 каждого использованного Git blob, целых журналов и архивных манифестов. В `observations.json` есть номера строк в опубликованных blob. `instead-excerpt.tsv` включает заголовок исходного TSV и непрерывный участок seq 346–356. `sdl-excerpt.jsonl` включает index 122–125. Вырезки сохраняют исходные байты, включая переводы строк.
