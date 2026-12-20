"""Disposable effort checkpoint simulation, outside the deployed reader."""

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


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def fixture(kind):
    return next((ROOT / "examples").glob(f"*--{kind}--*.json"))


def persist(checkpoint, assignment_path, question_path):
    assignment_raw = assignment_path.read_bytes()
    question_raw = question_path.read_bytes()
    assignment = dual.parse_message(assignment_raw, filename=assignment_path.name)
    question = dual.parse_message(question_raw, filename=question_path.name)
    if (assignment["message_type"] != "assignment" or question["message_type"] != "question"
            or question.get("in_reply_to") != assignment["message_id"]
            or question["task_id"] != assignment["task_id"]
            or question["sender"] != assignment["recipient"]):
        raise ValueError("uncorrelated effort question")
    state = {
        "profile": assignment["payload"]["execution_profile"],
        "pending": question["payload"]["effort_escalation"],
        "scope": assignment["payload"]["scope"],
        "correlation": {
            "assignment": assignment["message_id"],
            "question": question["message_id"],
            "task": assignment["task_id"],
        },
        "receipts": {
            assignment["message_id"]: sha(assignment_raw),
            question["message_id"]: sha(question_raw),
        },
        "effects": 0,
    }
    with checkpoint.open("xb") as stream:
        stream.write((json.dumps(state, sort_keys=True) + "\n").encode())
    return {"sha256": sha(checkpoint.read_bytes()), "state": state}


def recover(checkpoint, expected_digest, expected_assignment, question_path):
    saved = checkpoint.read_bytes()
    if sha(saved) != expected_digest:
        raise ValueError("checkpoint digest mismatch")
    state = json.loads(saved)
    question_raw = question_path.read_bytes()
    question = dual.parse_message(question_raw, filename=question_path.name)
    correlation = state["correlation"]
    if (correlation["assignment"] != expected_assignment
            or question.get("in_reply_to") != expected_assignment
            or correlation["task"] != question["task_id"]
            or correlation["question"] != question["message_id"]
            or state["pending"] != question["payload"]["effort_escalation"]):
        raise ValueError("stale checkpoint correlation")
    if state["receipts"].get(question["message_id"]) != sha(question_raw):
        raise ValueError("receipt conflict")
    return {
        "decision": "replay",
        "sha256": sha(saved),
        "state": {
            "profile": state["profile"],
            "pending": state["pending"],
            "scope": state["scope"],
            "correlation": correlation,
            "receipts": state["receipts"],
            "effects": state["effects"],
        },
    }


class EffortRecovery(unittest.TestCase):
    def worker(self, *args):
        return subprocess.run([sys.executable, "-B", __file__, *map(str, args)],
                              text=True, capture_output=True)

    def test_pending_effort_is_recovered_without_changing_authority(self):
        assignment_path = fixture("assignment")
        assignment_raw = assignment_path.read_bytes()
        assignment = json.loads(assignment_raw)
        question = json.loads(fixture("question").read_bytes())
        question["in_reply_to"] = assignment["message_id"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            question_path = root / fixture("question").name
            question_path.write_bytes(json.dumps(question).encode())
            checkpoint = root / "checkpoint.json"
            created = self.worker("persist", checkpoint, assignment_path, question_path)
            self.assertEqual(created.returncode, 0, created.stderr)
            original = checkpoint.read_bytes()
            digest = sha(original)
            expected = {
                "profile": assignment["payload"]["execution_profile"],
                "pending": question["payload"]["effort_escalation"],
                "scope": assignment["payload"]["scope"],
                "correlation": {"assignment": assignment["message_id"],
                                "question": question["message_id"],
                                "task": assignment["task_id"]},
                "receipts": {assignment["message_id"]: sha(assignment_raw),
                             question["message_id"]: sha(question_path.read_bytes())},
                "effects": 0,
            }
            self.assertEqual(json.loads(original), expected)
            self.assertEqual(json.loads(created.stdout), {"sha256": digest, "state": expected})
            for attempt in range(2):
                with self.subTest(replay=attempt):
                    loaded = self.worker("recover", checkpoint, digest, assignment["message_id"],
                                         question_path)
                    self.assertEqual(loaded.returncode, 0, loaded.stderr)
                    self.assertEqual(json.loads(loaded.stdout), {
                        "decision": "replay", "sha256": digest, "state": expected,
                    })
                    self.assertEqual(checkpoint.read_bytes(), original)

            stale = root / "stale.json"
            different = json.loads(original)
            different["correlation"]["assignment"] = question["message_id"]
            stale.write_bytes(json.dumps(different).encode())
            for supplied, token in ((digest, "checkpoint digest mismatch"),
                                    (sha(stale.read_bytes()), "stale checkpoint correlation")):
                with self.subTest(rejected=token):
                    before = stale.read_bytes()
                    rejected = self.worker("recover", stale, supplied, assignment["message_id"],
                                           question_path)
                    self.assertEqual(rejected.returncode, 1, rejected.stderr)
                    self.assertEqual(rejected.stdout, "")
                    self.assertIn(token, rejected.stderr)
                    self.assertEqual(stale.read_bytes(), before)
            self.assertEqual(checkpoint.read_bytes(), original)


if __name__ == "__main__":
    mode, checkpoint, *args = sys.argv[1:]
    try:
        if mode == "persist":
            output = persist(Path(checkpoint), *map(Path, args))
        elif mode == "recover":
            digest, assignment, question = args
            output = recover(Path(checkpoint), digest, assignment, Path(question))
        else:
            raise ValueError("unknown worker mode")
    except ValueError as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1) from error
    print(json.dumps(output))
