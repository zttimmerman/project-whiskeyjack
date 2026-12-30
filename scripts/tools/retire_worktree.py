#!/usr/bin/env python3
"""Remove a finished worktree without losing what only it holds.

    python3 scripts/tools/retire_worktree.py <worktree> [--dry-run]

`git worktree remove` silently deletes ignored files: photos, trial meshes, paid downloads. On 2026-12-30 that lost a set
of trial photos. This refuses while there are uncommitted changes or commits that no remote has. Then it moves the
ignored working folders (KEEP) to <main checkout>/.replay-out/retired/<name>/, and only then removes the worktree.
Any other ignored file it doesn't recognise as rebuildable stops it too. .claude/hooks/worktree_guard.py blocks the raw commands.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

KEEP = (".replay-out", ".tripo-out", ".downloads", "assets/manifests")
REBUILDABLE = re.compile(r"(^|/)(\.godot|__pycache__|reports|\.tools|\.ruff_cache|\.DS_Store)(/|$)|\.pyc$")


def git(where, *args):
    r = subprocess.run(["git", "-C", str(where), *args], capture_output=True, text=True)
    if r.returncode:
        sys.exit("retire: git %s failed: %s" % (" ".join(args), r.stderr.strip()))
    return r.stdout


def ignored(tree):
    out = git(tree, "ls-files", "-z", "--others", "--ignored", "--exclude-standard", "--directory")
    return [p.rstrip("/") for p in out.split("\0") if p]


def plan(tree):
    """(paths to keep, problems) for a worktree."""
    problems = []
    if git(tree, "status", "--porcelain").strip():
        problems.append("it has uncommitted changes")
    if git(tree, "log", "--oneline", "HEAD", "--not", "--remotes").strip():
        problems.append("it has commits that aren't pushed")
    keep, unknown = [], []
    for path in ignored(tree):
        if any(path == k or path.startswith(k + "/") for k in KEEP):
            keep.append(path)
        elif not REBUILDABLE.search(path):
            unknown.append(path)
    if unknown:
        problems.append("ignored files I don't know: " + ", ".join(unknown[:8]))
    return keep, problems


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("worktree", type=Path)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    tree = args.worktree.resolve()
    if not tree.is_dir():
        sys.exit("retire: no such folder: %s" % tree)
    trees = [Path(line[9:]).resolve() for line in git(tree, "worktree", "list", "--porcelain").splitlines()
             if line.startswith("worktree ")]
    if tree == trees[0]:
        sys.exit("retire: that's the main checkout")
    if tree not in trees:
        sys.exit("retire: not the top of a worktree: %s" % tree)
    keep, problems = plan(tree)
    if problems:
        sys.exit("retire: left alone, because " + "; ".join(problems))
    dest = trees[0] / ".replay-out" / "retired" / tree.name
    if dest.exists():
        sys.exit("retire: %s already exists" % dest)
    for path in keep:
        print("keep %s -> %s" % (path, dest / path))
        if not args.dry_run:
            (dest / path).parent.mkdir(parents=True, exist_ok=True)
            (tree / path).rename(dest / path)
    print("remove %s" % tree)
    if not args.dry_run:
        git(trees[0], "worktree", "remove", str(tree))


if __name__ == "__main__":
    main()
