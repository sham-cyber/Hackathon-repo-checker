# Start here: Harbor tasks

This guide is for people who are new to the repository. You do not need to
understand the task-factory code to use the five tasks that are already here.

## Use the task folders directly

The ready-made task folders are in `harbor-export/`. Each folder containing
`task.toml` is one Harbor task. It includes the instructions, Docker setup,
reference solution, and tests.

Folders start with their seed number, so they stay in a predictable order:

| Seed | Folder | Feature |
|---:|---|---|
| 0 | `seed-0-escape-forward-slashes` | Configure slash escaping |
| 1 | `seed-1-omit-null-object-members` | Omit null object members |
| 2 | `seed-2-configurable-right-margin` | Configure pretty-print width |
| 3 | `seed-3-safe-integer-predicate` | Check safe integer values |
| 4 | `seed-4-json-pointer-lookup` | Look up values by JSON Pointer |

You do not need to export, zip, or unzip the task folders. Get the repository
onto a computer where Harbor and Docker are installed, then open a terminal in
the repository folder. If you use Git, the one-time download command is:

```sh
git clone https://github.com/sham-cyber/Hackathon-repo-checker.git
cd Hackathon-repo-checker
```

## Run one task

Replace the folder name below with any task folder in `harbor-export/`:

```sh
harbor run -p ./harbor-export/seed-0-escape-forward-slashes -a nop -k 1
harbor run -p ./harbor-export/seed-0-escape-forward-slashes -a oracle -k 1
```

The `-p` value points Harbor directly to the task folder. You do not upload or
copy each task separately.

## Run all five tasks

This repository includes a helper that runs both checks for all five folders
(10 trials total). You need Harbor 0.25.x and Docker installed and running.
Python 3 is needed for the helper; no AI account or model API key is required.

Preview the commands first. This does not start trials:

```sh
python3 run_harbor_trials.py --dry-run
```

Then run the checks:

```sh
python3 run_harbor_trials.py
```

Windows users can run these commands from WSL with Docker Desktop running. The
helper checks Harbor and Docker, shows what it will do, and waits for you to
type `RUN`. Anything else cancels. Results are saved under `harbor-runs/`. It
does not start model-agent runs.

For every task, open the saved Harbor result and check:

- `nop` reward should be `0.0`.
- `oracle` reward should be `1.0`.

Do not count a shell command finishing as proof of the reward. The existing
`harbor-export/demo.md` records local checks, not real Harbor trials. The
Harbor status stays pending until actual Harbor results are available.

## Make a short demo video

If the submission asks for a video, one walkthrough is usually enough unless
the rules say otherwise:

1. Show the five task folders in `harbor-export/`.
2. Preview the commands, then run the helper.
3. Show the actual `nop` and `oracle` rewards in the saved results.
4. Keep task names and results visible so reviewers can match them.

Do not imply that a trial ran if it did not, or edit the evidence to hide a
failure.
