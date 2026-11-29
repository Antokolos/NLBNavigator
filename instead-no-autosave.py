#!/usr/bin/env python3
"""Отключает автосохранение в пустом профиле контрольного маршрута D1."""
import os
import sys

from execute import INSTEAD, ROOT, canonical

args = sys.argv[1:]
profile = canonical(args[args.index("-appdata") + 1])
relative = profile.relative_to(ROOT)
assert relative.parts in (("runs", "baseline", "instead", "instead-appdata"),
                          ("retry", "baseline", "instead", "instead-appdata"))
assert not any(profile.iterdir())
with (profile / "insteadrc").open("x") as config:
    config.write("autosave = 0\n")
os.execv(INSTEAD, [str(INSTEAD), *args])
