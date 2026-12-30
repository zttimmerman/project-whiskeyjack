#!/usr/bin/env python3
"""PreToolUse guard on Bash: a worktree is removed only through scripts/tools/retire_worktree.py.

`git worktree remove`, and `gh pr merge --delete-branch` (which removes the branch's worktree too), delete ignored files
without a word. The user asked on 2026-12-30 that this can't happen again. A seatbelt against habit, not a sandbox: it reads
the command's text, so it can't see into scripts.
"""
import json
import re
import sys

SPLIT = re.compile(r"&&|\|\||[;|\n]")
RULES = [
    (re.compile(r"^\s*(?:\w+=\S+\s+)*git\s(?:.*\s)?worktree\s+remove\b"), "`git worktree remove` deletes ignored files"),
    (re.compile(r"^\s*(?:\w+=\S+\s+)*gh\s+pr\s+merge\b.*\s(?:--delete-branch|-d)\b"),
     "`gh pr merge --delete-branch` also deletes the branch's worktree and its ignored files"),
    (re.compile(r"^\s*(?:sudo\s+)?rm\s+(?:-\S+\s+)+.*project-whiskeyjack-[\w-]+/?[\"']?\s*$"), "that deletes a whole worktree"),
]


def reason(command):
    for part in SPLIT.split(command.replace("\\\n", " ")):
        for rule, why in RULES:
            if rule.search(part):
                return why
    return None


def main():
    why = reason(json.load(sys.stdin).get("tool_input", {}).get("command", ""))
    if why:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": why + ". Merge without --delete-branch, and remove a finished worktree with "
            "python3 scripts/tools/retire_worktree.py <worktree>, which keeps its photos and downloads."}}))


if __name__ == "__main__":
    main()
