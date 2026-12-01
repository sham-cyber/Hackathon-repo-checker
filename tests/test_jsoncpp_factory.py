from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import run_harbor_trials
from task_factory import harbor_factory, jsoncpp_cli
from task_factory.definitions import BASE_COMMIT, TASKS
from task_factory.jsoncpp_validation import coverage_delta


class JsonCppFactoryTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.target = self.root / "target"
        self.target.mkdir()
        self.profile = {
            "path": str(self.target),
            "commit_sha": BASE_COMMIT,
            "clean": True,
            "matches_blueprint": True,
            "repository_url": harbor_factory.REPOSITORY_URL,
            "target_license": "MIT",
            "task_selection": {
                "status": "supported",
                "capability": "blueprint:jsoncpp-cmake",
                "reason": None,
            },
        }

    def tearDown(self) -> None:
        self.temp.cleanup()

    def generate(self, seed: int, output: Path, mode: str = "selected", log=None) -> dict:
        with (
            patch.object(harbor_factory, "inspect_target", return_value=self.profile),
            patch.object(harbor_factory, "_reference_patch", return_value="diff --git a/x b/x\n"),
            patch.object(
                harbor_factory,
                "_copy_source_archive",
                side_effect=lambda _target, path: path.write_bytes(b"fixture archive"),
            ),
        ):
            return harbor_factory.generate_package(
                self.target,
                output,
                seed,
                seed_mode=mode,
                submission_id="submission",
                log_path=log,
            )

    def test_harbor_five_part_layout_scripts_and_pending_evidence(self) -> None:
        package_dir = self.root / "task"
        result = self.generate(0, package_dir)
        required = [
            "task.toml",
            "instruction.md",
            "environment/Dockerfile",
            "solution/solve.sh",
            "tests/test.sh",
        ]
        for relative in required:
            self.assertTrue((package_dir / relative).is_file(), relative)
        for relative in ("solution/solve.sh", "tests/test.sh"):
            content = (package_dir / relative).read_bytes()
            self.assertNotIn(b"\r", content)
            self.assertTrue(os.access(package_dir / relative, os.X_OK))
        self.assertIn("printf '0\\n' > \"$REWARD_FILE\"", (package_dir / "tests/test.sh").read_text())
        self.assertIn("reward_contract = \"fractional 0.0-1.0", (package_dir / "task.toml").read_text())
        self.assertEqual(result["harbor_status"], "pending")
        self.assertEqual(result["validation"]["status"], "pending")
        self.assertTrue((package_dir / "solution/reference.patch").is_file())

    def test_trial_helper_builds_ten_distinct_commands_for_five_tasks(self) -> None:
        packages = [self.root / f"task-{index}" for index in range(5)]
        commands = run_harbor_trials.trial_commands(packages, self.root / "runs")
        self.assertEqual(len(commands), 10)
        self.assertEqual([command[5] for command in commands], ["nop", "oracle"] * 5)
        self.assertEqual(len({command[3] for command in commands}), 5)
        self.assertTrue(all(command[1] == "run" for command in commands))
        self.assertTrue(all(command[command.index("-k") + 1] == "1" for command in commands))

    def test_harbor_export_contains_five_direct_task_folders(self) -> None:
        repository_root = Path(__file__).resolve().parents[1]
        packages = run_harbor_trials.task_packages(repository_root / "harbor-export")
        self.assertEqual(len(packages), 5)
        self.assertEqual(
            [package.name for package in packages],
            [
                "seed-0-escape-forward-slashes",
                "seed-1-omit-null-object-members",
                "seed-2-configurable-right-margin",
                "seed-3-safe-integer-predicate",
                "seed-4-json-pointer-lookup",
            ],
        )
        for package in packages:
            for relative in (
                "task.toml",
                "instruction.md",
                "environment/Dockerfile",
                "solution/solve.sh",
                "tests/test.sh",
            ):
                self.assertTrue((package / relative).is_file(), f"{package.name}/{relative}")

    def test_seed_selection_is_repeatable_and_varies_across_five_families(self) -> None:
        ids = []
        families = []
        for seed in range(5):
            package = self.generate(seed, self.root / f"task-{seed}")
            ids.append(package["task_id"])
            families.append(package["task_family"])
        self.assertEqual(len(set(ids)), 5)
        self.assertEqual(len(set(families)), 5)
        repeat = self.generate(2, self.root / "repeat")
        self.assertEqual(repeat["task_id"], ids[2])
        self.assertEqual(
            repeat["reference_patch_sha256"],
            json.loads((self.root / "task-2/manifest.json").read_text())["reference_patch_sha256"],
        )

    def test_auto_seed_and_jsonl_record_are_deterministic(self) -> None:
        first = harbor_factory.auto_seed(BASE_COMMIT, "team-17")
        self.assertEqual(first, harbor_factory.auto_seed(BASE_COMMIT, "team-17"))
        self.assertNotEqual(first, harbor_factory.auto_seed(BASE_COMMIT, "team-18"))
        log = self.root / "runs/seed_log.jsonl"
        self.generate(first, self.root / "auto-task", mode="auto", log=log)
        record = json.loads(log.read_text().splitlines()[0])
        self.assertEqual(record["seed_mode"], "auto")
        self.assertEqual(record["seed"], first)
        self.assertEqual(record["commit_sha"], BASE_COMMIT)
        self.assertEqual(record["harbor_status"], "pending")

    def test_reward_wrapper_resets_and_writes_partial_reward_from_native_results(self) -> None:
        package_dir = self.root / "task"
        self.generate(0, package_dir)
        fake_bin = self.root / "fake-bin"
        fake_bin.mkdir()
        workspace = self.root / "workspace"
        workspace.mkdir()
        reward = self.root / "logs/verifier/reward.txt"

        (fake_bin / "cmake").write_text("#!/bin/sh\nexit \"${MOCK_CMAKE_EXIT:-0}\"\n")
        (fake_bin / "ctest").write_text(
            "#!/bin/sh\n"
            "if [ \"${MOCK_CTEST_EXIT:-0}\" -eq 0 ]; then printf '100%% tests passed\\n'; fi\n"
            "exit \"${MOCK_CTEST_EXIT:-0}\"\n"
        )
        (fake_bin / "c++").write_text(
            "#!/bin/sh\n"
            "out=''\n"
            "while [ \"$#\" -gt 0 ]; do\n"
            "  if [ \"$1\" = '-o' ]; then shift; out=\"$1\"; fi\n"
            "  shift\n"
            "done\n"
            "cat > \"$out\" <<'EOF'\n"
            "#!/bin/sh\n"
            "exit \"${MOCK_FEATURE_EXIT:-0}\"\n"
            "EOF\n"
            "chmod +x \"$out\"\n"
        )
        for command in fake_bin.iterdir():
            command.chmod(0o755)

        env = os.environ.copy()
        env.update(
            {
                "PATH": f"{fake_bin}:{env['PATH']}",
                "WORKSPACE_ROOT": str(workspace),
                "TESTS_DIR": str(package_dir / "tests"),
                "HARBOR_REWARD_FILE": str(reward),
            }
        )
        import subprocess

        reward.parent.mkdir(parents=True)
        reward.write_text("0\n")
        passed = subprocess.run(
            ["bash", str(package_dir / "tests/test.sh")],
            env={**env, "MOCK_FEATURE_EXIT": "0"},
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(passed.returncode, 0)
        self.assertEqual(reward.read_text().strip(), "1.0000")

        reward.write_text("1\n")
        failed = subprocess.run(
            ["bash", str(package_dir / "tests/test.sh")],
            env={**env, "MOCK_FEATURE_EXIT": "1"},
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(failed.returncode, 0)
        self.assertEqual(reward.read_text().strip(), "0.0000")

        regression_failed = subprocess.run(
            ["bash", str(package_dir / "tests/test.sh")],
            env={**env, "MOCK_CTEST_EXIT": "1", "MOCK_FEATURE_EXIT": "0"},
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(regression_failed.returncode, 0)
        self.assertEqual(reward.read_text().strip(), "0")

    def test_coverage_delta_and_seed_comparison_are_stable(self) -> None:
        self.assertEqual(coverage_delta(41.5, 57.0), 15.5)
        self.assertEqual(coverage_delta(57.0, 41.5), -15.5)
        self.assertIsNone(coverage_delta(None, 57.0))

        report = self.root / "comparison.md"
        json_report = self.root / "comparison.json"
        entries = []
        for seed, task in enumerate(TASKS[:2]):
            entries.append(
                {
                    "task_id": task.task_id,
                    "title": task.title,
                    "family": task.family,
                    "task_family": task.family,
                    "goal": task.goal,
                    "solution_summary": f"Reference patch adds {task.title.lower()} in {', '.join(task.target_files)}",
                    "seed": seed,
                    "seed_mode": "selected",
                    "target_commit": BASE_COMMIT,
                    "patch_targets": list(task.target_files),
                    "native_test_command": harbor_factory.NATIVE_TEST_COMMAND,
                    "validation": {"status": "pending", "coverage_status": "unsupported"},
                    "harbor_status": "pending",
                }
            )
        with patch.object(
            jsoncpp_cli,
            "_comparison_entry",
            side_effect=lambda _target, seed, _output, _validate: entries[seed],
        ):
            exit_code = jsoncpp_cli._compare(
                SimpleNamespace(
                    target=str(self.target),
                    seeds=[0, 1],
                    out=str(self.root / "compare"),
                    report=str(report),
                    json_report=str(json_report),
                    validate=False,
                    blueprint=None,
                    load_from=None,
                )
            )
        self.assertEqual(exit_code, 0)
        markdown = report.read_text()
        self.assertIn("writer-encoding", markdown)
        self.assertIn("writer-filtering", markdown)
        self.assertEqual(len(json.loads(json_report.read_text())), 2)

        loaded_root = self.root / "load-existing"
        for seed, task in enumerate(TASKS[:2]):
            self.generate(seed, loaded_root / f"seed-{seed}-{task.task_id}")
        loaded_report = self.root / "loaded-comparison.md"
        loaded_json = self.root / "loaded-comparison.json"
        exit_code = jsoncpp_cli._compare(
            SimpleNamespace(
                target=str(self.target),
                seeds=[0, 1],
                out=str(self.root / "unused-output"),
                report=str(loaded_report),
                json_report=str(loaded_json),
                validate=False,
                blueprint=None,
                load_from=str(loaded_root),
            )
        )
        self.assertEqual(exit_code, 0)
        self.assertIn("writer-encoding", loaded_report.read_text())
        self.assertEqual(len(json.loads(loaded_json.read_text())), 2)

    def test_watch_records_each_commit_or_patch_once(self) -> None:
        repo = self.root / "watched-repo"
        repo.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.name", "Factory Test"], check=True)
        subprocess.run(
            ["git", "-C", str(repo), "config", "user.email", "factory-test@example.invalid"],
            check=True,
        )
        source_file = repo / "README.md"
        source_file.write_text("first\n")
        subprocess.run(["git", "-C", str(repo), "add", "README.md"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-qm", "baseline"], check=True)

        args = SimpleNamespace(
            target=str(repo),
            state_file=str(self.root / "watch-state.json"),
            out_root=str(self.root / "watch-output"),
            log=str(self.root / "watch.jsonl"),
            submission_id="demo",
        )
        code, first = jsoncpp_cli._watch_once(args)
        self.assertEqual(code, 0)
        self.assertEqual(first["status"], "unsupported")
        code, repeated = jsoncpp_cli._watch_once(args)
        self.assertEqual(code, 0)
        self.assertEqual(repeated["status"], "unchanged")
        self.assertEqual(len(Path(args.log).read_text().splitlines()), 1)

        source_file.write_text("tracked patch\n")
        code, changed = jsoncpp_cli._watch_once(args)
        self.assertEqual(code, 0)
        self.assertEqual(changed["status"], "unsupported")
        self.assertNotEqual(first["patch_id"], changed["patch_id"])
        self.assertEqual(len(Path(args.log).read_text().splitlines()), 2)


if __name__ == "__main__":
    unittest.main()
