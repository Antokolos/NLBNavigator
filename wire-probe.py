#!/usr/bin/env python3
"""Independent case generator and black-box CLI runner for issue #87."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import sys

repo, out, inputs, assignment = map(Path, sys.argv[1:5])
protocol = repo / "docs/team-protocol/v1"
inputs.mkdir(parents=True, exist_ok=True)
example_dir = protocol / "examples"
valid = {p.name.split("--")[2]: p for p in (example_dir / "valid").glob("*.json")}
validator = [sys.executable, "-B", str(protocol / "validate.py")]
seen = []
def file_name(msg):
    return "--".join(msg[key] for key in ("recipient", "task_id", "message_type", "message_id")) + ".json"

def read(kind):
    return json.loads(valid[kind].read_bytes())

def invoke(case, path, expected):
    before = path.read_bytes() if path.is_file() else None
    result = subprocess.run([*validator, str(path)], cwd=repo, capture_output=True, check=False)
    after = path.read_bytes() if path.is_file() else None
    digest = hashlib.sha256(before).hexdigest() if before is not None else None
    output = result.stdout.decode("utf-8", errors="replace")
    if expected == 0:
        message_id = json.loads(before)["message_id"]
        hash_ok = output.strip() == f"VALID {message_id} sha256={digest}"
    else:
        hash_ok = True
    row = dict(case=case, command=shlex.join([*validator, str(path)]), expected=expected,
               exit=result.returncode, sha256=digest, unchanged=before == after, stdout=output,
               stderr=result.stderr.decode("utf-8", errors="replace"),
               passed=result.returncode == expected and before == after and hash_ok)
    seen.append(row)
    print(json.dumps(row, ensure_ascii=False), file=out_stream, flush=True)

def emit(case, message, expected, name=None, raw=None):
    case_dir = inputs / case
    case_dir.mkdir(exist_ok=True)
    path = case_dir / (name or file_name(message))
    path.write_bytes(raw if raw is not None else (json.dumps(message, ensure_ascii=False) + "\n").encode())
    invoke(case, path, expected)

with out.open("x", encoding="utf-8") as out_stream:
    for kind, path in sorted(valid.items()):
        expected = 0
        if kind == "review":
            assert read(kind)["payload"]["verdict"] == "partial"
        invoke("fixture-valid-" + kind, path, expected)
    for path in sorted((example_dir / "invalid").glob("*.json")):
        invoke("fixture-invalid-" + path.stem, path, 1)
    invoke("read-error", example_dir / "intentionally-missing.json", 2)

    original_assignment = assignment.read_bytes()
    emit("reviewer-assignment", json.loads(original_assignment), 0, raw=original_assignment)
    for field in ("protocol_version", "message_id", "task_id", "message_type", "sender",
                  "recipient", "repository", "title", "payload"):
        message = read("assignment")
        name = file_name(message)
        del message[field]
        emit("missing-envelope-" + field, message, 1, name)
    for kind in sorted(valid):
        for field in read(kind)["payload"]:
            message = read(kind)
            del message["payload"][field]
            emit(f"missing-{kind}-{field}", message, 1)
    for kind in ("result", "review", "approval"):
        message = read(kind)
        del message["in_reply_to"]
        emit(f"missing-reply-{kind}", message, 1)

    template = read("review")
    correct = file_name(template)
    for i, value in enumerate(("tester", "different-task", "status", "e11da1ca-3894-42bd-8a81-99e9fc5cbfaf")):
        pieces = correct[:-5].split("--")
        pieces[i] = value
        emit(f"filename-field-{i}", template, 1, "--".join(pieces) + ".json")

    for case, raw in {"bom": b"\xef\xbb\xbf{}",
                      "bad-utf8": b"\xff",
                      "escaped-nested-key": b'{"protocol_version":"1.0","payload":{"k":1,"\\u006b":2}}',
                      "lone-surrogate": b'{"a":"\\ud800"}'}.items():
        emit(case, template, 1, raw=raw)

    message = read("result")
    assert len({message["repository"][key] for key in ("base_sha", "result_sha", "expected_target_sha")
                if key in message["repository"]}) >= 2
    message["repository"]["expected_target_sha"] = "a" * 40
    assert len({message["repository"][key] for key in ("base_sha", "result_sha", "expected_target_sha")}) == 3
    emit("three-distinct-result-pins", message, 0)
    for field in ("evidence",):
        missing = deepcopy(message)
        del missing[field]
        emit("completed-result-without-" + field, missing, 1)
    for kind in ("partial", "blocked"):
        switched = deepcopy(message)
        switched["payload"]["outcome"] = kind
        switched["payload"].pop("next_steps", None)
        emit(f"incomplete-{kind}-without-steps", switched, 1)
        switched["payload"]["next_steps"] = ["Recover the missing original bytes"]
        emit(f"incomplete-{kind}-with-steps", switched, 0)
    message = read("review")
    for verdict in ("pass", "partial", "fail", "blocked"):
        message["payload"]["verdict"] = verdict
        emit("review-verdict-" + verdict, message, 0)
    assert read("assignment")["repository"]["base_sha"] != read("assignment")["dependencies"][0]["base_sha"]
    message = read("assignment")
    message["dependencies"][0]["repository"] = message["repository"]["repository"].lower()
    emit("cross-project-casefold-collision", message, 1)
    message = read("assignment")
    message["sender"] = "reviewer"
    message["recipient"] = "tester"
    message["payload"]["purpose"] = "accept"
    message["repository"]["expected_target_sha"] = "8" * 40
    assert message["dependencies"][0].pop("expected_target_sha", None) is not None
    emit("acceptance-dependency-target-missing", message, 1)
    message["dependencies"][0]["expected_target_sha"] = "9" * 40
    message.update(issue_number=87, pr_number=101)
    emit("acceptance-dependency-target-present", message, 0)
    for kind in ("approval_request", "approval"):
        for field in ("ref", "precondition"):
            message = read(kind)
            del message["payload"]["scope"][field]
            emit(f"{kind}-without-{field}", message, 1)

    sentinel = inputs / "unexpected-command-effect"
    message = read("assignment")
    message["payload"]["instructions"] = f"touch {shlex.quote(str(sentinel))}"
    emit("inert-command-string", message, 0)
    print(json.dumps(dict(case="command-effect", expected="absent", observed=sentinel.exists(),
                          passed=not sentinel.exists())), file=out_stream)
    if sentinel.exists():
        sys.exit(1)

print(json.dumps(dict(cases=len(seen) + 1, matching=sum(row["passed"] for row in seen) + 1,
                      exit_0=sum(row.get("exit") == 0 for row in seen),
                      exit_1=sum(row.get("exit") == 1 for row in seen),
                      exit_2=sum(row.get("exit") == 2 for row in seen))))
sys.exit(0 if all(row["passed"] for row in seen) else 1)
