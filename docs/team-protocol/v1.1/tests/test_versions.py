"""Schema, semantic and disposable process tests for the candidate reader."""

from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("dual", ROOT / "validate.py")
dual = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dual)


def example(kind):
    return next((ROOT / "examples").glob(f"*--{kind}--*.json"))


def raw(message):
    return json.dumps(message).encode()


class DualReader(unittest.TestCase):
    def test_examples_and_original_v1_bytes(self):
        v1_schema = dual.v1.load_validator()
        for path in (ROOT.parent / "v1" / "examples" / "valid").glob("*.json"):
            with self.subTest(path=path.name):
                before = path.read_bytes()
                expected = dual.v1.parse_message(before, v1_schema, filename=path.name)
                self.assertEqual(dual.parse_message(before, filename=path.name), expected)
                self.assertEqual(path.read_bytes(), before)
                legacy = path.name.replace(f"--from-{expected['sender']}--", "--", 1)
                digest = hashlib.sha256(before).hexdigest()
                self.assertEqual(dual.parse_message(before, filename=legacy,
                                                    legacy_sha256=digest), expected)
        for path in (ROOT / "examples").glob("*.json"):
            self.assertEqual(dual.parse_message(path.read_bytes(), filename=path.name)
                             ["protocol_version"], "1.1")

    def test_no_version_fallback_and_profile_guards(self):
        base = json.loads(example("assignment").read_bytes())
        for role, purpose in (("developer", "implement"), ("tester", "accept")):
            m = deepcopy(base)
            m.update(recipient=role)
            m["payload"]["purpose"] = purpose
            for pin in (m["repository"],*m.get("dependencies", [])):
                pin.setdefault("expected_target_sha", pin["base_sha"])
            self.assertEqual(dual.parse_message(raw(m))["recipient"], role)
            for field in ("recommended_model", "recommended_reasoning_effort",
                          "rationale", "escalation_conditions"):
                for value in (None, [] if field == "escalation_conditions" else " "):
                    bad = deepcopy(m)
                    profile = bad["payload"]["execution_profile"]
                    if value is None:
                        del profile[field]
                    else:
                        profile[field] = value
                    with self.subTest(role=role, field=field, value=value):
                        with self.assertRaises(dual.InvalidMessage):
                            dual.parse_message(raw(bad))
            del m["payload"]["execution_profile"]
            with self.assertRaises(dual.InvalidMessage):
                dual.parse_message(raw(m))
        for version in (None, "1.2", 1.1, "1.0"):
            bad = deepcopy(base)
            if version is None:
                del bad["protocol_version"]
            else:
                bad["protocol_version"] = version
            with self.subTest(version=version), self.assertRaises(dual.InvalidMessage):
                dual.parse_message(raw(bad))

    def test_intrinsic_and_raw_digest_checks(self):
        p = example("assignment")
        data = p.read_bytes()
        m = json.loads(data)
        m["sender"] = m["recipient"]
        with self.assertRaises(dual.InvalidMessage):
            dual.parse_message(raw(m))
        m = json.loads(data)
        legacy = p.name.replace(f"--from-{m['sender']}--", "--", 1)
        digest = hashlib.sha256(data).hexdigest()
        self.assertEqual(dual.parse_message(data, filename=legacy, legacy_sha256=digest), m)
        for name, original, expected in ((legacy, data + b" ", digest), (p.name, data, digest)):
            with self.assertRaises(dual.InvalidMessage):
                dual.parse_message(original, filename=name, legacy_sha256=expected)

    def test_version_change_conflicts_with_existing_receipt(self):
        # Disposable receipt simulation. The reader itself never writes receipts.
        old = next((ROOT.parent / "v1" / "examples" / "valid").glob("*--assignment--*.json"))
        old_raw = old.read_bytes()
        legacy = dual.parse_message(old_raw, filename=old.name)
        profile = json.loads(example("assignment").read_bytes())["payload"]["execution_profile"]
        upgraded = deepcopy(legacy)
        upgraded["protocol_version"] = "1.1"
        upgraded["payload"]["execution_profile"] = profile
        with tempfile.TemporaryDirectory() as temp:
            journal = Path(temp) / "receipts.json"
            old_digest = hashlib.sha256(old_raw).hexdigest()
            journal.write_bytes(raw({legacy["message_id"]: old_digest}))
            before = journal.read_bytes()
            for payload, outcome in ((old_raw, "replay"), (raw(upgraded), "receipt_conflict")):
                admitted = dual.parse_message(payload)
                recorded = json.loads(journal.read_bytes())[admitted["message_id"]]
                digest = hashlib.sha256(payload).hexdigest()
                actual = "replay" if recorded == digest else "receipt_conflict"
                self.assertEqual(actual, outcome)
                self.assertEqual(journal.read_bytes(), before)

    def test_escalation_continuity_in_fresh_processes(self):
        auth = {"scope": ["read-only fixture"], "effects": 0}
        with tempfile.TemporaryDirectory() as temp:
            checkpoint = Path(temp) / "checkpoint.json"
            checkpoint.write_bytes(raw(auth))
            before = checkpoint.read_bytes()
            for kind in ("question", "handoff", "result"):
                fixture = example(kind)
                run = subprocess.run([sys.executable, "-B", str(ROOT / "validate.py"), str(fixture)],
                                     check=True, text=True, capture_output=True)
                self.assertIn(hashlib.sha256(fixture.read_bytes()).hexdigest(), run.stdout)
                self.assertEqual(checkpoint.read_bytes(), before)
                message = json.loads(fixture.read_bytes())
                if kind == "question":
                    del message["payload"]["effort_escalation"]["saved_checkpoint"]
                elif kind == "handoff":
                    message["payload"]["pending_escalation"]["remaining_work"] = []
                else:
                    self.assertEqual(message["payload"]["observed_execution_profile"],
                                     {"model": "unknown", "reasoning_effort": "unknown"})
                    del message["payload"]["observed_execution_profile"]
                with self.assertRaises(dual.InvalidMessage):
                    dual.parse_message(raw(message))
            self.assertEqual(json.loads(checkpoint.read_bytes()), auth)


if __name__ == "__main__":
    unittest.main()
