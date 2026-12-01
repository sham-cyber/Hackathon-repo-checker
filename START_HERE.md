# Start here: Harbor tasks

This guide is for people who are new to the repository. You do not need to
understand the task-factory code to use the five tasks that are already here.

## Find or download the tasks

The ready-made task folders are in `harbor-export/`. Each folder containing
`task.toml` is one Harbor task. It includes the instructions, Docker setup,
reference solution, and tests.

On GitHub, you can click **Code > Download ZIP**, extract the downloaded file,
and open `harbor-export/`.

If you have already downloaded or cloned the repository and want a smaller ZIP
containing only the Harbor tasks and their guide, run this from the repository
root:

```sh
python3 export_harbor_tasks.py
```

Windows users can usually replace `python3` with `py`. The file
`harbor-tasks.zip` will be created in the repository root. Making the ZIP does
not run Harbor.

## Run the checks

You need Harbor 0.25.x and Docker installed and running. Python 3 is needed for
the helper, but no AI account or model API key is required for these checks.

First preview the commands. This does not start trials:

```sh
python3 run_harbor_trials.py --dry-run
```

Then run all five tasks with both `nop` and `oracle` (10 trials total):

```sh
python3 run_harbor_trials.py
```

The helper checks Harbor and Docker, shows what it will do, and waits for you
to type `RUN`. Anything else cancels. Results are saved under `harbor-runs/`.
It does not start model-agent runs.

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
