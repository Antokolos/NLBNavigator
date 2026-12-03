#!/usr/bin/env bash
# Выполнять изолированную Maven-приёмку утверждённой ревизии NLB.
set -euo pipefail
umask 077
scripts=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
[[ $# == 2 && "$2" =~ ^[a-f0-9]{40}$ ]] || { echo 'Укажите checkout NLB и полный SHA.' >&2; exit 2; }
nlb=$1
ref=$2
repo=${NLB_REPO:-/workspace/NLBNavigator}
prefix=${NLB_CLOUD_ROOT:-/workspace/nlb-cloud/v1}
run_root=${NLB_RUN_ROOT:-/workspace/nlb-cloud/runs}
source "$scripts/activation-guard.sh"
nlb_activate_verified ready-prefix "$repo" "$prefix" "$run_root" "$nlb"
[[ "$NLB_CLOUD_PROFILE" == developer ]] || { echo 'Нужен профиль Developer.' >&2; exit 2; }
common=(python3 -B "$scripts/common.py")
[[ "$(git --no-optional-locks -C "$nlb" rev-parse --show-toplevel)" == "$nlb" &&
   "$(git --no-optional-locks -C "$nlb" rev-parse --verify "$ref^{commit}")" == "$ref" ]]
out=$(bash "$scripts/maintenance.sh" --new-run)
printf 'NLB Maven: %s, SHA %s\n' "$out" "$ref"
mkdir -m 700 -- "$out"/{source,home,m2,tmp,config,cache,state,data}
mkdir -m 700 -p -- "$out"/prefs/{user,system}
git --no-optional-locks -C "$nlb" archive --format=tar --prefix=nlb/ --output="$out/nlb.tar" "$ref"
source_dir=$("${common[@]}" unpack "$out/nlb.tar" "$out/source")
export HOME="$out/home" TMPDIR="$out/tmp" XDG_CONFIG_HOME="$out/config"
export XDG_CACHE_HOME="$out/cache" XDG_STATE_HOME="$out/state" XDG_DATA_HOME="$out/data"
export NLB_TEST_BOOKS="$out/books"
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0
set +e
"${common[@]}" fetch-nlb-books "$NLB_TEST_BOOKS" "$source_dir/tools/player-reference/books.txt" \
    >"$out/books.tsv" 2>"$out/books.log"
rc=$?
set -e
printf 'fetch-books\t%s\n' "$rc" | tee "$out/exit-codes.tsv"
(( rc == 0 )) || exit "$rc"
cp -- "$JAVA_HOME/lib/security/cacerts" "$out/cacerts"
if [[ -n "${CODEX_PROXY_CERT:-}" ]]; then
    [[ -r "$CODEX_PROXY_CERT" ]]
    env -u JAVA_TOOL_OPTIONS -u _JAVA_OPTIONS -u JDK_JAVA_OPTIONS \
        "$JAVA_HOME/bin/keytool" -importcert -noprompt -alias cloud-proxy \
        -file "$CODEX_PROXY_CERT" -keystore "$out/cacerts" -storepass changeit >"$out/keytool.log" 2>&1
elif [[ -n "${HTTPS_PROXY:-}${https_proxy:-}" ]]; then
    echo 'Прокси задан, но отсутствует CA среды CODEX_PROXY_CERT.' >&2
    exit 2
fi
proxy_opts=$(python3 -B "$scripts/maven-profile.py" "$out/settings.xml")
unset JAVA_TOOL_OPTIONS JDK_JAVA_OPTIONS _JAVA_OPTIONS
# Surefire запускает отдельные JVM, которые не наследуют MAVEN_OPTS.
export JAVA_TOOL_OPTIONS="-Duser.home=$HOME -Djava.io.tmpdir=$TMPDIR -Djava.util.prefs.userRoot=$out/prefs/user -Djava.util.prefs.systemRoot=$out/prefs/system"
export MAVEN_OPTS="-Djavax.net.ssl.trustStore=$out/cacerts $proxy_opts"
cd "$source_dir"
rc=0
"$MAVEN_HOME/bin/mvn" -s "$out/settings.xml" -B -ntp -C -U \
    -Dmaven.resolver.transport=wagon -Dmaven.repo.local="$out/m2" package \
    >"$out/maven.log" 2>&1 || rc=$?
printf 'maven-package\t%s\n' "$rc" | tee -a "$out/exit-codes.tsv"
printf 'Журнал Maven: %s\n' "$out/maven.log"
(( rc == 0 )) || exit "$rc"
python3 -B "$scripts/maven-profile.py" --verify-forks "$source_dir" "$out" >"$out/surefire-isolation.log" 2>&1 || rc=$?
printf 'surefire-isolation\t%s\n' "$rc" | tee -a "$out/exit-codes.tsv"
exit "$rc"
