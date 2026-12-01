"""Build self-contained Harbor packages for the pinned JsonCpp baseline."""

from __future__ import annotations

import gzip
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from .definitions import BASE_COMMIT, REPOSITORY_URL, TARGET_LICENSE, TASKS, TASKS_BY_ID
from .restart_solutions import apply_solution


NATIVE_TEST_COMMAND = (
    "cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DJSONCPP_WITH_TESTS=ON; "
    "cmake --build build --parallel 2; "
    "ctest --test-dir build --output-on-failure; "
    "compile tests/feature_test.cpp and run every fail_to_pass case"
)


class FactoryError(RuntimeError):
    pass


def run_git(target: Path, *args: str, check: bool = True) -> str:
    result = subprocess.run(
        ["git", "-C", str(target), *args],
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if check and result.returncode:
        raise FactoryError(result.stderr.strip() or f"git {' '.join(args)} failed")
    return result.stdout.strip()


def inspect_target(target: str | Path) -> dict:
    root = Path(target).expanduser().resolve()
    if not (root / ".git").exists() and not (root / ".git").is_file():
        raise FactoryError(f"target is not a Git checkout: {root}")
    commit = run_git(root, "rev-parse", "HEAD")
    clean = not run_git(root, "status", "--porcelain", "--untracked-files=no")
    matches = (
        commit == BASE_COMMIT
        and (root / "CMakeLists.txt").is_file()
        and (root / "src/lib_json/json_writer.cpp").is_file()
        and (root / "include/json/value.h").is_file()
    )
    remote = run_git(root, "remote", "get-url", "origin", check=False)
    if "github.com/open-source-parsers/jsoncpp" not in remote.lower():
        remote = REPOSITORY_URL
    return {
        "path": str(root),
        "commit_sha": commit,
        "clean": clean,
        "matches_blueprint": matches,
        "repository_url": remote or REPOSITORY_URL,
        "target_license": TARGET_LICENSE,
        "task_selection": {
            "status": "supported" if matches and clean else "unsupported",
            "capability": "blueprint:jsoncpp-cmake" if matches and clean else None,
            "reason": None
            if matches and clean
            else (
                f"Expected clean JsonCpp baseline {BASE_COMMIT}; "
                f"found commit {commit} (clean={clean})."
            ),
        },
    }


def auto_seed(commit_sha: str, submission_id: str = "", patch_id: str = "") -> int:
    material = f"{commit_sha}\0{patch_id}\0{submission_id}".encode("utf-8")
    return int.from_bytes(hashlib.sha256(material).digest()[:8], "big")


def _json_line(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(record, sort_keys=True) + "\n")


def _write(path: Path, content: str, executable: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    normalized = content.replace("\r\n", "\n").replace("\r", "\n")
    path.write_text(normalized, encoding="utf-8", newline="\n")
    if executable:
        path.chmod(0o755)


def _copy_source_archive(target: Path, destination: Path) -> None:
    result = subprocess.run(
        ["git", "-C", str(target), "archive", "--format=tar", f"--prefix=jsoncpp/", BASE_COMMIT],
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if result.returncode:
        raise FactoryError(result.stderr.decode("utf-8", "replace").strip())
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(gzip.compress(result.stdout, compresslevel=9, mtime=0))


def _reference_patch(target: Path, task_id: str) -> str:
    with tempfile.TemporaryDirectory(prefix="jsoncpp-task-patch-") as temp:
        checkout = Path(temp) / "repo"
        clone = subprocess.run(
            ["git", "clone", "--quiet", "--shared", str(target), str(checkout)],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        if clone.returncode:
            raise FactoryError(clone.stderr.strip() or "could not create isolated patch checkout")
        subprocess.run(
            ["git", "-C", str(checkout), "checkout", "--quiet", "--detach", BASE_COMMIT],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        apply_solution(task_id, checkout)
        patch = subprocess.run(
            ["git", "-C", str(checkout), "diff", "--binary", "--no-ext-diff", "HEAD"],
            check=True,
            stdout=subprocess.PIPE,
        ).stdout.decode("utf-8")
        if not patch.strip():
            raise FactoryError(f"reference solution for {task_id} produced an empty patch")
        check = subprocess.run(
            ["git", "-C", str(checkout), "diff", "--check"],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        if check.returncode:
            raise FactoryError(check.stderr.strip() or "reference patch has whitespace errors")
        return patch


def _dockerfile() -> str:
    return f'''FROM debian:bookworm-slim
ARG DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \\
    build-essential cmake ca-certificates git \\
    && rm -rf /var/lib/apt/lists/*
WORKDIR /workspace
COPY source.tar.gz /tmp/source.tar.gz
RUN tar -xzf /tmp/source.tar.gz -C /workspace --strip-components=1 \\
    && rm /tmp/source.tar.gz \\
    && cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DJSONCPP_WITH_TESTS=ON \\
    && cmake --build build --parallel 2
ENV WORKSPACE_ROOT=/workspace
CMD ["/bin/bash"]
'''


def _test_script(test_cases: tuple[tuple[str, str], ...]) -> str:
    case_names = " ".join(name for name, _ in test_cases)
    return f'''#!/usr/bin/env bash
set -uo pipefail

WORKSPACE_ROOT="${{WORKSPACE_ROOT:-/workspace}}"
TESTS_DIR="${{TESTS_DIR:-/tests}}"
REWARD_FILE="${{HARBOR_REWARD_FILE:-/logs/verifier/reward.txt}}"
mkdir -p "$(dirname "$REWARD_FILE")"
printf '0\\n' > "$REWARD_FILE"

cd "$WORKSPACE_ROOT" || exit 0
if ! cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DJSONCPP_WITH_TESTS=ON; then
  echo "Environment preflight failed during CMake configure."
  exit 0
fi
if ! cmake --build build --parallel 2; then
  echo "Environment preflight failed during build."
  exit 0
fi
if ! ctest --test-dir build --output-on-failure; then
  echo "Upstream regression suite failed; reward remains 0."
  exit 0
fi

FEATURE_BIN="$(mktemp)"
trap 'rm -f "$FEATURE_BIN"' EXIT
if ! c++ -std=c++11 -I"$WORKSPACE_ROOT/include" \\
    "$TESTS_DIR/feature_test.cpp" -L"$WORKSPACE_ROOT/build/lib" \\
    -Wl,-rpath,"$WORKSPACE_ROOT/build/lib" -ljsoncpp -o "$FEATURE_BIN"; then
  echo "Feature tests did not compile; reward remains 0."
  exit 0
fi

passed=0
total=0
for case_name in {case_names}; do
  total=$((total + 1))
  if "$FEATURE_BIN" "$case_name"; then
    passed=$((passed + 1))
    echo "PASS $case_name"
  else
    echo "FAIL $case_name"
  fi
done
if [ "$total" -gt 0 ]; then
  score="$(awk -v passed="$passed" -v total="$total" 'BEGIN {{ printf "%.4f", passed / total }}')"
  printf '%s\\n' "$score" > "$REWARD_FILE"
  echo "Feature score: $passed/$total = $score"
fi
'''


def _task_toml(task, seed: int, seed_mode: str) -> str:
    files = ", ".join(json.dumps(path) for path in task.target_files)
    return f'''schema_version = "1.4"

[task]
name = "innodata-jsoncpp/{task.task_id}"
description = {json.dumps(task.title)}
authors = [
  {{ name = "Muhammad Saad Cheema" }},
  {{ name = "Sham Ratan Mohite" }},
]

[metadata]
category = "programming"
task_family = {json.dumps(task.family)}
repository_url = {json.dumps(REPOSITORY_URL)}
base_commit = {json.dumps(BASE_COMMIT)}
target_license = {json.dumps(TARGET_LICENSE)}
target_files = [{files}]
seed = {seed}
seed_mode = {json.dumps(seed_mode)}
reward_contract = "fractional 0.0-1.0; upstream regressions must pass"

[environment]
workdir = "/workspace"
network_mode = "no-network"
cpus = 2
memory_mb = 4096
storage_mb = 8192

[agent]
timeout_sec = 1800

[verifier]
timeout_sec = 600
'''


def generate_package(
    target: str | Path,
    output: str | Path,
    seed: int,
    seed_mode: str = "selected",
    submission_id: str = "",
    log_path: str | Path | None = None,
) -> dict:
    target_path = Path(target).expanduser().resolve()
    profile = inspect_target(target_path)
    if profile["task_selection"]["status"] != "supported":
        raise FactoryError(profile["task_selection"]["reason"])
    if seed_mode not in {"auto", "selected"}:
        raise FactoryError("seed_mode must be 'auto' or 'selected'")
    task = TASKS[seed % len(TASKS)]
    output_path = Path(output).expanduser().resolve()
    if output_path.exists() and any(output_path.iterdir()):
        raise FactoryError(f"output directory is not empty: {output_path}")
    output_path.mkdir(parents=True, exist_ok=True)

    patch = _reference_patch(target_path, task.task_id)
    _write(output_path / "instruction.md", f"""# {task.title}

## Repository baseline

- Repository: {REPOSITORY_URL}
- Commit: `{BASE_COMMIT}`
- License: {TARGET_LICENSE}

## Goal

{task.goal}

## Requirements

- Keep existing public behavior unless the requested setting/API is used.
- Add tests for the listed behavior and preserve all upstream regression tests.
- Do not add external runtime services, credentials, or network-dependent tests.
- The verifier gives partial credit only for passing feature cases after all upstream regression tests pass.

## Verification

Run the native test command:

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DJSONCPP_WITH_TESTS=ON
cmake --build build --parallel 2
ctest --test-dir build --output-on-failure
```

The Harbor verifier also compiles `tests/feature_test.cpp` and runs the cases in
`tests/fail_to_pass.json`. Do not change the test contract or reward file.
""")
    _write(output_path / "task.toml", _task_toml(task, seed, seed_mode))
    _write(output_path / "environment/Dockerfile", _dockerfile())
    _copy_source_archive(target_path, output_path / "environment/source.tar.gz")
    _write(output_path / "solution/reference.patch", patch)
    _write(
        output_path / "solution/solve.sh",
        """#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_ROOT="${WORKSPACE_ROOT:-/workspace}"
SOLUTION_DIR="${SOLUTION_DIR:-/solution}"
cd "$WORKSPACE_ROOT"
git apply --check "$SOLUTION_DIR/reference.patch"
git apply "$SOLUTION_DIR/reference.patch"
""",
        executable=True,
    )
    _write(
        output_path / "tests/test.sh",
        _test_script(task.test_cases),
        executable=True,
    )
    _write(output_path / "tests/feature_test.cpp", task.feature_test_cpp)
    _write(
        output_path / "tests/fail_to_pass.json",
        json.dumps(
            {
                "tests": [
                    {"id": name, "description": description}
                    for name, description in task.test_cases
                ]
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
    )
    _write(
        output_path / "tests/pass_to_pass.json",
        json.dumps(
            {
                "tests": [
                    {"command": "ctest --test-dir build --output-on-failure"}
                ],
                "description": "All three upstream JsonCpp CTest targets must continue to pass.",
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
    )

    generated_at = datetime.now(timezone.utc).isoformat()
    task_record = {
        "task_id": task.task_id,
        "title": task.title,
        "family": task.family,
        "task_family": task.family,
        "goal": task.goal,
        "seed": seed,
        "seed_mode": seed_mode,
        "target_commit": BASE_COMMIT,
        "repository_url": REPOSITORY_URL,
        "patch_targets": list(task.target_files),
        "solution_summary": (
            f"{task.title}; touches "
            + ", ".join(task.target_files)
        ),
        "native_test_command": NATIVE_TEST_COMMAND,
    }
    manifest = {
        **task_record,
        "generated_at": generated_at,
        "target_license": TARGET_LICENSE,
        "validation": {
            "status": "pending",
            "baseline_reward": None,
            "reference_reward": None,
            "baseline_coverage_percent": None,
            "post_patch_coverage_percent": None,
            "coverage_delta_percentage_points": None,
            "coverage_status": "unsupported",
            "coverage_reason": "No native gcovr adapter is configured in this build.",
            "patched_lines_exercised": None,
            "patched_behavior_exercised": None,
        },
        "harbor_status": "pending",
        "model_agent_status": "not_requested",
        "reference_patch_sha256": hashlib.sha256(patch.encode("utf-8")).hexdigest(),
    }
    _write(output_path / "manifest.json", json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    _write(
        output_path / "task.json",
        json.dumps(task_record, indent=2, sort_keys=True) + "\n",
    )
    _write(
        output_path / "run-report.md",
        f"""# Run report: {task.title}

- Seed: `{seed}` ({seed_mode})
- Target commit: `{BASE_COMMIT}`
- Task family: `{task.family}`
- Modified files: {", ".join(f"`{path}`" for path in task.target_files)}
- Native test command: `{NATIVE_TEST_COMMAND}`
- Local validation: pending (run `python3 -m task_factory validate`)
- Coverage: unsupported until a native coverage adapter is available
- Harbor nop/oracle/agent trials: pending; no Harbor or model-agent run was started
- Reference patch SHA-256: `{manifest["reference_patch_sha256"]}`

The generated package is not marked valid until baseline and reference checks run.
""",
    )
    if log_path is not None and seed_mode == "auto":
        _json_line(
            Path(log_path).expanduser().resolve(),
            {
                "timestamp": generated_at,
                "commit_sha": BASE_COMMIT,
                "patch_id": manifest["reference_patch_sha256"],
                "seed_mode": seed_mode,
                "seed": seed,
                "task_family": task.family,
                "task_id": task.task_id,
                "target_files": list(task.target_files),
                "baseline_coverage_percent": None,
                "post_patch_coverage_percent": None,
                "coverage_delta_percentage_points": None,
                "harbor_status": "pending",
            },
        )
    return {**manifest, "output": str(output_path)}
