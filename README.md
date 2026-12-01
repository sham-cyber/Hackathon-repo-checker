# JsonCpp Coding Task Factory

Authors: [Muhammad Saad Cheema](https://github.com/saadcheema-6242) and [Sham Ratan Mohite](https://github.com/sham-cyber)
Factory license: Apache-2.0

This branch is a focused Innodata Frontier AI Hackathon 2026 Track 1 example.
It uses a Replit-tested JsonCpp baseline to generate five feature-development
tasks and exports them in Harbor's standard package layout. The selected target
repository is never modified.

> **New here?** Start with [`START_HERE.md`](START_HERE.md). It explains how to
> download the five Harbor task folders, make a ZIP, and run the checks without
> needing to understand the factory code.

## Quick start for the Harbor export

The five ready-made task folders are in `harbor-export/`. To make one portable
ZIP containing those folders and the plain-language guide, run:

```sh
python3 export_harbor_tasks.py
```

This creates `harbor-tasks.zip` in the repository root. To preview the ten
`nop`/`oracle` commands without starting Harbor, run
`python3 run_harbor_trials.py --dry-run`. To run them after installing Harbor
0.25.x and Docker, run `python3 run_harbor_trials.py`; it asks for confirmation
first. Real Harbor rewards must still be checked in each saved trial result.

## Supported target

- Repository: <https://github.com/open-source-parsers/jsoncpp>
- Version: 1.9.8
- Baseline commit: `8519b8381f3c741ad1421f88237b1deda0b11412`
- Target license: MIT
- Language/build/tests: C++ / CMake / CTest

Only a clean checkout at this exact commit is supported. Other repositories or
commits are reported as unsupported rather than assigned a guessed test command.
The pipeline itself is Python standard library code; tasks use JsonCpp's native
C++ toolchain and tests.

## Generated task families

Seeds select deterministically among these distinct features:

1. Configurable escaping of forward slashes in serialized strings and keys.
2. Optional omission of null-valued object members.
3. Configurable pretty-writer right margin.
4. A safe-integer predicate for JSON numeric values.
5. RFC 6901 JSON Pointer lookup for objects and arrays.

Each package contains `task.toml`, `instruction.md`, `environment/Dockerfile`,
`solution/solve.sh`, and executable `tests/test.sh`. It also includes the pinned
source archive, a reference patch, feature tests, `fail_to_pass.json`,
`pass_to_pass.json`, a machine-readable manifest, and a human-readable report.
See `harbor-export/demo.md` and `harbor-export/seed-comparison.md` for the
measured fail-before/pass-after evidence and side-by-side seed report.

## Setup

Install Python 3.11+, Git, CMake, a C++ compiler, and CTest. Clone the target
once and check out the verified commit:

```sh
git clone https://github.com/open-source-parsers/jsoncpp.git ../jsoncpp
git -C ../jsoncpp checkout 8519b8381f3c741ad1421f88237b1deda0b11412
```

From this directory, run the CLI with Python's built-in module runner:

```sh
PYTHONPATH=. python3 -m task_factory --help
```

No model/API calls or credentials are used. Generated task source is archived
from the checked-out commit; runtime verification does not clone the target.
Building the Docker image may need the base image and operating-system packages
to be available locally or from the configured package mirror.

## Commands

Inspect the target:

```sh
PYTHONPATH=. python3 -m task_factory scan --target ../jsoncpp --format json
```

Generate one selected seed. The default command runs local fail-before/pass-after
validation in a disposable temporary clone:

```sh
PYTHONPATH=. python3 -m task_factory generate \
  --target ../jsoncpp --seed-mode selected --seed 0 \
  --out ./harbor-export/escape-forward-slashes
```

Use `--generation-only` to export without local validation. Such a package stays
`pending` and is not described as valid.

Generate the five-task portfolio and a comparison report:

```sh
PYTHONPATH=. python3 -m task_factory portfolio \
  --target ../jsoncpp --out ./runs/portfolio --validate

PYTHONPATH=. python3 -m task_factory compare \
  --target ../jsoncpp --seeds 0 1 2 3 4 \
  --load-from ./harbor-export \
  --out ./runs/compare-packages \
  --report ./harbor-export/seed-comparison.md \
  --json-report ./harbor-export/seed-comparison.json
```

Selected mode requires an explicit integer seed and is exactly repeatable. Auto
mode derives a stable integer from the commit SHA and optional submission ID,
then appends a JSONL record with seed, task, commit, patch digest, coverage
status, and `harbor_status: pending`:

```sh
PYTHONPATH=. python3 -m task_factory generate \
  --target ../jsoncpp --auto-seed --submission-id TEAM-17 \
  --generation-only --out ./runs/auto-team-17 \
  --log ./runs/seed_log.jsonl
```

Watch a checkout once or keep polling it. Each changed commit or tracked diff
gets an idempotent seed-log entry; this JsonCpp example marks revisions beyond
the pinned baseline `unsupported` until a reviewed recipe exists:

```sh
PYTHONPATH=. python3 -m task_factory watch \
  --target ../jsoncpp --once \
  --out-root ./runs/watch-tasks \
  --log ./runs/seed_log.jsonl
```

## Reward and validation contract

The Hackathon-selected reward is partial: feature tests contribute a score from
`0.0` to `1.0`; any upstream regression failure leaves the reward at `0.0`.
`tests/test.sh` creates `/logs/verifier`, resets `reward.txt` to `0` before any
checks, and writes the fractional result only after the native regression suite
passes. Harbor uses the reward file rather than the shell exit code.

Local validation proves both states: before applying the reference patch, the
feature reward must be `0.0` while all upstream CTest targets pass; after
`solution/solve.sh`, the feature reward must be `1.0` and the upstream tests must
still pass. It runs in a temporary clone, leaving the supplied target checkout
unchanged. The baseline currently passes all 3 CTest targets and all 127
JsonCpp internal tests in Replit.

Coverage fields are present in manifests and comparisons. They remain
`unsupported` with null percentages until a native C++ coverage adapter is
configured; no coverage numbers are inferred from passing tests. Harbor and
model-agent trials are opt-in and remain `pending` until actually run.

## Harbor 0.25.x

After installing Harbor 0.25.x and Docker, run each exported task explicitly:

```sh
harbor run -p ./harbor-export/escape-forward-slashes -a nop
harbor run -p ./harbor-export/escape-forward-slashes -a oracle
```

These commands are examples only; this branch does not start Harbor or model
agents automatically. Record real `nop`/`oracle` rewards and any agent trial
trajectories separately before changing a task's Harbor status from `pending`.

## Tests

Run the factory's dependency-free unit tests:

```sh
PYTHONPATH=. python3 -m unittest discover -s tests -v
```
