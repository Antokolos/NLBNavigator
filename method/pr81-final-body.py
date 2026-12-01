import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
logs = root / "logs"
files = root / "work"
live = json.loads((logs / "ci81-pr-before-completion-edit.json").read_text())
own = (files / "PR_BODY_1159.published.md").read_text().strip()
assert live["body"].strip() == own, "Описание PR изменилось вне этой сессии"
assert live["draft"] and live["state"] == "open" and live["head"]["sha"] == (
    "1159bade80646125925e2239c3715ecf87a4b0e5")
run = json.loads((logs / "ci81-final-run.json").read_text())
assert run["id"] == 46736210332 and run["status"] == "completed"
status = run["conclusion"]
jobs = json.loads((logs / "ci81-final-jobs.json").read_text())["jobs"]
success = sum(job["conclusion"] == "success" for job in jobs)
ci_ref = (logs / "final-ci-evidence-sha").read_text().strip()
historic = (logs / "historical-ci-verified-evidence-sha").read_text().strip()
control = (logs / "window-id-control-evidence-sha").read_text().strip()
repository = "https://github.com/Antokolos/NLBNavigator"
template = (files / "PR_BODY_1159.template.md").read_text()
old = "Причина исторического тайм-аута xwininfo в CI 46390326571 остаётся неизвестной."
assert template.count(old) == 1
history = (
    "Первичный журнал CI 46390326571 подтвердил вызов `xwininfo -id X`. "
    "На отвечавшем Xvfb тот же аргумент воспроизвёл тайм-аут. Текущий раннер "
    "отклонил результат xdotool до вызова xwininfo. Источник токена `X` "
    "в том запуске остаётся неизвестным. "
    f"[Исторический журнал]({repository}/blob/{historic}/runs/stdout.log) · "
    f"[Локальный контроль]({repository}/blob/{control}/REVIEW_REPORT.md)."
)
result = (
    f"Штатный CI 46736210332 на точном HEAD 1159bad завершился со статусом "
    f"`{status}`, {success}/{len(jobs)} заданий успешны. "
    "Статическое задание выполнило 193 успешных теста, пропустило 21 "
    "и подтвердило каталог из 22 маршрутов. "
    f"[Прогон, попытка 1]({run['html_url']}) · "
    f"[Первичные результаты CI]({repository}/blob/{ci_ref}/REVIEW_REPORT.md)."
)
assert template.count("__CI_RESULT__") == 1
print(template.replace(old, history).replace("__CI_RESULT__", result), end="")
