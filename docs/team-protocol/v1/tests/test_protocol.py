"""Wire conformance and isolated receiver procedure examples."""

from copy import deepcopy
from itertools import permutations
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from validate import InvalidMessage, load_validator, parse_message, portable_filename


def fixture(name):
    return fixture_path(name).read_bytes()


def fixture_path(name):
    kind = {"assignment-cross-project": "assignment", "approval-request": "approval_request"}.get(name, name)
    path, = (ROOT / "examples" / "valid").glob(f"*--{kind}--*.json")
    return path


def pins(message):
    return [message["repository"], *message.get("dependencies", [])]


def encode(message):
    return json.dumps(message, ensure_ascii=False).encode("utf-8")


class ProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.validator = load_validator()

    def parse(self, raw):
        return parse_message(raw, self.validator)


class WireTests(ProtocolTests):
    def test_all_message_types(self):
        types = {parse_message(path.read_bytes(), self.validator, filename=path.name)["message_type"] for path in (ROOT / "examples/valid").glob("*.json")}
        self.assertEqual(types, {"assignment", "result", "status", "question", "blocker", "review",
                                 "approval_request", "approval", "handoff"})

    def test_invalid_files(self):
        cases = sorted((ROOT / "examples/invalid").glob("*.json"))
        self.assertEqual(len(cases), 16)
        for case in cases:
            with self.subTest(case=case.name), self.assertRaises(InvalidMessage):
                self.parse(case.read_bytes())

    def test_strict_decoding(self):
        for data in (b"\xff", b"\xef\xbb\xbf{}", b'{"n":NaN}', b'{"n":1e999}',
                     b'{"x":"\\ud800"}', b'{"x":1,"\\u0078":2}', b"{}{}", b"[]"):
            with self.subTest(data=data), self.assertRaises(InvalidMessage):
                self.parse(data)

    def test_version_and_obsolete_envelope_spellings(self):
        for invalid in (1, 1.0, "1", "2.0", True):
            msg = self.parse(fixture("status"))
            msg["protocol_version"] = invalid
            with self.assertRaises(InvalidMessage):
                self.parse(encode(msg))
        for old, current in (("type", "message_type"), ("reply_to", "in_reply_to"),
                             ("repositories", "repository")):
            msg = self.parse(fixture("status"))
            msg[old] = msg.pop(current)
            with self.assertRaises(InvalidMessage):
                self.parse(encode(msg))

    def test_filename_round_trip_for_distinct_roles(self):
        for sender, recipient in permutations(("owner", "reviewer", "developer", "tester"), 2):
            with self.subTest(sender=sender, recipient=recipient):
                message = self.parse(fixture("status"))
                message.update(sender=sender, recipient=recipient, task_id="test--task")
                raw = encode(message)
                name = f"{recipient}--from-{sender}--test--task--status--{message['message_id']}.json"
                self.assertEqual(portable_filename(message), name)
                self.assertEqual(parse_message(raw, self.validator, filename=name), message)

    def test_filename_matches_both_roles_task_type_and_id(self):
        raw = fixture("status")
        message = self.parse(raw)
        name = fixture_path("status").name
        self.assertEqual(portable_filename(message), name)
        wrong = {
            "recipient": portable_filename(dict(message, recipient="tester")),
            "sender": portable_filename(dict(message, sender="owner")),
            "swapped": portable_filename(dict(message, sender=message["recipient"],
                                               recipient=message["sender"])),
            "omitted": name.replace("--from-developer", ""),
            "task": portable_filename(dict(message, task_id="other")),
            "type": portable_filename(dict(message, message_type="review")),
            "id": portable_filename(dict(message, message_id="2" * 36)),
        }
        for field, incorrect in wrong.items():
            with self.subTest(field=field), self.assertRaises(InvalidMessage):
                parse_message(raw, self.validator, filename=incorrect)

    def test_portable_basename_at_schema_limits(self):
        message = self.parse(fixture("approval-request"))
        message.update(task_id="a" + "-" * 127)
        raw = encode(message)
        name = portable_filename(self.parse(raw))
        self.assertEqual(len(name.encode("ascii")), 212)
        self.assertLessEqual(len(name.encode("ascii")), 255)
        self.assertEqual(parse_message(raw, self.validator, filename=name), message)
        message["task_id"] += "-"
        with self.assertRaises(InvalidMessage):
            parse_message(encode(message), self.validator, filename=portable_filename(message))

    def test_legacy_requires_verified_digest_and_historical_basename(self):
        historical, = (ROOT / "examples/legacy").glob("*.json")
        raw = historical.read_bytes()
        digest = "b895a86cfeabb57b8a058c04f1c5a493950bab161e0572fb37bb2c53608656ea"
        self.assertEqual(hashlib.sha256(raw).hexdigest(), digest)
        self.assertEqual(raw, fixture("status"))
        message = self.parse(raw)
        self.assertEqual(parse_message(raw, self.validator, filename=historical.name,
                                       legacy_sha256=digest), message)
        for data, name, expected in ((raw, historical.name, None),
                                      (raw, historical.name, "0" * 64),
                                      (raw, historical.name, "x"),
                                      (raw + b"\n", historical.name, digest),
                                      (raw, None, digest),
                                      (raw, portable_filename(message), digest)):
            with self.subTest(name=name, digest=expected), self.assertRaises(InvalidMessage):
                parse_message(data, self.validator, filename=name, legacy_sha256=expected)
        self.assertEqual(historical.read_bytes(), raw)

    def test_legacy_and_generator_cli(self):
        historical, = (ROOT / "examples/legacy").glob("*.json")
        raw = historical.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        command = [sys.executable, "-B", str(ROOT / "validate.py")]
        for args, expected in (([], 1), (["--legacy-sha256", digest], 0),
                               (["--legacy-sha256", "0" * 64], 1),
                               (["--legacy-sha256", "invalid"], 2),
                               (["--print-filename"], 0),
                               (["--print-filename", "--legacy-sha256", digest], 2)):
            with self.subTest(args=args):
                result = subprocess.run([*command, *args, str(historical)], capture_output=True,
                                        text=True, check=False)
                self.assertEqual(result.returncode, expected, result.stderr)
                if args == ["--print-filename"]:
                    self.assertEqual(result.stdout.strip(), fixture_path("status").name)
                elif expected == 0:
                    self.assertIn(digest, result.stdout)
        self.assertEqual(historical.read_bytes(), raw)

    def test_assignment_required_information(self):
        for field in ("constraints", "acceptance_criteria", "deliverables", "evidence_requirements"):
            msg = self.parse(fixture("assignment-cross-project"))
            del msg["payload"][field]
            with self.subTest(field=field), self.assertRaises(InvalidMessage):
                self.parse(encode(msg))

    def test_incomplete_results_need_next_steps(self):
        msg = self.parse(fixture("result"))
        del msg["evidence"]
        with self.assertRaises(InvalidMessage):
            self.parse(encode(msg))
        for outcome in ("partial", "blocked"):
            msg["payload"]["outcome"] = outcome
            with self.assertRaises(InvalidMessage):
                self.parse(encode(msg))
        msg["payload"]["next_steps"] = ["Supply the missing raw evidence"]
        self.assertEqual(self.parse(encode(msg)), msg)

    def test_review_verdicts_and_target_context(self):
        msg = self.parse(fixture("review"))
        self.assertEqual(msg["payload"]["verdict"], "partial")
        self.assertEqual(msg["pr_number"], 101)
        for verdict in ("pass", "partial", "fail", "blocked"):
            msg["payload"]["verdict"] = verdict
            self.assertEqual(self.parse(encode(msg)), msg)
        for invalid in ("changes_requested", "completed"):
            msg["payload"]["verdict"] = invalid
            with self.assertRaises(InvalidMessage):
                self.parse(encode(msg))

    def test_git_approval_validates_ref_precondition_and_target(self):
        for name in ("approval", "approval-request"):
            for field in ("ref", "precondition"):
                msg = self.parse(fixture(name))
                del msg["payload"]["scope"][field]
                with self.subTest(name=name, field=field), self.assertRaises(InvalidMessage):
                    self.parse(encode(msg))
            for ref in ("evidence/test", "refs/heads/../unsafe", "refs/heads/", "refs/tags/x.lock"):
                msg = self.parse(fixture(name))
                msg["payload"]["scope"]["ref"] = ref
                with self.subTest(ref=ref), self.assertRaises(InvalidMessage):
                    self.parse(encode(msg))
        msg = self.parse(fixture("approval"))
        scope = msg["payload"]["scope"]
        scope["target_sha"] = "9" * 40
        with self.assertRaisesRegex(InvalidMessage, "expected repository target"):
            self.parse(encode(msg))
        scope["target_sha"] = msg["repository"]["expected_target_sha"]
        scope["precondition"] = {"state": "matches_sha", "sha": "2" * 40}
        with self.assertRaises(InvalidMessage):
            self.parse(encode(msg))
        scope["operation"] = "update_ref"
        self.assertEqual(self.parse(encode(msg)), msg)
        scope["operation"] = "delete_ref"
        with self.assertRaisesRegex(InvalidMessage, "deletion target"):
            self.parse(encode(msg))

    def test_rejects_extra_fields(self):
        for key in ("session_id", "transport"):
            msg = self.parse(fixture("status"))
            msg[key] = "example"
            with self.assertRaises(InvalidMessage):
                self.parse(encode(msg))
        msg = self.parse(fixture("status"))
        msg["payload"]["exec"] = "example"
        with self.assertRaises(InvalidMessage):
            self.parse(encode(msg))

    def test_command_text_is_inert(self):
        msg = self.parse(fixture("assignment-cross-project"))
        msg["payload"]["instructions"] = "python -c 'raise SystemExit(7)'"
        self.assertEqual(self.parse(encode(msg)), msg)

    def test_rejects_unsafe_evidence_paths(self):
        result = self.parse(fixture("result"))
        for bad_path in ("../x", "a/../x", "./x", "/tmp/x", "C:/x", "a\\x", "a//x", "a\nb"):
            with self.subTest(path=bad_path):
                result["evidence"] = [{"kind": "git_blob", "repository": "Antokolos/NLB", "path": bad_path,
                                       "commit_sha": "1" * 40, "sha256": "2" * 64}]
                with self.assertRaises(InvalidMessage):
                    self.parse(encode(result))

    def test_assignment_review_target_is_mandatory(self):
        msg = self.parse(fixture("assignment-cross-project"))
        msg["payload"]["purpose"] = "review"
        msg["recipient"] = "reviewer"
        with self.assertRaisesRegex(InvalidMessage, "pin each expected target"):
            self.parse(encode(msg))

    def test_self_reference_and_self_handoff_rejected(self):
        msg = self.parse(fixture("handoff"))
        msg["depends_on"] = [msg["message_id"]]
        with self.assertRaisesRegex(InvalidMessage, "reference itself"):
            self.parse(encode(msg))
        msg = self.parse(fixture("handoff"))
        msg["recipient"] = msg["sender"]
        with self.assertRaisesRegex(InvalidMessage, "must differ"):
            self.parse(encode(msg))

    def test_cli_exit_codes_and_raw_hash(self):
        command = [sys.executable, "-B", str(ROOT / "validate.py")]
        for file, expected in ((fixture_path("result"), 0),
                               (ROOT / "examples/invalid/duplicate-key.json", 1),
                               (ROOT / "examples/missing.json", 2)):
            with self.subTest(exit=expected):
                completed = subprocess.run([*command, str(file)], capture_output=True, text=True, check=False)
                self.assertEqual(completed.returncode, expected, completed.stderr)
                if expected == 0:
                    self.assertIn(hashlib.sha256(file.read_bytes()).hexdigest(), completed.stdout)


