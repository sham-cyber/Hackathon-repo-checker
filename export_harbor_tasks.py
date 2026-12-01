#!/usr/bin/env python3
"""Create a portable ZIP containing the generated Harbor task packages."""

from __future__ import annotations

import argparse
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


REPOSITORY_ROOT = Path(__file__).resolve().parent
DEFAULT_EXPORT_ROOT = REPOSITORY_ROOT / "harbor-export"
DEFAULT_OUTPUT = REPOSITORY_ROOT / "harbor-tasks.zip"
DEFAULT_GUIDE = REPOSITORY_ROOT / "START_HERE.md"


def create_archive(
    export_root: Path,
    output_path: Path,
    guide_path: Path = DEFAULT_GUIDE,
) -> list[str]:
    """Write task folders with their guide to a ZIP and return task IDs."""
    packages = sorted(
        path
        for path in export_root.iterdir()
        if path.is_dir() and (path / "task.toml").is_file()
    )
    if not packages:
        raise ValueError(f"No Harbor task folders found in {export_root}")
    if not guide_path.is_file():
        raise FileNotFoundError(f"Start guide not found: {guide_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output_path, "w", compression=ZIP_DEFLATED) as archive:
        archive.write(guide_path, "harbor-tasks/START_HERE.md")
        for doc_name in ("README.md", "demo.md", "seed-comparison.md", "seed-comparison.json"):
            doc_path = export_root / doc_name
            if doc_path.is_file():
                archive.write(doc_path, f"harbor-tasks/{doc_name}")
        for package in packages:
            for path in sorted(package.rglob("*")):
                if path.is_file():
                    archive.write(
                        path,
                        (Path("harbor-tasks") / package.name / path.relative_to(package)).as_posix(),
                    )
    return [package.name for package in packages]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"where to write the ZIP (default: {DEFAULT_OUTPUT})",
    )
    args = parser.parse_args(argv)

    try:
        task_ids = create_archive(DEFAULT_EXPORT_ROOT, args.output)
    except (FileNotFoundError, ValueError) as error:
        parser.error(str(error))
    print(f"Created {args.output.resolve()}")
    print(f"Included {len(task_ids)} task packages: {', '.join(task_ids)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
