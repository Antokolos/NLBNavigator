from pathlib import Path
from collections import Counter
import datetime
import json

root=Path(__file__).resolve().parents[1]
results=root/"out"
logs=root/"logs"

def load(path):
    return json.loads(path.read_text()) if path.is_file() else None

def exit_code(name):
    path=logs/(name+".exit")
    return path.read_text().strip() if path.is_file() else None

data={}
catalog=logs/"accepted-catalog-parallel.log"
if catalog.is_file():
    rows=[line.split() for line in catalog.read_text().splitlines() if line.startswith(("instead ","nlbnavigator ","compare "))]
    failures=[row[:5] for row in rows if row[2:4]!=["0","True"]]
    data["catalog"]={"pairs":len([row for row in rows if row[0]=="compare" and row[2:4]==["0","True"]]),
                     "starts":dict(Counter(row[0] for row in rows)),
                     "failures":failures, "exit":exit_code("accepted-catalog-parallel")}
matrix=load(results/"acceptance-d1/result/save-load-summary.json")
if matrix:
    data["matrix"]={"done":len(matrix["phases"]),"status":matrix["status"],
                    "failures":[key for key,outcome in matrix["phases"].items() if outcome["status"] in ("failed","blocked")],
                    "exit":exit_code("acceptance-d1")}
achievements=load(results/"exact/achievements/result/achievement-summary.json")
data["achievements"]={"cases": achievements["cases"] if achievements else None, "exit":exit_code("exact-achievements")}
print(json.dumps(data,ensure_ascii=False))
