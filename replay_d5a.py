"""Replay the accepted verifier on existing, intact local D5a files."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path("/workspace/NLBNavigator/tests/differential")))
from save_load_semantics import ENGINES, INSTEAD, MISSING, verify_phase
from wolfman_save_load_cases import build_phases

result = Path("/workspace/nlb-cloud/runs/task.RNj4FCqf/matrix/result")
phase, = (phase for phase in build_phases() if phase.empty_slot)
case = result / "phases" / phase.name
for engine in ENGINES:
    logs = case / "logs" / engine
    paths = dict(route=result / "specs" / (phase.name + ".json"),
                 stdout=logs / "stdout.log", input_log=logs / "x11-input.jsonl")
    original = (logs / "stderr.log").read_text(encoding="utf-8")
    states, receipts = verify_phase(phase, engine, case / engine, 1, original, **paths)
    assert "title" in states
    if engine == INSTEAD:
        assert receipts[MISSING]["game_delivery"] == "unobserved"
    print(f"{engine}: точный stderr + exit 1 → принят" +
          ("; game_delivery=unobserved" if engine == INSTEAD else ""))
    expected = ("INSTEAD: посторонняя ошибка на stderr" if engine == INSTEAD
                else "SDL: посторонняя ошибка раннера")
    for name, replacement, code, reason in (
        ("пустой stderr", "", 1, expected),
        ("только посторонняя ошибка", "foreign diagnostic\n", 1, expected),
        ("точная ошибка и посторонняя строка", original.rstrip() + "\nforeign diagnostic\n", 1, expected),
        ("неверный exit", original, 37, f"{'instead' if engine == INSTEAD else 'nlbnavigator'}: раннер 37, ожидался 1"),
    ):
        try:
            verify_phase(phase, engine, case / engine, code, replacement, **paths)
        except ValueError as exc:
            assert str(exc) == reason, (engine, name, exc, reason)
            print(f"{engine}: {name} → отклонён ({exc})")
        else:
            raise AssertionError((engine, name, "unexpected PASS"))
