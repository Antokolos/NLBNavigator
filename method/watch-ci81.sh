set -eu
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
cd "$root"
api=https://api.github.com/repos/Antokolos/NLBNavigator/actions/runs
id=46732469762
head=a6128e52a4007340db7a436b0c31fc5e9de2a49e
previous=''
while :; do
  if curl -fsS --max-time 15 "$api/$id" -o logs/ci81-run.sample &&
      jq -e --arg head "$head" '.head_sha==$head and .event=="pull_request" and .run_attempt==1 and any(.pull_requests[];.number==81)' logs/ci81-run.sample >/dev/null &&
      curl -fsS --max-time 15 "$api/$id/attempts/1/jobs?per_page=100" -o logs/ci81-jobs.sample; then
    mv -T -- logs/ci81-run.sample logs/ci81-run.json
    mv -T -- logs/ci81-jobs.sample logs/ci81-jobs.json
    line=$(jq -cn --slurpfile run logs/ci81-run.json --slurpfile rows logs/ci81-jobs.json '
      {state:$run[0].status, result:$run[0].conclusion, jobs:$rows[0].total_count,
       success:([$rows[0].jobs[]|select(.conclusion=="success")]|length),
       failures:[$rows[0].jobs[]|select(.conclusion=="failure")|.name],
       running:([$rows[0].jobs[]|select(.status=="in_progress")]|length)}')
    if [ "$line" != "$previous" ]; then
      printf '%s %s\n' "$(date -u +%FT%TZ)" "$line"
      previous=$line
    fi
    if jq -e '.status=="completed"' logs/ci81-run.json >/dev/null; then
      rc=0
      jq -e '.conclusion=="success"' logs/ci81-run.json >/dev/null || rc=1
      printf '%s\n' "$rc" > logs/ci81-watch.exit
      exit "$rc"
    fi
  fi
  sleep 50
done
