#!/usr/bin/env python3
"""Sync documentation files into their APM skill package copies.

Reads .github/docs-to-skills-map.yml, and for each {from, to} pair copies
`from` over `to` whenever their contents differ. Writes `changed` and
`summary` to $GITHUB_OUTPUT so the workflow can decide whether to open a PR.
"""
import filecmp
import os
import shutil
import sys
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
MAP_FILE = REPO_ROOT / ".github" / "docs-to-skills-map.yml"


def load_mappings() -> list[dict]:
    with open(MAP_FILE, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    mappings = data.get("mappings", [])
    if not mappings:
        print(f"No mappings found in {MAP_FILE}", file=sys.stderr)
    return mappings


def write_output(name: str, value: str) -> None:
    gh_output = os.environ.get("GITHUB_OUTPUT")
    if not gh_output:
        print(f"{name}={value}")
        return
    with open(gh_output, "a", encoding="utf-8") as f:
        if "\n" in value:
            delimiter = "EOF_SYNC_OUTPUT"
            f.write(f"{name}<<{delimiter}\n{value}\n{delimiter}\n")
        else:
            f.write(f"{name}={value}\n")


def main() -> None:
    mappings = load_mappings()
    updated: list[str] = []
    missing_sources: list[str] = []

    for entry in mappings:
        src = REPO_ROOT / entry["from"]
        dst = REPO_ROOT / entry["to"]

        if not src.is_file():
            missing_sources.append(str(entry["from"]))
            continue

        dst.parent.mkdir(parents=True, exist_ok=True)

        if not dst.is_file() or not filecmp.cmp(src, dst, shallow=False):
            shutil.copyfile(src, dst)
            updated.append(f"- `{entry['from']}` -> `{entry['to']}`")
            print(f"Updated: {entry['from']} -> {entry['to']}")
        else:
            print(f"Up to date: {entry['to']}")

    if missing_sources:
        print(
            "Warning: source file(s) not found, skipped: "
            + ", ".join(missing_sources),
            file=sys.stderr,
        )

    changed = len(updated) > 0
    write_output("changed", "true" if changed else "false")
    write_output("summary", "\n".join(updated) if updated else "No changes")

    if changed:
        print(f"{len(updated)} file(s) updated.")
    else:
        print("No files needed updating.")


if __name__ == "__main__":
    main()
