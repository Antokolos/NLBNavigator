"""Сопоставить новый профиль и сборку с точным HEAD и фактическим образом Tester."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

root=Path(__file__).resolve().parent.parent
prefix=root/"prefix"
repo=root/"checkout"
head="7908b0f0385e53e65a0256e815a8d31eff2b3d07"
helper="tests/differential/instead_x11.py"
helper_sha="ed5fbb9805f4432e41a4ea1b917bddc55e6c394f44349a421483c9411c2f0a67"
pins={"wolfman":"888b4b7a7a564693274f53341728ee9f3b4c2879",
      "instead-am_i_a_monster_vn":"0db8d2c611faa596987baaf041763ef6c9282484",
      "instead":"1a07e0ffc0a1e8402b9d47a104d88d3f33204a7e"}

def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()

def git(folder,*args):
    return subprocess.check_output(["git","--no-optional-locks","-C",str(folder),*args])

def clean(folder,rev):
    return git(folder,"rev-parse","HEAD").decode().strip()==rev and not git(folder,"status","--porcelain","--untracked-files=all")

def literal(path):
    assert path.resolve(strict=True)==path and path.is_file()
    return path.read_bytes()

assert prefix.resolve(strict=True)==prefix and clean(repo,head)
raw=literal(prefix/"ready.json")
assert raw==literal(prefix/"manifest.json")
marker=json.loads(raw)
assert marker["schema"]==1 and marker["profile"]=="tester"
assert (prefix/"profile").read_text().strip()=="tester" and (prefix/"recipe-ref").read_text().strip()==head
files=marker["recipe_files"]
assert files[helper]==helper_sha
expected={f"tools/cloud/{path.name}" for path in (repo/"tools/cloud").iterdir()
          if path.is_file() and path.suffix in {".py",".sh",".lock",".c"}}
expected.update({"tests/differential/save_load_process.py",helper})
assert set(files)==expected
for path,value in files.items():
    assert hashlib.sha256(git(repo,"show",f"{head}:{path}")).hexdigest()==sha(repo/path)==value,path
assert marker["base"]==dict(os_release=sha(Path("/etc/os-release")),dpkg_status=sha(Path("/var/lib/dpkg/status")),
                            glibc=os.confstr("CS_GNU_LIBC_VERSION"),arch=os.uname().machine)
key=hashlib.sha256(json.dumps({k:v for k,v in marker.items() if k!="key"},sort_keys=True).encode()).hexdigest()
assert marker["key"]==key
old=Path("/workspace/scratch/pr82-tester-acceptance.mnkvHIO0/prefix-tester")
assert key!=json.loads((old/"ready.json").read_bytes())["key"]
assert {n:v["commit"] for n,v in marker["pins"].items()}==pins
for name,rev in pins.items():
    folder=prefix/"test-data"/name
    assert clean(folder,rev)
    assert all(not line.startswith(("-","+","U")) for line in git(folder,"submodule","status","--recursive").decode().splitlines())
for name in ("activate.sh","dependencies.lock","common.py"):
    assert sha(prefix/name)==files[f"tools/cloud/{name}"]
for name in ("jdk","maven","java"):
    assert not (prefix/name).exists() and not (prefix/name).is_symlink()
tools={name:shutil.which(name) for name in ("java","javac","mvn")}
assert all(path is None or not Path(path).resolve().is_relative_to(prefix) for path in tools.values())
assert os.environ["NLB_ENV"]==str(prefix) and "JAVA_HOME" not in os.environ and "MAVEN_HOME" not in os.environ
result=dict(head=head,key=key,ready_manifest_sha256=hashlib.sha256(raw).hexdigest(),
            pins=pins,recipe_files=files,base=marker["base"],java_layer=False,external_java_tools=tools)
if len(sys.argv)>1:
    build=Path(sys.argv[1])
    assert build.resolve(strict=True)==build and build.is_relative_to(root/"runs")
    manifest=json.loads(literal(build/"build-manifest.json"))
    hashes={}
    for name in ("nlb_main","nlb_sdl","nlb_save_portion_test"):
        f=build/name
        assert f.is_file() and not f.is_symlink() and os.access(f,os.X_OK)
        hashes[name]=sha(f)
    assert manifest==dict(head=head,repo=str(repo),environment=key,player_sha256=hashes["nlb_sdl"])
    result.update(build_manifest=manifest,binary_sha256=hashes)
print(json.dumps(result,ensure_ascii=False,indent=2))
