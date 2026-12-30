#!/usr/bin/env python3
"""Keep scrap models and pictures out of git, where a deleted file still weighs on every clone forever.

    python3 ci/repo_weight.py --staged   # pre-commit: what's about to be committed
    python3 ci/repo_weight.py --push     # pre-push: commits no remote has yet, while they can still be tidied

Staged: refuses a binary over MAX_FILE, and a new model in assets/meshes/ without a brief in assets/briefs/.
Push: refuses when the new commits hold more than MAX_SCRAP of binaries that the branch no longer has.
"""
import subprocess
import sys
from pathlib import PurePosixPath

BINARY = {".glb", ".gltf", ".bin", ".blend", ".fbx", ".obj", ".png", ".jpg", ".jpeg", ".webp", ".exr", ".hdr", ".mp4", ".mov",
          ".gif", ".ogg", ".wav", ".mp3", ".zip", ".ttf", ".otf"}
MAX_FILE = 5_000_000
MAX_SCRAP = 1_000_000


def git(*args, stdin=None):
    return subprocess.run(["git", *args], input=stdin, capture_output=True, text=True, check=True).stdout


def is_binary(path):
    return PurePosixPath(path).suffix.lower() in BINARY


def staged():
    problems = []
    for line in git("diff", "--cached", "--raw", "--no-abbrev", "--no-renames", "--diff-filter=AM").splitlines():
        meta, path = line.split("\t", 1)
        sha, status = meta.split()[3], meta.split()[4]
        if not is_binary(path):
            continue
        size = int(git("cat-file", "-s", sha))
        if size > MAX_FILE:
            problems.append("%s is %.1f MB; the limit is %.0f MB" % (path, size / 1e6, MAX_FILE / 1e6))
        p = PurePosixPath(path)
        if status == "A" and p.suffix == ".glb" and str(p.parent) == "assets/meshes":
            brief = "assets/briefs/%s.yaml" % p.stem
            if not git("ls-files", "--cached", "--", brief).strip():
                problems.append("%s has no brief (%s). Trial models stay in .replay-out/" % (path, brief))
    return problems


def push():
    kept = {line.split()[2] for line in git("ls-tree", "-r", "HEAD").splitlines()}
    objects = git("rev-list", "--objects", "HEAD", "--not", "--remotes")
    info = git("cat-file", "--batch-check=%(objecttype) %(objectname) %(objectsize) %(rest)", stdin=objects)
    scrap = []
    for line in info.splitlines():
        kind, sha, size, *path = line.split(" ", 3)
        if kind == "blob" and path and is_binary(path[0]) and sha not in kept:
            scrap.append((int(size), path[0]))
    total = sum(size for size, _ in scrap)
    if total <= MAX_SCRAP:
        return []
    names = ["  %.1f MB  %s" % (size / 1e6, path) for size, path in sorted(scrap, reverse=True)[:8]]
    branch = git("rev-parse", "--abbrev-ref", "HEAD").strip()
    pushed = git("for-each-ref", "--format=%(refname:short)", "refs/remotes/origin/" + branch).strip()
    base = pushed or "$(git merge-base HEAD origin/main)"
    return ["these commits carry %.1f MB of models or pictures the branch no longer has:" % (total / 1e6), *names,
            "They aren't pushed yet, so squash them away: git reset --soft %s, then commit again" % base]


def main():
    mode = sys.argv[1:]
    if mode not in (["--staged"], ["--push"]):
        sys.exit(__doc__)
    problems = staged() if mode == ["--staged"] else push()
    if problems:
        sys.exit("repo_weight: " + "\n".join(problems))


if __name__ == "__main__":
    main()
