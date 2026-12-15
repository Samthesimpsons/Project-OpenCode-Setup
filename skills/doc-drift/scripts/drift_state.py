#!/usr/bin/env python3
"""The doc-drift state of a git repository, and the Stop hook that asks for a doc-drift review.

The state is the tree of the working files (tracked and untracked, without ignored files) at the last review.
It is in <git dir>/claude-doc-drift, so git never commits it. Before the first review, the base is the HEAD tree.

Commands:
  hook          Read the Stop hook input on stdin. Ask for a review when files changed since the last review.
  changes [REF] Print the base tree, the working tree, and the changed files. REF: compare with that commit.
  mark          Record the working files as reviewed.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

STATE = "claude-doc-drift"
OFF_KEY = "claude.docdrift"  # git config claude.docdrift off: the hook stays quiet in that repository
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
MAX_LIST = 30


def git(top: Path, *args: str, env: dict | None = None) -> str:
    done = subprocess.run(["git", "-C", str(top), *args], capture_output=True, text=True, check=True, env=env)
    return done.stdout.strip()


def repo(cwd: str) -> Path | None:
    """The top folder of the repository that holds cwd, or None."""
    try:
        return Path(git(Path(cwd), "rev-parse", "--show-toplevel"))
    except (subprocess.CalledProcessError, FileNotFoundError, NotADirectoryError):
        return None


def work_tree(top: Path) -> str:
    """The tree of the working files. A copy of the index takes them, so the real index does not change."""
    git_dir = Path(git(top, "rev-parse", "--absolute-git-dir"))
    with tempfile.TemporaryDirectory() as tmp:
        index = Path(tmp) / "index"
        if (git_dir / "index").exists():
            shutil.copy(git_dir / "index", index)
        env = {**os.environ, "GIT_INDEX_FILE": str(index)}
        git(top, "add", "-A", env=env)
        return git(top, "write-tree", env=env)


def base_tree(top: Path, ref: str | None = None) -> str:
    """The tree of REF, else of the last review, else of HEAD, else the empty tree."""
    if ref:
        return git(top, "rev-parse", f"{ref}^{{tree}}")
    state = Path(git(top, "rev-parse", "--absolute-git-dir")) / STATE
    if state.exists():
        return state.read_text().strip()
    try:
        return git(top, "rev-parse", "HEAD^{tree}")
    except subprocess.CalledProcessError:
        return EMPTY_TREE


def changed(top: Path, base: str, work: str) -> list[str]:
    return git(top, "diff", "--name-only", base, work).splitlines() if base != work else []


def hook(data: dict) -> str | None:
    """The reason to block the stop, or None."""
    if data.get("stop_hook_active"):
        return None
    top = repo(data.get("cwd") or os.getcwd())
    if top is None:
        return None
    try:
        if git(top, "config", "--get", OFF_KEY) == "off":
            return None
    except subprocess.CalledProcessError:
        pass
    work = work_tree(top)
    files = changed(top, base_tree(top), work)
    if not files:
        return None
    shown = ", ".join(files[:MAX_LIST]) + (f", and {len(files) - MAX_LIST} more" if len(files) > MAX_LIST else "")
    return (
        f"Files changed in {top} since the last doc-drift review: {shown}. "
        "Before you stop, run the doc-drift skill (skill tool, id: doc-drift). "
        "It checks the docs against these changes, applies the technical-writing style to doc edits, "
        "and records the review."
    )


def main(argv: list[str]) -> int:
    command = argv[1] if len(argv) > 1 else ""
    if command == "hook":
        try:
            reason = hook(json.load(sys.stdin))
        except (subprocess.CalledProcessError, OSError, ValueError):
            return 0  # the hook never blocks on its own error
        if reason:
            print(json.dumps({"decision": "block", "reason": reason}))
        return 0
    top = repo(os.getcwd())
    if top is None or command not in ("changes", "mark"):
        print(__doc__ if top else "Not in a git repository.", file=sys.stderr)
        return 2
    work = work_tree(top)
    if command == "mark":
        (Path(git(top, "rev-parse", "--absolute-git-dir")) / STATE).write_text(work + "\n")
        print(f"Recorded the working files of {top} as reviewed (tree {work[:12]}).")
        return 0
    base = base_tree(top, argv[2] if len(argv) > 2 else None)
    files = changed(top, base, work)
    print(f"Base tree {base}. Working tree {work}.")
    print(f"Diff one file: git diff {base} {work} -- <file>")
    print(f"Changed files: {len(files)}.")
    print("\n".join(files))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
