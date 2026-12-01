set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
cd "$root"
api=https://api.github.com/repos/Antokolos/NLBNavigator/actions/runs
head=1159bade80646125925e2239c3715ecf87a4b0e5
id=
while [[ -z "$id" ]]; do
    if curl -fsS --max-time 15 "$api?event=pull_request&head_sha=$head&per_page=15" -o logs/ci81-final-discovery.json; then
        id=$(jq -r --arg head "$head" '
           [.workflow_runs[]|select(.head_sha==$head and .run_attempt==1
                     and .path==".github/workflows/nlb-sdl-test.yml"
                     and any(.pull_requests[];.number==81))]
           | if length==1 then .[0].id else "" end' logs/ci81-final-discovery.json)
    fi
    if [[ -z "$id" ]]; then sleep 30; fi
done
printf '%s\n' "$id" > logs/ci81-final-id
printf 'https://github.com/Antokolos/NLBNavigator/actions/runs/%s\n' "$id"
previous=''
while :; do
    if curl -fsS --max-time 15 "$api/$id" -o logs/ci81-final-run.sample &&
        jq -e --arg head "$head" '.head_sha==$head and .event=="pull_request" and .run_attempt==1 and any(.pull_requests[];.number==81)' logs/ci81-final-run.sample >/dev/null &&
        curl -fsS --max-time 15 "$api/$id/attempts/1/jobs?per_page=100" -o logs/ci81-final-jobs.sample; then
        mv -T -- logs/ci81-final-run.sample logs/ci81-final-run.json
        mv -T -- logs/ci81-final-jobs.sample logs/ci81-final-jobs.json
        line=$(jq -cn --slurpfile run logs/ci81-final-run.json --slurpfile rows logs/ci81-final-jobs.json '
            {state:$run[0].status,result:$run[0].conclusion,
             jobs:$rows[0].total_count,
             success:([$rows[0].jobs[]|select(.conclusion=="success")]|length),
             running:([$rows[0].jobs[]|select(.status=="in_progress")]|length),
             failed:[$rows[0].jobs[]|select(.conclusion=="failure")|.name]}')
        if [[ "$line" != "$previous" ]]; then
            printf '%s %s\n' "$(date -u +%FT%TZ)" "$line"
            previous=$line
        fi
        if jq -e '.status=="completed"' logs/ci81-final-run.json >/dev/null; then
            rc=0
            jq -e '.conclusion=="success"' logs/ci81-final-run.json >/dev/null || rc=1
            printf '%s\n' "$rc" > logs/ci81-final-watch.exit
            exit "$rc"
        fi
    fi
    sleep 50
done
