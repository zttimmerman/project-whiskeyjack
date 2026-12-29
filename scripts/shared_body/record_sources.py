#!/usr/bin/env python3
"""Shared body: write a character's assets/sources.json entry: every pack file it's built from, with its SHA-256.

    python3 scripts/shared_body/record_sources.py <asset-id>

Run it after changing a brief's parts. The packs themselves are recorded once, by hand, under "packs".
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pipeline as P  # noqa: E402

brief = P.load_brief(sys.argv[1])
sources = P.load_sources()
files = [{"file": P.rel(path), "pack": pack, "sha256": P.sha256(path)} for path, pack in P.shared_body_packs(brief)]
sources["assets"][brief["asset_id"]] = {"license": "CC0-1.0", "author": "Quaternius", "files": files}
P.save_sources(sources)
print(f"{brief['asset_id']}: {len(files)} source files recorded")
