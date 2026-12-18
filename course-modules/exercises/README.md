# Exercises

Each module has two: one half way through and one at the end. Every exercise has a check that scores
your work and a worked solution. Try it before you open the solution.

## How to do one

On your computer:

```sh
git switch -c try/m00-mid
docker run --rm -it -v "$PWD:/work" -w /work climate-dev bash
```

Inside the container:

```sh
bash scripts/exercise.sh list
bash scripts/exercise.sh start m00-mid     # prepares the starting point on your branch
bash scripts/exercise.sh check             # scores what you have; run it as often as you like
```

Then read `course-modules/exercises/m00-mid/README.md`.

Module 1 needs a dev container built since ETL was added to `west.yml`.

## Getting it scored in CI

Commit your work, including the `.exercise` file, push the branch to your fork and open a pull
request **into your own fork's `main`**. CI then runs only that exercise's check. GitHub turns
Actions off in new forks, so enable it first on the fork's Actions tab. Do not merge the pull request:
`main` must keep running every check.

To go back to the course code, commit your work and run `git switch main`.

## Solutions

Each folder has `SOLUTION.md` (the walkthrough and the expected result) and `solution.patch` (the
code). To run the solution, start the exercise on a fresh branch and then:

```sh
git apply course-modules/exercises/m00-mid/solution.patch
bash scripts/exercise.sh check
```

The `.patch` files show exactly what is changed, so opening them early spoils the exercise.
