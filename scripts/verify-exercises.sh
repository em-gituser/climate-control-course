#!/usr/bin/env bash
# Every exercise must fail its check at the starting point and pass it with its solution.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
copy=""
trap 'rm -rf "$copy"' EXIT

for dir in course-modules/exercises/m*/; do
    id=$(basename "$dir")
    copy=$(mktemp -d)
    cp -r app lib plant sim scripts tests "$copy"
    mkdir "$copy/course-modules"
    cp -r course-modules/exercises "$copy/course-modules/"
    cd "$copy"
    bash scripts/exercise.sh start "$id" > /dev/null

    status=0
    bash scripts/exercise.sh check > start.log 2>&1 || status=$?
    if [[ $status != 10 ]]; then
        cat start.log
        echo "$id: the starting point should fail the check, but it exited with $status" >&2
        exit 1
    fi
    echo "$id start:    $(tail -n 1 start.log)"

    git apply "course-modules/exercises/$id/solution.patch"
    bash scripts/exercise.sh check > solution.log 2>&1 || {
        cat solution.log
        echo "$id: the solution does not pass" >&2
        exit 1
    }
    echo "$id solution: $(tail -n 1 solution.log)"

    cd "$root"
    rm -rf "$copy"
done
