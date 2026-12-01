"""Fail-before/pass-after local validation in a disposable Git checkout."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from .definitions import BASE_COMMIT
from .harbor_factory import FactoryError, _json_line, inspect_target


def coverage_delta(baseline: float | None, post_patch: float | None) -> float | None:
    if baseline is None or post_patch is None:
        return None
    return round(post_patch - baseline, 2)


def _command(command: list[str], cwd: Path, env: dict[str, str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        command,
        cwd=cwd,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
    )


def _reward(path: Path) -> float | None:
    try:
        value = float(path.read_text(encoding="utf-8").strip())
        return value if 0.0 <= value <= 1.0 else None
    except (OSError, ValueError):
        return None


def _tool_version(command: str) -> str | None:
    executable = shutil.which(command)
    if not executable:
        return None
    result = subprocess.run(
        [executable, "--version"],
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    return result.stdout.splitlines()[0].strip() if result.stdout else None


def validate_package(
    target: str | Path,
    package: str | Path,
    log_path: str | Path | None = None,
) -> dict:
    target_path = Path(target).expanduser().resolve()
    package_path = Path(package).expanduser().resolve()
    manifest_path = package_path / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    profile = inspect_target(target_path)
    if profile["task_selection"]["status"] != "supported":
        raise FactoryError(profile["task_selection"]["reason"])
    if manifest["target_commit"] != BASE_COMMIT:
        raise FactoryError("task package baseline does not match the supported JsonCpp commit")
    missing = [
        item
        for item in ("task.toml", "instruction.md", "environment/Dockerfile",
                     "solution/solve.sh", "tests/test.sh")
        if not (package_path / item).is_file()
    ]
    if missing:
        raise FactoryError(f"Harbor package is missing required files: {', '.join(missing)}")
    if not shutil.which("cmake") or not shutil.which("c++") or not shutil.which("ctest"):
        result = {
            "status": "unsupported",
            "reason": "CMake, C++ compiler, or CTest is unavailable in this environment.",
            "baseline_reward": None,
            "reference_reward": None,
            "baseline_coverage_percent": None,
            "post_patch_coverage_percent": None,
            "coverage_delta_percentage_points": coverage_delta(None, None),
            "coverage_status": "unsupported",
            "toolchain": {
                name: _tool_version(name) for name in ("cmake", "c++", "ctest", "python3")
            },
            "commands": [],
        }
        manifest["validation"] = result
        manifest["harbor_status"] = "pending"
        manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return result

    with tempfile.TemporaryDirectory(prefix="jsoncpp-local-validation-") as temp:
        checkout = Path(temp) / "repo"
        clone = subprocess.run(
            ["git", "clone", "--quiet", "--shared", str(target_path), str(checkout)],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        if clone.returncode:
            raise FactoryError(clone.stderr.strip() or "could not create isolated validation checkout")
        subprocess.run(
            ["git", "-C", str(checkout), "checkout", "--quiet", "--detach", BASE_COMMIT],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        reward_path = Path(temp) / "verifier" / "reward.txt"
        env = os.environ.copy()
        env.update(
            {
                "WORKSPACE_ROOT": str(checkout),
                "TESTS_DIR": str(package_path / "tests"),
                "HARBOR_REWARD_FILE": str(reward_path),
            }
        )
        test_command = ["bash", str(package_path / "tests/test.sh")]
        start = time.monotonic()
        baseline = _command(test_command, checkout, env)
        baseline_seconds = round(time.monotonic() - start, 3)
        baseline_reward = _reward(reward_path)

        solution_env = env.copy()
        solution_env["SOLUTION_DIR"] = str(package_path / "solution")
        solution_command = ["bash", str(package_path / "solution/solve.sh")]
        start = time.monotonic()
        solution_result = _command(solution_command, checkout, solution_env)
        solution_seconds = round(time.monotonic() - start, 3)
        if solution_result.returncode:
            post = None
            post_seconds = 0.0
            post_output = solution_result.stdout
        else:
            start = time.monotonic()
            post = _command(test_command, checkout, env)
            post_seconds = round(time.monotonic() - start, 3)
            post_output = post.stdout
        reference_reward = _reward(reward_path)

        baseline_regressions_passed = "100% tests passed" in baseline.stdout
        post_regressions_passed = post is not None and "100% tests passed" in post.stdout
        expected_baseline = baseline_reward == 0.0 and baseline_regressions_passed
        expected_reference = reference_reward == 1.0 and post_regressions_passed
        is_valid = (
            baseline.returncode == 0
            and solution_result.returncode == 0
            and post is not None
            and post.returncode == 0
            and expected_baseline
            and expected_reference
        )
        commands = [
            {
                "phase": "baseline",
                "command": "WORKSPACE_ROOT=<isolated checkout> TESTS_DIR=<package>/tests HARBOR_REWARD_FILE=<temp>/reward.txt bash tests/test.sh",
                "exit_code": baseline.returncode,
                "reward": baseline_reward,
                "seconds": baseline_seconds,
            },
            {
                "phase": "reference",
                "command": "WORKSPACE_ROOT=<isolated checkout> SOLUTION_DIR=<package>/solution bash solution/solve.sh",
                "exit_code": solution_result.returncode,
                "seconds": solution_seconds,
            },
            {
                "phase": "post_patch",
                "command": "WORKSPACE_ROOT=<isolated checkout> TESTS_DIR=<package>/tests HARBOR_REWARD_FILE=<temp>/reward.txt bash tests/test.sh",
                "exit_code": post.returncode if post else None,
                "reward": reference_reward,
                "seconds": post_seconds,
            },
        ]
        result = {
            "status": "valid" if is_valid else "invalid",
            "reason": None
            if is_valid
            else "Baseline must score 0 with regressions passing, and the reference must score 1.",
            "baseline_reward": baseline_reward,
            "reference_reward": reference_reward,
            "baseline_regressions_passed": baseline_regressions_passed,
            "post_patch_regressions_passed": post_regressions_passed,
            "baseline_coverage_percent": None,
            "post_patch_coverage_percent": None,
            "coverage_delta_percentage_points": coverage_delta(None, None),
            "coverage_status": "unsupported",
            "coverage_reason": "No native gcovr adapter is configured in this build.",
            "patched_lines_exercised": None,
            "patched_behavior_exercised": expected_reference,
            "toolchain": {
                name: _tool_version(name) for name in ("cmake", "c++", "ctest", "python3")
            },
            "commands": commands,
            "exact_native_command": (
                "cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DJSONCPP_WITH_TESTS=ON && "
                "cmake --build build --parallel 2 && "
                "ctest --test-dir build --output-on-failure && "
                "c++ -std=c++11 -Iinclude tests/feature_test.cpp -Lbuild/lib -ljsoncpp"
            ),
            "baseline_output_tail": baseline.stdout[-4000:],
            "reference_output_tail": solution_result.stdout[-2000:],
            "post_patch_output_tail": post_output[-4000:],
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }

    manifest["validation"] = result
    manifest["harbor_status"] = "pending"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    report_path = package_path / "run-report.md"
    report_path.write_text(
        f"""# Run report: {manifest['title']}

