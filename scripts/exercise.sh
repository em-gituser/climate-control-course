#!/usr/bin/env bash
# Start and check the course exercises.
#   scripts/exercise.sh list
#   scripts/exercise.sh start m00-end     (on a branch of your own)
#   scripts/exercise.sh check [m00-end]
set -euo pipefail
cd "$(dirname "$0")/.."
exercises=course-modules/exercises

usage() { echo "usage: scripts/exercise.sh list | start <id> | check [<id>]" >&2; exit 2; }

known() {
    [[ $1 =~ ^m[0-9]{2}(-mid|-end)$ && -d $exercises/$1 ]] || {
        echo "unknown exercise '$1', see: scripts/exercise.sh list" >&2
        exit 2
    }
}

case ${1:-} in
list)
    for dir in "$exercises"/m*/; do
        id=$(basename "$dir")
        echo "$id  $(head -n 1 "$dir/README.md" | sed 's/^# //')"
    done
    ;;
start)
    id=${2:-}
    known "$id"
    if [[ -f .exercise ]]; then
        echo "this branch already holds $(cat .exercise); switch to a fresh branch first" >&2
        exit 2
    fi
    if [[ $(git branch --show-current 2>/dev/null || true) == main ]]; then
        echo "make a branch first: git switch -c try/$id" >&2
        exit 2
    fi
    if [[ -f $exercises/$id/start.patch ]]; then
        git apply "$exercises/$id/start.patch"
    fi
    echo "$id" > .exercise
    echo "Started $id. The task is in $exercises/$id/README.md"
    ;;
check)
    id=${2:-$(cat .exercise 2>/dev/null || true)}
    [[ -n $id ]] || usage
    known "$id"
    mkdir -p build-sim/exercise
    bash scripts/build-plant.sh > build-sim/exercise/plant.log 2>&1 || {
        cat build-sim/exercise/plant.log >&2
        exit 1
    }
    exec python3 "$exercises/$id/check.py"
    ;;
*)
    usage
    ;;
esac
