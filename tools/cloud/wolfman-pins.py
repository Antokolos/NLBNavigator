"""Три обязательных источника Wolfman из каталога проверенного ref."""
import json
import re
import sys


def pins(text):
    catalog = json.loads(text)
    book, = (book for book in catalog["books"] if book["id"] == "wolfman")
    result = {}
    for key, entry, repository in (
        ("wolfman", book["nlb"], "nlbproject/wolfman"),
        ("instead-am_i_a_monster_vn", book["instead"], "nlbproject/instead-am_i_a_monster_vn"),
        ("instead", catalog["base_theme"], "instead-hub/instead"),
    ):
        commit = entry["reference_commit"]
        if entry["repository"] != repository or not re.fullmatch(r"[a-f0-9]{40}", commit):
            raise ValueError(f"Некорректный источник {key}")
        result[key] = {"repository": repository, "commit": commit}
    return result


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as stream:
        print(json.dumps(pins(stream.read()), ensure_ascii=False, indent=2))
