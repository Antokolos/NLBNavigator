"""Wire conformance and isolated receiver procedure examples."""

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from validate import InvalidMessage, load_validator, parse_message


def fixture(name):
    return (ROOT / "examples" / "valid" / f"{name}.json").read_bytes()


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
        types = {self.parse(path.read_bytes())["type"] for path in (ROOT / "examples/valid").glob("*.json")}
        self.assertEqual(types, {"assignment", "result", "status", "question", "blocker", "review",
                                 "approval_request", "approval", "handoff"})

    def test_invalid_files(self):
        cases = sorted((ROOT / "examples/invalid").glob("*.json"))
        self.assertEqual(len(cases), 9)
        for case in cases:
            with self.subTest(case=case.name), self.assertRaises(InvalidMessage):
                self.parse(case.read_bytes())

    def test_strict_decoding(self):
        for data in (b"\xff", b"\xef\xbb\xbf{}", b'{"n":NaN}', b'{"n":1e999}',
                     b'{"x":"\\ud800"}', b'{"x":1,"\\u0078":2}', b"{}{}", b"[]"):
            with self.subTest(data=data), self.assertRaises(InvalidMessage):
                self.parse(data)

    def test_version_must_use_integer_notation(self):
        for invalid in (b"true", b"1.0", b'"1"'):
            with self.assertRaises(InvalidMessage):
                self.parse(fixture("status").replace(b'"protocol_version": 1', b'"protocol_version": ' + invalid))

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
        for path, expected in (("valid/result.json", 0), ("invalid/duplicate-key.json", 1), ("missing.json", 2)):
            with self.subTest(exit=expected):
                file = ROOT / "examples" / path
                completed = subprocess.run([*command, str(file)], capture_output=True, text=True, check=False)
                self.assertEqual(completed.returncode, expected, completed.stderr)
                if expected == 0:
                    self.assertIn(hashlib.sha256(file.read_bytes()).hexdigest(), completed.stdout)


class ProcedureExamples(ProtocolTests):
    """Executable examples with fake authority and effects. There is no receiver API."""

    def setUp(self):
        self.assignment = fixture("assignment-cross-project")
        self.message = self.parse(self.assignment)
        self.refs = {pin["repository"]: pin["base_sha"] for pin in self.message["repositories"]}

    def eligibility(self, raw, *, role, trusted_sender):
        try:
            msg = self.parse(raw)
        except InvalidMessage:
            return "context-only"
        if msg["recipient"] != role or msg["sender"] != trusted_sender:
            return "blocked"
        if msg["type"] == "assignment" and any(
            self.refs.get(pin["repository"]) != pin["base_sha"] for pin in msg["repositories"]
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
            return (response["reply_to"] == request["message_id"]
                    and response["task_id"] == request["task_id"]
                    and response["repositories"] == request["repositories"]
                    and response["payload"]["scope"] == request["payload"]["scope"])

        self.assertTrue(matches_request(approval))
        substitute = deepcopy(approval)
        substitute["repositories"][0]["expected_target_sha"] = "9" * 40
        self.assertEqual(self.eligibility(encode(substitute), role="developer", trusted_sender="owner"), "eligible")
        self.assertFalse(matches_request(substitute))

    def test_mixed_forward_and_standalone_control(self):
        foreign = deepcopy(self.message)
        foreign["recipient"], foreign["payload"]["purpose"] = "tester", "accept"
        for pin in foreign["repositories"]:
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
