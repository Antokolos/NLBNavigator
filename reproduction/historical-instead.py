from pathlib import Path
from run_route import read_instead_trace
records = read_instead_trace(Path("historical/instead-state.tsv"))
assert records and all(a["seq"] < b["seq"] for a, b in zip(records, records[1:]))
assert any(r["command"] == "act 02" and r["page_id"] == "e10b657b-d06c-4b34-be66-a7322266755c" for r in records)
print(f"Historical INSTEAD TSV parsed without a diagnostic stream ({len(records)} rows).")
