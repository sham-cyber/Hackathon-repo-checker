#!/usr/bin/env python3
"""Run the included Harbor tasks with nop and oracle after an explicit prompt."""

from __future__ import annotations

import argparse
import shlex
import shutil
import subprocess
import sys
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parent
EXPORT_ROOT = REPOSITORY_ROOT / "harbor-export"
RUNS_ROOT = REPOSITORY_ROOT / "harbor-runs"
AGENTS = ("nop", "oracle")


def task_packages(export_root: Path = EXPORT_ROOT) -> list[Path]:
    return sorted(
        path
        for path in export_root.iterdir()
        if path.is_dir() and (path / "task.toml").is_file()
    )


def trial_commands(
    packages: list[Path], runs_root: Path = RUNS_ROOT
) -> list[list[str]]:
    commands = []
    for package in packages:
        for agent in AGENTS:
            output = runs_root / f"{package.name}-{agent}"
            commands.append(
                [
                    "harbor",
                    "run",
                    "-p",
                    str(package),
                    "-a",
                    agent,
                    "-k",
                    "1",
                    "-o",
                    str(output),
                    "-y",
                ]
            )
    return commands


def check_prerequisites() -> tuple[bool, str]:
    harbor = shutil.which("harbor")
    docker = shutil.which("docker")
    if not harbor:
        return False, "Harbor was not found. Install Harbor 0.25.x first."
    if not docker:
        return False, "Docker was not found. Install and start Docker first."

    version = subprocess.run(
        [harbor, "--version"], capture_output=True, text=True, check=False
    )
    version_text = (version.stdout + version.stderr).strip()
    if version.returncode != 0 or "0.25" not in version_text:
        return (
            False,
            f"Expected Harbor 0.25.x, but detected {version_text or 'an unknown version'}.",
        )

    docker_check = subprocess.run(
        [docker, "info"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    if docker_check.returncode != 0:
        return False, "Docker is installed but not responding. Start Docker and retry."
    return True, f"Prerequisites ready ({version_text})."


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="show the ten Harbor commands without checking tools or running trials",
    )
    args = parser.parse_args(argv)

    packages = task_packages()
    if not packages:
        print(f"No task packages found in {EXPORT_ROOT}", file=sys.stderr)
        return 2

    commands = trial_commands(packages)
    print(f"Found {len(packages)} task packages; this means {len(commands)} trials.")
    if args.dry_run:
        print("Preview only; no Harbor or Docker commands will run.")
        for command in commands:
            print(shlex.join(command))
        return 0

    ready, message = check_prerequisites()
    print(message)
    if not ready:
        return 2

    print("Expected evidence: nop reward 0.0 and oracle reward 1.0 for each task.")
    print(f"Trial output folders: {RUNS_ROOT}")
    try:
        confirmation = input("Type RUN to start all trials (anything else cancels): ")
    except EOFError:
        confirmation = ""
    if confirmation.strip() != "RUN":
        print("Cancelled. No trials were started.")
        return 0

    failures = 0
    for index, command in enumerate(commands, start=1):
        print(f"\n[{index}/{len(commands)}] {shlex.join(command)}", flush=True)
        result = subprocess.run(command, check=False)
        if result.returncode != 0:
            failures += 1
            print(f"Harbor command returned {result.returncode}.")

    print(f"\nFinished issuing all {len(commands)} commands; command errors: {failures}.")
    print(
        "Open each Harbor result and confirm its reward. This helper does not "
        "infer task validity from process exit codes."
    )
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
