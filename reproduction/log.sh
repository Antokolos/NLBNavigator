run() {
    local name=$1 rc=0
    shift
    printf '%q ' "$@" > "$e/logs/$name.command.txt"
    printf '\n' >> "$e/logs/$name.command.txt"
    "$@" > "$e/logs/$name.stdout" 2> "$e/logs/$name.stderr" || rc=$?
    printf '%s\t%s\n' "$name" "$rc" | tee -a "$e/exit-codes.tsv"
    return "$rc"
}