class ProcedureExamples(ProtocolTests):
    """Executable examples with fake authority and effects. There is no receiver API."""

    def setUp(self):
        self.assignment = fixture("assignment-cross-project")
        self.message = self.parse(self.assignment)
        self.refs = {pin["repository"]: pin["base_sha"] for pin in pins(self.message)}

    def eligibility(self, raw, *, role, trusted_sender):
        try:
            msg = self.parse(raw)
        except InvalidMessage:
            return "context-only"
        if msg["recipient"] != role or msg["sender"] != trusted_sender:
            return "blocked"
        if msg["message_type"] == "assignment" and any(
            self.refs.get(pin["repository"]) != pin["base_sha"] for pin in pins(msg)
        ):
            return "stale"
        return "eligible"

    def test_role_identity_and_recipient_are_external(self):
        self.assertEqual(self.eligibility(self.assignment, role="tester", trusted_sender="owner"), "blocked")
        self.assertEqual(self.eligibility(self.assignment, role="developer", trusted_sender="reviewer"), "blocked")
        self.assertEqual(self.eligibility(self.assignment, role="developer", trusted_sender="owner"), "eligible")

    def test_stale_head_blocks_assignment(self):
        self.refs["Antokolos/NLB"] = "5" * 40
        self.assertEqual(self.eligibility(self.assignment, role="developer", trusted_sender="owner"), "stale")

    def test_forged_and_substituted_approval(self):
        raw = fixture("approval")
        approval, request = self.parse(raw), self.parse(fixture("approval-request"))
        self.assertEqual(self.eligibility(raw, role="developer", trusted_sender=None), "blocked")
        self.assertEqual(self.eligibility(raw, role="developer", trusted_sender="owner"), "eligible")

        def matches_request(response):
            return (response["in_reply_to"] == request["message_id"]
                    and response["task_id"] == request["task_id"]
                    and pins(response) == pins(request)
                    and response["payload"]["scope"] == request["payload"]["scope"])

        self.assertTrue(matches_request(approval))
        altered_ref = deepcopy(approval)
        altered_ref["payload"]["scope"]["ref"] += "-substituted"
        altered_target = deepcopy(approval)
        altered_target["repository"]["expected_target_sha"] = "9" * 40
        altered_target["payload"]["scope"]["target_sha"] = "9" * 40
        altered_pre_state = deepcopy(approval)
        altered_pre_state["payload"]["scope"].update(
            operation="update_ref", precondition={"state": "matches_sha", "sha": "7" * 40})
        for substitute in (altered_ref, altered_target, altered_pre_state):
            self.assertEqual(self.eligibility(encode(substitute), role="developer", trusted_sender="owner"), "eligible")
            self.assertFalse(matches_request(substitute))

    def test_mixed_forward_and_standalone_control(self):
        foreign = deepcopy(self.message)
        foreign["recipient"], foreign["payload"]["purpose"] = "tester", "accept"
        for pin in pins(foreign):
            pin["expected_target_sha"] = "a" * 40
        self.parse(encode(foreign))
        fence = b"\x60" * 3
        mixed = b"\n".join([
            "Владельцу. Проверьте резюме.".encode(), fence + b"json", self.assignment, fence,
            fence + b"json", encode(foreign), fence,
            "Не пересылать — служебный Handoff".encode(), fixture("handoff"),
        ])
        simulated = {"role": "developer", "tasks": [], "approvals": [], "effects": []}
        self.assertEqual(self.eligibility(mixed, role=simulated["role"], trusted_sender="owner"), "context-only")
        self.assertEqual(simulated, {"role": "developer", "tasks": [], "approvals": [], "effects": []})
        self.assertEqual(self.eligibility(encode(foreign), role=simulated["role"], trusted_sender="owner"), "blocked")
        self.assertEqual(self.eligibility(self.assignment, role=simulated["role"], trusted_sender="owner"), "eligible")

    def test_conflicting_addressed_artifacts_need_reconciliation(self):
        changed = deepcopy(self.message)
        changed["payload"]["scope"] = ["Different scope"]
        ids = {}
        for raw in (self.assignment, encode(changed)):
            self.assertEqual(self.eligibility(raw, role="developer", trusted_sender="owner"), "eligible")
            ids.setdefault(self.parse(raw)["message_id"], set()).add(hashlib.sha256(raw).hexdigest())
        self.assertTrue(any(len(hashes) > 1 for hashes in ids.values()))
        changed["message_id"] = "f67ef1d8-f523-4dc6-a6c3-000000000020"
        changed_raw = encode(changed)
        self.assertEqual(self.eligibility(changed_raw, role="developer", trusted_sender="owner"), "eligible")
        pair = [self.message, self.parse(changed_raw)]
        self.assertEqual(len({msg["task_id"] for msg in pair}), 1)
        self.assertNotEqual(pair[0]["payload"]["scope"], pair[1]["payload"]["scope"])
        # Individually eligible artifacts still require reconciliation as a batch.

    def test_redelivery_across_filename_formats_uses_one_receipt(self):
        historical, = (ROOT / "examples/legacy").glob("*.json")
        raw = historical.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        original = parse_message(raw, self.validator, filename=historical.name, legacy_sha256=digest)
        receipts = {original["message_id"]: (historical.name, digest)}

        # Simulated receiver policy. Matching names or hashes do not authorize a new effect.
        def receive(data, filename, *, trusted_sender, legacy_sha256=None):
            message = parse_message(data, self.validator, filename=filename, legacy_sha256=legacy_sha256)
            if message["sender"] != trusted_sender:
                return "unverified sender"
            prior_name, prior_hash = receipts[message["message_id"]]
            if hashlib.sha256(data).hexdigest() != prior_hash:
                return "conflicting bytes"
            return "prior receipt" if filename == prior_name else "conflicting path"

        new_name = portable_filename(original)
        self.assertEqual(receive(raw, historical.name, trusted_sender="developer",
                                 legacy_sha256=digest), "prior receipt")
        self.assertEqual(receive(raw, new_name, trusted_sender="developer"), "conflicting path")
        self.assertEqual(receive(raw + b"\n", new_name, trusted_sender="developer"), "conflicting bytes")
        self.assertEqual(receive(raw, new_name, trusted_sender="owner"), "unverified sender")
        self.assertEqual(receipts, {original["message_id"]: (historical.name, digest)})

    def test_clean_session_restart_reconciles_interrupted_effect(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            checkpoint, effect = root / "journal.json", root / "external-ref.txt"
            target = "8" * 40
            checkpoint.write_bytes(encode({
                "message_id": self.message["message_id"],
                "sha256": hashlib.sha256(self.assignment).hexdigest(), "state": "intent_recorded",
                "role": "developer", "task_id": self.message["task_id"], "target": target,
            }))
            with effect.open("x", encoding="ascii") as stream:
                stream.write(target)
            # Crash before recording completion, then reconstruct from files only.
            restored = json.loads(checkpoint.read_bytes())
            self.assertEqual(restored["state"], "intent_recorded")
            self.assertEqual(restored["role"], "developer")
            self.assertEqual(restored["task_id"], self.parse(self.assignment)["task_id"])
            self.assertEqual(restored["sha256"], hashlib.sha256(self.assignment).hexdigest())
            observed = effect.read_text(encoding="ascii")
            self.assertEqual(observed, restored["target"])
            restored.update(state="observed_complete", evidence=observed)
            checkpoint.write_bytes(encode(restored))
            self.assertEqual(json.loads(checkpoint.read_bytes())["evidence"], target)
            self.assertNotEqual(hashlib.sha256(self.assignment + b"\n").hexdigest(), restored["sha256"])
            self.assertEqual(effect.read_text(encoding="ascii"), target)
