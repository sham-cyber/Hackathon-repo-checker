"""Command-line entry points for the JsonCpp-only example factory."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from .definitions import BASE_COMMIT, TASKS
from .harbor_factory import (
    FactoryError,
    _json_line,
    auto_seed,
    generate_package,
    inspect_target,
    run_git,
)
from .jsoncpp_validation import validate_package


DEFAULT_LOG = Path(__file__).resolve().parents[1] / "runs" / "seed_log.jsonl"


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="task_factory",
        description="Generate and locally validate Harbor tasks for JsonCpp 1.9.8.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    scan = commands.add_parser("scan", help="Inspect a target checkout without modifying it.")
    scan.add_argument("--target", required=True)
    scan.add_argument("--format", choices=("json", "text"), default="json")
    scan.add_argument("--blueprint")

    generate = commands.add_parser("generate", help="Generate one deterministic Harbor task.")
    generate.add_argument("--target", required=True)
    group = generate.add_mutually_exclusive_group()
    group.add_argument("--seed", type=int)
    group.add_argument("--auto-seed", action="store_true")
    generate.add_argument("--seed-mode", choices=("auto", "selected"))
    generate.add_argument("--submission-id", default="")
    generate.add_argument("--out", required=True)
    generate.add_argument("--log", default=str(DEFAULT_LOG))
    generate.add_argument("--blueprint")
    generate.add_argument("--generation-only", action="store_true")

    validate = commands.add_parser("validate", help="Prove baseline-fail/reference-pass locally.")
    validate.add_argument("--target", required=True)
    validate.add_argument("--task", required=True)
    validate.add_argument("--log", default=str(DEFAULT_LOG))

    compare = commands.add_parser("compare", help="Generate a side-by-side seed comparison.")
    compare.add_argument("--target", required=True)
    compare.add_argument("--seeds", nargs="+", type=int, required=True)
    compare.add_argument("--out", required=True)
    compare.add_argument("--report")
    compare.add_argument("--json-report")
    compare.add_argument("--validate", action="store_true")
    compare.add_argument("--blueprint")
    compare.add_argument("--load-from")

    portfolio = commands.add_parser("portfolio", help="Generate the five distinct task families.")
    portfolio.add_argument("--target", required=True)
    portfolio.add_argument("--out", required=True)
    portfolio.add_argument("--validate", action="store_true")
    portfolio.add_argument("--blueprint")

    watch = commands.add_parser("watch", help="Process each new tracked commit/diff once.")
    watch.add_argument("--target", required=True)
    watch.add_argument("--out-root", default=str(Path(__file__).resolve().parents[1] / "runs" / "watch-tasks"))
    watch.add_argument("--log", default=str(DEFAULT_LOG))
    watch.add_argument("--state-file", default=str(Path(__file__).resolve().parents[1] / "runs" / "watch-state.json"))
    watch.add_argument("--submission-id", default="")
    watch.add_argument("--interval", type=float, default=5.0)
    watch.add_argument("--once", action="store_true")

    return parser


def _blueprint_check(path: str | None) -> None:
    if path is not None and not Path(path).expanduser().exists():
        raise FactoryError(f"blueprint path does not exist: {path}")


def _scan(args: argparse.Namespace) -> int:
    _blueprint_check(args.blueprint)
    profile = inspect_target(args.target)
    result = {
        "repository_profile": {
            "provider": "git",
            "repository_url": profile["repository_url"],
            "commit_sha": profile["commit_sha"],
            "clean": profile["clean"],
            "language": "C++",
            "build_system": "CMake",
            "test_runner": "CTest",
            "target_license": profile["target_license"],
            "task_selection": profile["task_selection"],
        },
        "generation_capabilities": (
            ["blueprint:jsoncpp-cmake"]
            if profile["task_selection"]["status"] == "supported"
            else []
        ),
        "target_repo": profile["path"],
    }
    if args.format == "json":
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print(f"Repository: {profile['repository_url']}")
        print(f"Commit: {profile['commit_sha']}")
        print(f"Build/test: CMake / CTest")
        print(f"Task selection: {profile['task_selection']['status']}")
        print(f"Reason: {profile['task_selection']['reason'] or 'JsonCpp blueprint matches.'}")
    return 0


def _seed_for(args: argparse.Namespace, commit_sha: str) -> tuple[str, int]:
    seed_mode = args.seed_mode
    if args.auto_seed:
        if seed_mode not in (None, "auto"):
            raise FactoryError("--auto-seed conflicts with --seed-mode selected")
        seed_mode = "auto"
    elif args.seed is not None:
        if seed_mode not in (None, "selected"):
            raise FactoryError("--seed conflicts with --seed-mode auto")
        seed_mode = "selected"
    elif seed_mode is None:
        raise FactoryError("provide --seed or request --auto-seed")
    if seed_mode == "auto":
        return seed_mode, auto_seed(commit_sha, args.submission_id)
    if args.seed is None:
        raise FactoryError("--seed-mode selected requires an integer --seed")
    return seed_mode, args.seed


def _summary(package: dict, output: Path) -> dict:
    return {
        "task_id": package["task_id"],
        "title": package["title"],
        "task_family": package["task_family"],
        "goal": package["goal"],
        "solution_summary": package["solution_summary"],
        "seed": package["seed"],
        "seed_mode": package["seed_mode"],
        "seed_reference": {"commit_sha": package["target_commit"]},
        "patch_targets": package["patch_targets"],
        "native_test_command": package["native_test_command"],
        "output": str(output.resolve()),
        "validation": package["validation"],
        "harbor_status": package["harbor_status"],
    }


def _generate(args: argparse.Namespace) -> int:
    _blueprint_check(args.blueprint)
    profile = inspect_target(args.target)
    if profile["task_selection"]["status"] != "supported":
        raise FactoryError(profile["task_selection"]["reason"])
    seed_mode, seed = _seed_for(args, profile["commit_sha"])
    log_path = args.log if args.generation_only else None
    package = generate_package(
        target=args.target,
        output=args.out,
        seed=seed,
        seed_mode=seed_mode,
        submission_id=args.submission_id,
        log_path=log_path,
    )
    if not args.generation_only:
        package["validation"] = validate_package(args.target, args.out, args.log)
        package["harbor_status"] = "pending"
    print(json.dumps(_summary(package, Path(args.out)), indent=2, sort_keys=True))
    return 0 if args.generation_only or package["validation"]["status"] == "valid" else 1


def _validate(args: argparse.Namespace) -> int:
    result = validate_package(args.target, args.task, args.log)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["status"] == "valid" else 1


def _comparison_entry(target: str, seed: int, output: Path, validate: bool) -> dict:
    package = generate_package(target, output, seed, seed_mode="selected")
    if validate:
        package["validation"] = validate_package(target, output)
    return package


def _compare(args: argparse.Namespace) -> int:
    _blueprint_check(args.blueprint)
    if len(args.seeds) < 2:
        raise FactoryError("compare requires at least two seeds")
    output_root = Path(args.out).expanduser().resolve()
    if not args.load_from:
        output_root.mkdir(parents=True, exist_ok=True)
    rows = []
    for seed in args.seeds:
        if args.load_from:
            task = TASKS[seed % len(TASKS)]
            load_root = Path(args.load_from).expanduser().resolve()
            package_path = load_root / task.task_id
            manifest_path = package_path / "manifest.json"
            if not manifest_path.is_file():
                package_path = None
                if load_root.is_dir():
                    for candidate in sorted(load_root.iterdir()):
                        candidate_manifest = candidate / "manifest.json"
                        if not candidate.is_dir() or not candidate_manifest.is_file():
                            continue
                        candidate_data = json.loads(candidate_manifest.read_text(encoding="utf-8"))
                        if (
                            candidate_data.get("seed") == seed
                            and candidate_data.get("task_id") == task.task_id
                        ):
                            package_path = candidate
                            manifest_path = candidate_manifest
                            break
                if package_path is None:
                    raise FactoryError(
                        f"no generated package found for seed {seed}: {load_root}"
                    )
            package = json.loads(manifest_path.read_text(encoding="utf-8"))
            if package.get("seed") != seed or package.get("task_id") != task.task_id:
                raise FactoryError(f"loaded package does not match seed {seed}: {package_path}")
        else:
            package = _comparison_entry(
                args.target,
                seed,
                output_root / f"seed-{seed}",
                args.validate,
            )
        rows.append(package)
    cell = lambda value: str(value).replace("|", "\\|").replace("\n", " ")
    markdown = [
        "# Seed comparison",
        "",
        "| Seed | Mode | Task family | Target files | Goal | Reference change | Native test | Preflight | Coverage before → after (Δ pp) | Harbor |",
        "|---:|---|---|---|---|---|---|---|---|---|",
    ]
    for package in rows:
        validation = package["validation"]
        before = validation.get("baseline_coverage_percent")
        after = validation.get("post_patch_coverage_percent")
        delta = validation.get("coverage_delta_percentage_points")
        coverage = (
            f"{before}% → {after}% ({delta:+.2f} pp)"
            if before is not None and after is not None and delta is not None
            else f"{validation.get('coverage_status', 'unsupported')} (n/a → n/a; Δ n/a)"
        )
        markdown.append(
            "| {seed} | {mode} | {family} | {files} | {goal} | {solution} | {native} | {proof} | {coverage} | {harbor} |".format(
                seed=package["seed"],
                mode=package["seed_mode"],
                family=cell(package["task_family"]),
                files=cell(", ".join(package["patch_targets"])),
                goal=cell(package["goal"]),
                solution=cell(package["solution_summary"]),
                native=cell(package["native_test_command"]),
                proof=validation["status"],
                coverage=coverage,
                harbor=package["harbor_status"],
            )
        )
    markdown.extend(
        [
            "",
            "Each row is a distinct task package. Harbor nop/oracle/agent trials remain pending "
            "until explicitly run; this command does not start them.",
            "",
        ]
    )
    report = "\n".join(markdown)
    if args.report:
        report_path = Path(args.report).expanduser().resolve()
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(
            report, encoding="utf-8", newline="\n"
        )
    else:
        print(report)
    if args.json_report:
        json_report_path = Path(args.json_report).expanduser().resolve()
        json_report_path.parent.mkdir(parents=True, exist_ok=True)
        json_report_path.write_text(
            json.dumps(rows, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
            newline="\n",
        )
    return 0 if not args.validate or all(r["validation"]["status"] == "valid" for r in rows) else 1


def _portfolio(args: argparse.Namespace) -> int:
    _blueprint_check(args.blueprint)
    output_root = Path(args.out).expanduser().resolve()
    output_root.mkdir(parents=True, exist_ok=True)
    summaries = []
    for seed, task in enumerate(TASKS):
        package = generate_package(
            args.target,
            output_root / task.task_id,
            seed,
            seed_mode="selected",
        )
        if args.validate:
            package["validation"] = validate_package(args.target, output_root / task.task_id)
        summaries.append(_summary(package, output_root / task.task_id))
    print(json.dumps(summaries, indent=2, sort_keys=True))
    return 0 if not args.validate or all(
        item["validation"]["status"] == "valid" for item in summaries
    ) else 1


def _watch_once(args: argparse.Namespace) -> tuple[int, dict]:
    target = Path(args.target).expanduser().resolve()
    commit_sha = run_git(target, "rev-parse", "HEAD")
    diff = subprocess.run(
        ["git", "-C", str(target), "diff", "--binary", "HEAD"],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    ).stdout
    patch_id = hashlib.sha256(diff).hexdigest()
    fingerprint = hashlib.sha256(commit_sha.encode("ascii") + b"\0" + diff).hexdigest()
    state_path = Path(args.state_file).expanduser().resolve()
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.is_file() else {}
    if state.get("last_fingerprint") == fingerprint:
        return 0, {"status": "unchanged", "commit_sha": commit_sha, "patch_id": patch_id}

    seed = auto_seed(commit_sha, args.submission_id, patch_id)
    output_root = Path(args.out_root).expanduser().resolve()
    output = output_root / f"{fingerprint[:12]}-seed-{seed}"
    timestamp = datetime.now(timezone.utc).isoformat()
    if commit_sha != BASE_COMMIT or diff:
        result = {
            "status": "unsupported",
            "reason": (
                f"This example only accepts a clean checkout at {BASE_COMMIT}; "
                "the new commit or tracked patch needs a reviewed JsonCpp blueprint."
            ),
            "commit_sha": commit_sha,
            "patch_id": patch_id,
            "seed_mode": "auto",
            "seed": seed,
            "harbor_status": "pending",
        }
        record = {
            "timestamp": timestamp,
            "commit_sha": commit_sha,
            "patch_id": patch_id,
            "seed_mode": "auto",
            "seed": seed,
            "task_family": None,
            "target_files": [],
            "baseline_coverage_percent": None,
            "post_patch_coverage_percent": None,
            "coverage_delta_percentage_points": None,
            "validation_status": "unsupported",
            "harbor_status": "pending",
            "reason": result["reason"],
        }
    else:
        if output.is_dir() and (output / "manifest.json").is_file():
            package = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
            if package.get("seed") != seed or package.get("target_commit") != commit_sha:
                raise FactoryError(f"existing watch output does not match input fingerprint: {output}")
        else:
            package = generate_package(
                target,
                output,
                seed,
                seed_mode="auto",
                submission_id=args.submission_id,
            )
        validation = validate_package(target, output)
        result = {
            "status": validation["status"],
            "task_id": package["task_id"],
            "task_family": package["task_family"],
            "target_files": package["patch_targets"],
            "output": str(output),
            "seed_mode": "auto",
            "seed": seed,
            "commit_sha": commit_sha,
            "patch_id": patch_id,
            "validation": validation,
            "harbor_status": "pending",
        }
        record = {
            "timestamp": timestamp,
            "commit_sha": commit_sha,
            "patch_id": patch_id,
            "seed_mode": "auto",
            "seed": seed,
            "task_family": package["task_family"],
            "target_files": package["patch_targets"],
            "baseline_coverage_percent": validation.get("baseline_coverage_percent"),
            "post_patch_coverage_percent": validation.get("post_patch_coverage_percent"),
            "coverage_delta_percentage_points": validation.get("coverage_delta_percentage_points"),
            "validation_status": validation["status"],
            "harbor_status": "pending",
        }
    _json_line(Path(args.log).expanduser().resolve(), record)
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(
        json.dumps(
            {
                "last_fingerprint": fingerprint,
                "commit_sha": commit_sha,
                "patch_id": patch_id,
                "processed_at": timestamp,
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return (0 if result["status"] in {"valid", "unsupported"} else 1), result


def _watch(args: argparse.Namespace) -> int:
    if args.interval < 1:
        raise FactoryError("--interval must be at least 1 second")
    try:
        while True:
            code, result = _watch_once(args)
            print(json.dumps(result, sort_keys=True))
            if args.once:
                return code
            time.sleep(args.interval)
    except KeyboardInterrupt:
        return 0


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "scan":
            return _scan(args)
        if args.command == "generate":
            return _generate(args)
        if args.command == "validate":
            return _validate(args)
        if args.command == "compare":
            return _compare(args)
        if args.command == "portfolio":
            return _portfolio(args)
        if args.command == "watch":
            return _watch(args)
    except (FactoryError, OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"task_factory: error: {exc}", file=sys.stderr)
        return 2
    return 2