- Local validation: **{result['status']}**
- Baseline reward: `{result['baseline_reward']}`
- Reference reward: `{result['reference_reward']}`
- Baseline regressions passed: `{result['baseline_regressions_passed']}`
- Post-patch regressions passed: `{result['post_patch_regressions_passed']}`
- Coverage: `unsupported` — {result['coverage_reason']}
- Toolchain: {", ".join(f"{name}={version}" for name, version in result["toolchain"].items() if version)}
- Baseline check time: `{result['commands'][0]['seconds']}` seconds
- Post-patch check time: `{result['commands'][2]['seconds']}` seconds
- Harbor nop/oracle/agent trials: `pending` (not started)
- Target commit: `{BASE_COMMIT}`
- Target files: {", ".join(f"`{path}`" for path in manifest['patch_targets'])}

## Commands

```sh
{result['exact_native_command']}
```

The validation ran in a disposable clone of the target repository. It did not
modify the target checkout. A task is marked valid only when baseline reward is
0, upstream regressions pass, and the reference implementation scores 1.
""",
        encoding="utf-8",
        newline="\n",
    )
    if log_path is not None and manifest.get("seed_mode") == "auto":
        _json_line(
            Path(log_path).expanduser().resolve(),
            {
                "timestamp": result["generated_at"],
                "commit_sha": BASE_COMMIT,
                "patch_id": manifest["reference_patch_sha256"],
                "seed_mode": manifest["seed_mode"],
                "seed": manifest["seed"],
                "task_family": manifest["task_family"],
                "task_id": manifest["task_id"],
                "target_files": manifest["patch_targets"],
                "baseline_coverage_percent": result["baseline_coverage_percent"],
                "post_patch_coverage_percent": result["post_patch_coverage_percent"],
                "coverage_delta_percentage_points": result["coverage_delta_percentage_points"],
                "validation_status": result["status"],
                "harbor_status": "pending",
            },
        )
    return result
