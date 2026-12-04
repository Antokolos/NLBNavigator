# Эту функцию подключают из проверяемого checkout.
nlb_activate_verified() {
    local mode=$1 repo=$2 prefix=$3 run_root=$4
    shift 4
    (
        source "$scripts/dependencies.lock"
        exec "$PYTHON_HOME/bin/python3" -B "$scripts/common.py" "$mode" "$repo" "$prefix" "$run_root" "$@"
    ) || return
    source "$prefix/activate.sh"
}
