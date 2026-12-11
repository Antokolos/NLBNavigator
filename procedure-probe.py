"""Independent receiver simulation using real Git refs in disposable local stores."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from uuid import UUID

REF = "refs/heads/evidence/fixture"
CANDIDATE = "refs/heads/candidate"
ZERO = "0" * 40

def encode(data):
    return (json.dumps(data, sort_keys=True, ensure_ascii=False) + "\n").encode()

def hash_bytes(data):
    return sha256(data).hexdigest()

def persist(path, data):
    staging = path.with_suffix(".pending")
    with staging.open("xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(staging, path)
    descriptor = os.open(str(path.parent), os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)

def git(root, *args, data=None):
    return subprocess.run(["git", "-C", str(root / "store.git"), *args],
                          input=data, capture_output=True, check=False)

def checked(root, *args, data=None):
    output = git(root, *args, data=data)
    assert output.returncode == 0, (args, output)
    return output.stdout.decode().strip()

def observe(root, ref=REF):
    exists = git(root, "show-ref", "--exists", ref)
    if exists.returncode == 2:
        return {"state": "absent", "git_exit": 2}
    if exists.returncode == 0:
        read = git(root, "show-ref", "--hash", "--verify", ref)
        if read.returncode == 0:
            return {"state": "present", "sha": read.stdout.decode().strip(), "git_exit": 0}
        exists = read
    return {"state": "indeterminate", "git_exit": exists.returncode, "error": exists.stderr.decode()}

def answer(result, **details):
    print(json.dumps({"result": result, **details}, ensure_ascii=False), flush=True)

def worker(protocol, root, action, channel, expected_hash, fault, *paths):
    sys.path.insert(0, str(protocol))
    from validate import InvalidMessage, load_validator, parse_message

    context = json.loads((root / "trusted-context.json").read_bytes())
    role = context["role"]
    if channel == "mixed-forward":
        return answer("context-only", initialized_role=role)
    validator = load_validator()
    raws = [Path(path).read_bytes() for path in paths]
    messages = []
    for raw in raws:
        try:
            message = parse_message(raw, validator)
        except InvalidMessage:
            return answer("invalid")
        if message["recipient"] != role:
            return answer("wrong-recipient", initialized_role=role)
        if context["channels"].get(channel) != message["sender"]:
            return answer("untrusted-provenance")
        pin = message["repository"]
        if message["message_type"] in ("assignment", "result"):
            observed = observe(root, CANDIDATE)
            if (pin["base_sha"] != context["base"] or pin["expected_target_sha"] != context["target"]
                    or observed.get("sha") != context["target"]
                    or (message["message_type"] == "result" and pin["result_sha"] != context["target"])):
                return answer("stale-target", assigned=context["target"], reported=pin,
                              assigned_base=context["base"], observed=observed)
        if message["message_type"] == "approval":
            request = context["request"]
            if (message["in_reply_to"] != request["message_id"] or message["task_id"] != request["task_id"]
                    or pin != request["repository"] or message.get("dependencies") != request.get("dependencies")
                    or message["payload"]["decision"] != "granted"
                    or message["payload"]["scope"] != request["payload"]["scope"]):
                return answer("approval-scope-mismatch")
        messages.append(message)
    if len({encode(message["payload"]["scope"]) for message in messages}) > 1:
        return answer("conflict-halt", ids=[msg["message_id"] for msg in messages])
    message = messages[0]
    if action == "classify":
        return answer("eligible", initialized_role=role)
    if action == "assignment":
        persist(root / "task.json", encode({"message_id": message["message_id"], "hash": hash_bytes(raws[0])}))
        return answer("task-recorded", initialized_role=role)
    scope = message["payload"]["scope"]
    journal = root / "receipt.json"
    identity = dict(message_id=message["message_id"], raw_sha256=hash_bytes(raws[0]),
                    role=role, task_id=message["task_id"], pin=message["repository"],
                    verified_channel=channel, scope=scope, initialized_from="trusted-context.json")
    pre = observe(root, scope["ref"])
    if action == "recover":
        if not journal.is_file():
            return answer("checkpoint-missing", effect=pre)
        if expected_hash == "unknown":
            return answer("checkpoint-indeterminate", effect=pre)
        prior_bytes = journal.read_bytes()
        if hash_bytes(prior_bytes) != expected_hash:
            return answer("checkpoint-changed", expected=expected_hash, actual=hash_bytes(prior_bytes), effect=pre)
        prior = json.loads(prior_bytes)
        if any(prior.get(key) != value for key, value in identity.items()):
            return answer("receipt-identity-conflict", retained=prior["raw_sha256"], received=identity["raw_sha256"])
        if pre.get("sha") == scope["target_sha"]:
            if prior["state"] == "observed_complete":
                return answer("verified-prior-result", effect=pre)
            persist(journal, encode(dict(identity, state="observed_complete", evidence=pre)))
            return answer("reconciled-no-replay", effect=pre)
        if pre["state"] != "absent" or prior["state"] != "intent_recorded":
            return answer("effect-diverged-or-indeterminate", effect=pre)
    else:
        if pre["state"] != "absent":
            return answer("ref-prestate-mismatch", effect=pre)
        persist(root / "original.json", raws[0])
        persist(journal, encode(dict(identity, state="intent_recorded", evidence=pre)))
    if fault == "before":
        answer("interrupted-before", checkpoint=hash_bytes(journal.read_bytes()), effect=pre)
        os._exit(73)
    with (root / "attempts.jsonl").open("ab") as stream:
        stream.write(encode({"pre": pre, "target": scope["target_sha"]}))
        stream.flush()
        os.fsync(stream.fileno())
    checked(root, "update-ref", scope["ref"], scope["target_sha"], ZERO)
    after = observe(root, scope["ref"])
    if fault == "after":
        answer("interrupted-after", checkpoint=hash_bytes(journal.read_bytes()), effect=after)
        os._exit(74)
    assert after.get("sha") == scope["target_sha"], after
    persist(journal, encode(dict(identity, state="observed_complete", evidence=after)))
    answer("effect-completed", effect=after)

def main(protocol, scratch, output):
    output.mkdir()
    log = (output / "observations.jsonl").open("x", encoding="utf-8")
    samples = {p.name.split("--")[2]: json.loads(p.read_bytes()) for p in (protocol / "examples/valid").glob("*.json")}
    count = 0
    def uid():
        nonlocal count
        count += 1
        return str(UUID(int=count, version=4))

    def fixture(name, role="tester", operation="create_ref"):
        root, out = scratch / name, output / name
        root.mkdir()
        out.mkdir()
        subprocess.run(["git", "init", "--quiet", "--bare", "--template=", str(root / "store.git")], check=True)
        tree = checked(root, "mktree", data=b"")
        cfg = ["-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid"]
        base = checked(root, *cfg, "commit-tree", tree, "-m", "Fixture base")
        target = checked(root, *cfg, "commit-tree", tree, "-p", base, "-m", "Fixture target")
        newer = checked(root, *cfg, "commit-tree", tree, "-p", target, "-m", "Different fixture target")
        checked(root, "update-ref", CANDIDATE, target, ZERO)
        pin = {"repository": "Antokolos/NLBNavigator", "base_sha": base, "expected_target_sha": target}
        scope = {"operation": operation, "repository": pin["repository"], "ref": REF,
                 "target_sha": target, "precondition": {"state": "absent"}}
        if operation == "update_ref":
            scope["precondition"] = {"state": "matches_sha", "sha": base}
        req = deepcopy(samples["approval_request"])
        req.update(sender=role, repository=pin, message_id=uid(), task_id="fixture.issue87")
        req["payload"]["scope"] = scope
        approval = deepcopy(samples["approval"])
        approval.update(recipient=role, repository=pin, message_id=uid(), task_id=req["task_id"],
                        in_reply_to=req["message_id"])
        approval["payload"]["scope"] = scope
        boot = {"role": role, "channels": {"owner-fixture": "owner", "reviewer-fixture": "reviewer",
                 "developer-fixture": "developer"}, "base": base, "target": target, "request": req}
        (root / "trusted-context.json").write_bytes(encode(boot))
        (out / "trusted-context.json").write_bytes(encode(boot))
        return root, out, boot, approval, newer

    def run(root, out, label, action, channel, inputs, expected, code=0, fault="-", checkpoint="-"):
        def attempts():
            p = root / "attempts.jsonl"
            return len(p.read_bytes().splitlines()) if p.is_file() else 0

        before, start_count = observe(root), attempts()
        wire_paths = []
        for index, raw in enumerate(inputs):
            path = out / f"{label}.{index}.wire.txt"
            path.write_bytes(raw)
            wire_paths.append(str(path))
        argv = [sys.executable, "-B", str(Path(__file__).absolute()), "worker", str(protocol), str(root),
                action, channel, checkpoint, fault, *wire_paths]
        executed = subprocess.run(argv, capture_output=True, check=False)
        task = root / "task.json"
        receipt = root / "receipt.json"
        result = json.loads(executed.stdout) if executed.stdout else {}
        row = dict(case=root.name, step=label, command=argv, exit=executed.returncode, stdout=executed.stdout.decode(),
                   stderr=executed.stderr.decode(), before=before, after=observe(root), attempts_before=start_count,
                   attempts_after=attempts(), task=task.exists(), receipt=receipt.exists())
        print(json.dumps(row, ensure_ascii=False), file=log, flush=True)
        for artifact in (task, receipt, root / "attempts.jsonl"):
            if artifact.is_file():
                (out / (label + "." + artifact.name)).write_bytes(artifact.read_bytes())
        assert executed.returncode == code and result.get("result") == expected, row
        if expected not in {"effect-completed", "interrupted-after"}:
            assert row["before"] == row["after"] and row["attempts_before"] == row["attempts_after"], row
        return result, row

    root, out, boot, approval, newer = fixture("receiver")
    developer = deepcopy(samples["assignment"])
    tester = deepcopy(developer)
    tester.update(sender="reviewer", recipient="tester", repository=approval["repository"],
                  task_id=approval["task_id"], message_id=uid())
    tester.pop("dependencies", None)
    tester["payload"]["purpose"] = "accept"
    wire = encode(tester)
    fence = bytes([96]) * 3
    mixed = b"\n".join(["Владельцу. Результат проверки.".encode(), fence + b"json", wire, fence,
                        fence + b"json", encode(developer), fence,
                        fence + b"json", encode(approval), fence,
                        "Не пересылать — служебный Handoff".encode(),
                        b"From: NLB Tester\nTo: NLB Tester\nType: internal continuity"])
    res, row = run(root, out, "mixed-forward", "assignment", "mixed-forward", [mixed], "context-only")
    assert not row["task"] and not row["receipt"] and row["attempts_after"] == 0 and res["initialized_role"] == "tester"
    run(root, out, "wrong-recipient", "classify", "owner-fixture", [encode(developer)], "wrong-recipient")
    other_root, other_out, _, _, _ = fixture("developer-receiver", role="developer")
    run(other_root, other_out, "reviewer-only", "classify", "developer-fixture",
        [encode(samples["result"])], "wrong-recipient")
    run(root, out, "standalone-without-authority", "assignment", "untrusted", [wire], "untrusted-provenance")
    other = deepcopy(tester)
    other["message_id"] = uid()
    other["payload"]["scope"] = ["Conflicting disposable operation"]
    run(root, out, "eligible-1", "classify", "reviewer-fixture", [wire], "eligible")
    run(root, out, "eligible-2", "classify", "reviewer-fixture", [encode(other)], "eligible")
    _, row = run(root, out, "conflict", "assignment", "reviewer-fixture", [wire, encode(other)], "conflict-halt")
    assert not row["task"] and not row["receipt"]
    _, row = run(root, out, "standalone-positive", "assignment", "reviewer-fixture", [wire], "task-recorded")
    assert row["task"] and not row["receipt"]
    checked(root, "update-ref", CANDIDATE, newer, boot["target"])
    reported = deepcopy(samples["result"])
    reported.update(sender="developer", recipient="tester", repository=dict(approval["repository"],
                    result_sha=newer, expected_target_sha=newer), task_id=tester["task_id"],
                    message_id=uid(), in_reply_to=tester["message_id"])
    reported.pop("dependencies", None)
    reported["evidence"] = [{"kind": "portable_file", "name": "fixture.txt", "sha256": "a" * 64}]
    stale, _ = run(root, out, "newer-result", "classify", "developer-fixture", [encode(reported)], "stale-target")
    assert stale["assigned"] == boot["target"] and stale["observed"]["sha"] == newer

    root, out, boot, approval, newer = fixture("approvals")
    raw = encode(approval)
    run(root, out, "untrusted", "start", "untrusted", [raw], "untrusted-provenance")
    for name in ("request", "operation", "ref", "target"):
        change = deepcopy(approval)
        scope = change["payload"]["scope"]
        if name == "request":
            change["in_reply_to"] = uid()
        elif name == "operation":
            scope.update(operation="delete_ref", precondition={"state": "matches_sha", "sha": boot["target"]})
        elif name == "ref":
            scope["ref"] += "-substitute"
        else:
            change["repository"]["expected_target_sha"] = newer
            scope["target_sha"] = newer
        _, row = run(root, out, "substitute-" + name, "start", "owner-fixture", [encode(change)], "approval-scope-mismatch")
        assert not row["receipt"] and not row["task"]
    ur, uo, _, updated, different = fixture("approval-precondition", operation="update_ref")
    updated["payload"]["scope"]["precondition"]["sha"] = different
    run(ur, uo, "substitute-precondition", "start", "owner-fixture", [encode(updated)], "approval-scope-mismatch")
    _, row = run(root, out, "trusted-exact", "start", "owner-fixture", [raw], "effect-completed")
    assert row["attempts_after"] == 1 and row["before"]["state"] == "absent" and row["after"]["sha"] == boot["target"]
    run(root, out, "present-same-sha", "start", "owner-fixture", [raw], "ref-prestate-mismatch")

    recovery_matrix = {"before": "effect-completed", "after": "reconciled-no-replay", "missing": "checkpoint-missing",
                       "changed": "checkpoint-changed", "unknown-checkpoint": "checkpoint-indeterminate",
                       "different-effect": "effect-diverged-or-indeterminate",
                       "unknown-effect": "effect-diverged-or-indeterminate"}
    for name, expected in recovery_matrix.items():
        root, out, boot, approval, newer = fixture(name)
        raw = encode(approval)
        phase = "after" if name == "after" else "before"
        first, row = run(root, out, "interruption", "start", "owner-fixture", [raw], "interrupted-" + phase,
                         code=74 if phase == "after" else 73, fault=phase)
        assert row["attempts_after"] == int(phase == "after") and row["receipt"]
        checkpoint, receipt = first["checkpoint"], root / "receipt.json"
        if name == "missing":
            receipt.rename(root / "retained-original.json")
        elif name == "changed":
            persist(receipt, receipt.read_bytes() + b"\n")
        elif name == "unknown-checkpoint":
            checkpoint = "unknown"
        elif name == "different-effect":
            checked(root, "update-ref", REF, newer, ZERO)
        elif name == "unknown-effect":
            (root / "store.git").rename(root / "unreachable.git")
        res, row = run(root, out, "fresh-process", "recover", "owner-fixture", [raw], expected, checkpoint=checkpoint)
        assert row["attempts_after"] == int(name in ("before", "after")), row
        if name in ("before", "after"):
            assert row["after"]["sha"] == boot["target"]
            checkpoint = hash_bytes(receipt.read_bytes())
            run(root, out, "byte-identical-duplicate", "recover", "owner-fixture", [raw], "verified-prior-result",
                checkpoint=checkpoint)
            run(root, out, "changed-bytes-same-id", "recover", "owner-fixture", [raw + b"\n"],
                "receipt-identity-conflict", checkpoint=checkpoint)
    log.close()

if sys.argv[1] == "worker":
    _, _, protocol, root, *arguments = sys.argv
    worker(Path(protocol), Path(root), *arguments)
else:
    _, protocol, scratch, evidence = sys.argv
    main(Path(protocol), Path(scratch), Path(evidence))
