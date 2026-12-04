"""Проверки путей, рецепта, архивов и входов Linux-профиля."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tarfile

WORKSPACE = Path("/workspace")
SCRIPTS = Path(__file__).resolve().parent
CATALOG = "tests/differential/catalog.json"
SUPERVISOR = "tests/differential/save_load_process.py"
X11_HELPER = "tests/differential/instead_x11.py"
RECIPE_MODULES = (SUPERVISOR, X11_HELPER)
RECIPE_CONTENT_PATHS = ("tools/cloud", *RECIPE_MODULES)
RECIPE_PATHS = (*RECIPE_CONTENT_PATHS, CATALOG)


def run(command, **kwargs):
    return subprocess.run(list(map(str, command)), check=True, **kwargs)


def output(command):
    return run(command, stdout=subprocess.PIPE, text=True).stdout.strip()


def digest(path, algorithm="sha256"):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, algorithm).hexdigest()


def mount_id(path):
    return output(["findmnt", "-n", "-o", "ID", "--target", path])


def safe_path(value, *, absent=False):
    path = Path(value)
    if (not path.is_relative_to(WORKSPACE) or path == WORKSPACE or str(path) != str(value)
            or ".." in path.parts or not re.fullmatch(r"/workspace/[A-Za-z0-9._/-]+", str(path))):
        raise ValueError("Нужен канонический путь внутри /workspace")
    if absent and (path.exists() or path.is_symlink()):
        raise ValueError("Путь уже занят")
    leaf = path.parent if absent else path
    if leaf.resolve(strict=True) != leaf or mount_id(leaf) != mount_id(WORKSPACE):
        raise ValueError("Ссылка или неожиданное монтирование в пути")
    for directory in (leaf, *leaf.parents):
        if directory == WORKSPACE:
            break
        status = directory.stat()
        if status.st_uid != os.getuid() or status.st_mode & 0o022:
            raise ValueError("Неожиданный владелец или права записи")
    return path


def check_separation(*paths):
    for index, first in enumerate(paths):
        for second in paths[index + 1:]:
            if first.is_relative_to(second) or second.is_relative_to(first):
                raise ValueError("Префикс, checkout и каталог запусков должны быть раздельными")


def jobs():
    available = len(os.sched_getaffinity(0))
    # Учитываем лимит контейнера и родителей cgroup v2.
    hierarchy = Path("/sys/fs/cgroup")
    row = next((line for line in Path("/proc/self/cgroup").read_text().splitlines()
                if line.startswith("0::")), "0::/")
    path = hierarchy / row[3:].lstrip("/")
    if not path.resolve().is_relative_to(hierarchy):
        path = hierarchy
    while path.is_relative_to(hierarchy):
        limit = path / "cpu.max"
        if limit.is_file():
            quota, period = limit.read_text().split()
            if quota != "max":
                available = min(available, max(1, int(quota) // int(period)))
        path = path.parent
    override = os.environ.get("NLB_JOBS")
    if override is not None:
        if not re.fullmatch(r"[1-9][0-9]*", override) or int(override) > available:
            raise ValueError(f"NLB_JOBS должен быть числом от 1 до {available}")
        return int(override)
    return available


def git(repo, *args):
    return output(["git", "--no-optional-locks", "-C", repo, *args])


def lock():
    return dict(line.split("=", 1) for line in (SCRIPTS / "dependencies.lock").read_text().splitlines()
                if line and not line.startswith("#"))


def recipe(repo, ref, profile):
    safe_path(repo)
    if not re.fullmatch(r"[a-f0-9]{40}", ref) or git(repo, "rev-parse", "--show-toplevel") != str(repo):
        raise ValueError("Нужны проверенный полный SHA рецепта и корень checkout")
    if SCRIPTS != repo / "tools/cloud" or git(repo, "rev-parse", f"{ref}^{{commit}}") != ref:
        raise ValueError("Проверенная ревизия рецепта недоступна в этом checkout")
    status = git(repo, "status", "--porcelain", "--untracked-files=all", "--", *RECIPE_PATHS)
    if status:
        raise ValueError("Рабочие файлы рецепта или его входы изменены")
    run(["git", "--no-optional-locks", "-C", repo, "diff", "--quiet", ref, "HEAD", "--",
         *RECIPE_CONTENT_PATHS])
    loader = importlib.util.spec_from_file_location("wolfman_pins", SCRIPTS / "wolfman-pins.py")
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)
    pins = module.pins(git(repo, "show", f"{ref}:{CATALOG}"))
    if module.pins((repo / CATALOG).read_text()) != pins:
        raise ValueError("Пины текущего каталога расходятся с проверенной ревизией")
    files = {str(path.relative_to(repo)): digest(path)
             for path in sorted(SCRIPTS.iterdir())
             if path.is_file() and path.suffix in {".py", ".sh", ".lock", ".c"}}
    files.update({path: digest(repo / path) for path in RECIPE_MODULES})
    marker = {"schema": 1, "profile": profile, "pins": pins, "recipe_files": files,
              "base": {"os_release": digest("/etc/os-release"),
                       "dpkg_status": digest("/var/lib/dpkg/status"),
                       "glibc": os.confstr("CS_GNU_LIBC_VERSION"), "arch": os.uname().machine}}
    marker["key"] = hashlib.sha256(json.dumps(marker, sort_keys=True).encode()).hexdigest()
    return marker


def verify_prefix(repo, prefix, run_root, *checkouts, preparing=False):
    # Сначала отвергаем пересечение корней, в том числе с дополнительным checkout NLB.
    roots = [safe_path(path) for path in (repo, prefix, run_root, *checkouts)]
    if not all(path.is_dir() for path in roots):
        raise ValueError("Для префикса, checkout и запусков нужны каталоги")
    check_separation(*roots)
    repo, prefix, *_ = roots
    if not safe_path(prefix / "debian/usr").is_dir():
        raise ValueError("Отсутствует локальное дерево Debian")

    copies = ("activate.sh", "dependencies.lock", "common.py")
    metadata = ("profile", "recipe-ref", "manifest.json")
    markers = metadata if preparing else (*metadata, "ready.json")
    for name in (*copies, *markers):
        if not safe_path(prefix / name).is_file():
            raise ValueError(f"Нужен обычный файл префикса: {name}")
    for name in copies:
        if (prefix / name).read_bytes() != (SCRIPTS / name).read_bytes():
            raise ValueError(f"Установленная копия {name} расходится с проверяемым рецептом")

    profile = (prefix / "profile").read_text().strip()
    installed_ref = (prefix / "recipe-ref").read_text().strip()
    if profile not in ("developer", "tester") or not re.fullmatch(r"[a-f0-9]{40}", installed_ref):
        raise ValueError("Некорректный профиль или SHA в префиксе")
    expected = recipe(repo, os.environ.get("NLB_CLOUD_RECIPE_REF") or installed_ref, profile)
    if json.loads((prefix / "manifest.json").read_text()) != expected:
        raise ValueError("Манифест не соответствует проверенному рецепту; используйте новый префикс")
    if not preparing and json.loads((prefix / "ready.json").read_text()) != expected:
        raise ValueError("Маркер готовности не соответствует проверенному рецепту")


def validate_tar_member(member, root):
    path = PurePosixPath(member.name)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(f"Путь архива вне корня: {member.name}")
    if not (member.isfile() or member.isdir() or member.issym()):
        raise ValueError(f"Недопустимый тип записи архива: {member.name}")
    if member.issym() and PurePosixPath(member.linkname).is_absolute():
        raise ValueError(f"Абсолютная ссылка в архиве: {member.name}")
    tarfile.data_filter(member, root)


def unpack(archive, stage):
    safe_path(stage)
    if any(stage.iterdir()):
        raise ValueError("Каталог распаковки должен быть пуст")
    with tarfile.open(archive) as package:
        members = package.getmembers()
        for member in members:
            validate_tar_member(member, stage)
        tops = {PurePosixPath(member.name).parts[0] for member in members}
        if len(tops) != 1:
            raise ValueError("Ожидался единственный каталог архива")
        package.extractall(stage, members=members, filter="data")
    top = stage / tops.pop()
    if not top.is_dir() or top.is_symlink():
        raise ValueError("Корень архива должен быть обычным каталогом")
    print(top)


def extract_debs(root, packages):
    safe_path(root)
    if any(root.iterdir()):
        raise ValueError("Sysroot должен быть пуст")
    for archive in packages:
        with subprocess.Popen(["dpkg-deb", "--fsys-tarfile", archive], stdout=subprocess.PIPE) as reader:
            links = set()
            parents = set()
            try:
                with tarfile.open(fileobj=reader.stdout, mode="r|") as package:
                    for member in package:
                        validate_tar_member(member, root)
                        path = PurePosixPath(member.name)
                        if member.issym():
                            links.add(path)
                        parents.update(path.parents)
                        if any((root / item).is_symlink() for item in path.parents):
                            raise ValueError("Пакет пишет через ссылку предыдущего пакета")
                if reader.wait() != 0 or links & parents:
                    raise ValueError("Недопустимая структура пакета Debian")
            except BaseException:
                if reader.poll() is None:
                    reader.terminate()
                raise
        run(["dpkg-deb", "-x", archive, root])
        print(output(["dpkg-deb", "--show", "--showformat=${Package}\\t${Version}\\t${Architecture}\\n",
                      archive]))


def pinned_git(repo, *args, capture=False):
    env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null",
               GIT_TERMINAL_PROMPT="0", GIT_LFS_SKIP_SMUDGE="1")
    cmd = ["git", "--no-optional-locks", "-c", "core.hooksPath=/dev/null",
           "-c", "protocol.allow=never", "-c", "protocol.https.allow=always", "-C", repo, *args]
    result = run(cmd, env=env, text=True, stdout=subprocess.PIPE if capture else None)
    return result.stdout.strip() if capture else None


def verify_data(root, marker):
    for key, pin in marker["pins"].items():
        checkout = safe_path(root / key)
        if (not (checkout / ".git").is_dir() or (checkout / ".git").is_symlink()
                or pinned_git(checkout, "rev-parse", "HEAD", capture=True) != pin["commit"]
                or pinned_git(checkout, "status", "--porcelain", capture=True)
                or any(line.startswith(("-", "+", "U")) for line in
                       pinned_git(checkout, "submodule", "status", "--recursive", capture=True).splitlines())):
            raise ValueError(f"Неверная ревизия, подмодули или изменения: {key}")
        print(f"{key} {pin['commit']}")
    for name in ("wolfman/images/title.png", "wolfman/images/1.png",
                 "instead-am_i_a_monster_vn/main.lua", "instead-am_i_a_monster_vn/luapassing.lua",
                 "instead/themes/default/theme.ini"):
        file = safe_path(root / name)
        if not file.is_file() or not file.stat().st_size:
            raise ValueError(f"Отсутствует ресурс {name}")
    for name in ("instead-am_i_a_monster_vn/images", "instead-am_i_a_monster_vn/themes/default"):
        if not safe_path(root / name).is_dir():
            raise ValueError(f"Отсутствует каталог {name}")


def fetch_data(root, marker):
    safe_path(root, absent=True).mkdir(mode=0o700)
    for key, pin in marker["pins"].items():
        checkout = safe_path(root / key, absent=True)
        checkout.mkdir(mode=0o700)
        pinned_git(checkout, "init", "-q")
        pinned_git(checkout, "remote", "add", "origin", f"https://github.com/{pin['repository']}.git")
        if key == "instead":
            pinned_git(checkout, "sparse-checkout", "set", "--cone", "themes/default")
        pinned_git(checkout, "fetch", "-q", "--depth", "1", "origin", pin["commit"])
        pinned_git(checkout, "checkout", "-q", "--detach", "FETCH_HEAD")
        pinned_git(checkout, "submodule", "update", "--init", "--recursive")
    verify_data(root, marker)


def fetch_nlb_books(root, book_list):
    rows = []
    for line in book_list.read_text().splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        name, url, ref, *_ = line.split()
        if (not re.fullmatch(r"[A-Za-z0-9_-]+", name)
                or not re.fullmatch(r"https://github\.com/nlbproject/[A-Za-z0-9_-]+(?:\.git)?", url)
                or not re.fullmatch(r"[a-f0-9]{7,40}", ref)
                or any(name == row[0] for row in rows)):
            raise ValueError("Неожиданная запись списка книг NLB")
        rows.append((name, url, ref))
    if not rows:
        raise ValueError("Пустой список книг NLB")
    safe_path(root, absent=True).mkdir(mode=0o700)
    for name, url, ref in rows:
        checkout = safe_path(root / name, absent=True)
        pinned_git(root, "clone", "-q", "--filter=blob:none", "--no-checkout", url, checkout)
        commit = pinned_git(checkout, "rev-parse", "--verify", f"{ref}^{{commit}}", capture=True)
        if not re.fullmatch(r"[a-f0-9]{40}", commit) or not commit.startswith(ref):
            raise ValueError(f"Не совпал пин книги NLB {name}")
        pinned_git(checkout, "checkout", "-q", "--detach", commit)
        pinned_git(checkout, "submodule", "update", "--init", "--recursive", "--depth", "1")
        modules = pinned_git(checkout, "submodule", "status", "--recursive", capture=True)
        if (any(line.startswith(("-", "+", "U")) for line in modules.splitlines())
                or pinned_git(checkout, "status", "--porcelain", capture=True)):
            raise ValueError(f"Неверные подмодули или изменения: {name}")
        print(f"{name}\t{commit}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("path", "absent", "separate", "jobs", "recipe", "unpack",
                                           "ready-prefix", "staged-prefix",
                                           "debs", "fetch-data", "verify-data", "fetch-nlb-books"))
    parser.add_argument("args", nargs="*")
    cli = parser.parse_args()
    args = cli.args
    if cli.action in ("path", "absent"):
        safe_path(args[0], absent=cli.action == "absent")
    elif cli.action == "separate":
        check_separation(*map(Path, args))
    elif cli.action == "jobs":
        print(jobs())
    elif cli.action == "recipe":
        print(json.dumps(recipe(Path(args[0]), args[1], args[2]), sort_keys=True, indent=2))
    elif cli.action in ("ready-prefix", "staged-prefix"):
        verify_prefix(*args, preparing=cli.action == "staged-prefix")
    elif cli.action == "unpack":
        unpack(Path(args[0]), Path(args[1]))
    elif cli.action == "debs":
        extract_debs(Path(args[0]), args[1:])
    elif cli.action == "fetch-nlb-books":
        fetch_nlb_books(Path(args[0]), Path(args[1]))
    else:
        marker = json.loads(Path(args[1]).read_text())
        action = fetch_data if cli.action == "fetch-data" else verify_data
        action(Path(args[0]), marker)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError, tarfile.TarError) as error:
        sys.exit(f"ОШИБКА среды: {error}")
