# Статическая проверка Draft PR #81

Проверенный HEAD `1159bade80646125925e2239c3715ecf87a4b0e5`. Между ним и
`a6128e52a4007340db7a436b0c31fc5e9de2a49e` изменён только
`tests/differential/test_instead_x11.py`.
Обычные проверки X11 доступны без сторонних Python-пакетов.
Три теста, требующие реального декодирования PNG, прошли в среде с Pillow.

| Режим | Запущено | Успешно | Пропущено | Ошибок | Код |
| --- | ---: | ---: | ---: | ---: | ---: |
| Python с Pillow | 214 | 196 | 18 (Windows) | 0 | 0 |
| Python `-S` | 214 | 193 | 21 (18 Windows и 3 PNG) | 0 | 0 |
| CTest | 19 | 19 | 0 | 0 | 0 |

Первичные доказательства

- [Вывод Python с Pillow](runs/full/stderr.log) и [код завершения](runs/full/process.json).
- [Вывод Python без site-packages](runs/without-pillow/stderr.log) и [код завершения](runs/without-pillow/process.json).
- [Первичные результаты CTest](extra/ctest-ci-fix-stdout.log) и [код завершения](extra/ctest-ci-fix-process.json).
- [Diff единственного изменённого файла](extra/ci81-static-fix.patch).
