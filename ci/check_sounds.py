#!/usr/bin/env python3
"""Check every file in assets/audio/ against its entry in assets/sources.json. Stdlib only.

    python3 ci/check_sounds.py

Each needs a pack with an allowed licence and its provenance, the exact bytes scripts/audio/build_sounds.py wrote (so the
loudness recorded there is the file's own), and a loudness and peak inside its kind's limits.
Exit code: 0 pass, 1 any error.
"""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "assets/sources.json"
AUDIO = ROOT / "assets/audio"
SUFFIXES = (".ogg", ".wav", ".mp3")
ALLOWED_LICENSES = ("CC0-1.0",)
PACK_KEYS = ("title", "author", "license", "homepage", "source_url", "read", "archive")

# What each kind is levelled to: its loudest 400 ms in LUFS (whole-file loudness says nothing about a 0.3 s sound).
# The build script reads these too
KINDS = {
    "impact": {"loudness": -19.0},
    "swing": {"loudness": -24.0},
    "voice": {"loudness": -20.0},
    "step": {"loudness": -30.0},
    "sting": {"loudness": -18.0},
    "ambience": {"loudness": -30.0},
}
LOUDER, QUIETER = 1.0, 1.5  # how far off it may be
PEAK_MAX = -0.5  # dBFS; above 0 it clips
PEAK_LIMITED = -2.5  # a sound this near the top can't be made louder, so it may be quieter than its kind


def errors(sources, audio=AUDIO):
    errs = []
    sounds = sources.get("sounds", {})
    on_disk = {p.name for p in Path(audio).iterdir() if p.suffix.lower() in SUFFIXES}
    errs += [f"{name}: no entry in assets/sources.json; ship sounds through scripts/audio/build_sounds.py"
             for name in sorted(on_disk - set(sounds))]
    packs = {}
    for name, sound in sorted(sounds.items()):
        for part in sound.get("from") or [{}]:
            packs.setdefault(part.get("pack"), name)
        if name not in on_disk:
            errs.append(f"{name}: recorded, but not in assets/audio/")
            continue
        if hashlib.sha256((Path(audio) / name).read_bytes()).hexdigest() != sound.get("sha256"):
            errs.append(f"{name}: not the file that was recorded; rebuild it with scripts/audio/build_sounds.py")
        kind = KINDS.get(sound.get("kind"))
        if kind is None:
            errs.append(f"{name}: unknown kind {sound.get('kind')!r}")
            continue
        loudness, peak, target = sound["loudness"], sound["peak"], kind["loudness"]
        if loudness > target + LOUDER:
            errs.append(f"{name}: too loud, {loudness} LUFS against {target} for a {sound['kind']}")
        if loudness < target - QUIETER and peak < PEAK_LIMITED:
            errs.append(f"{name}: too quiet, {loudness} LUFS against {target} for a {sound['kind']}")
        if peak > PEAK_MAX:
            errs.append(f"{name}: peak {peak} dBFS is over {PEAK_MAX}, so it can clip")
    for pack_id, used_by in packs.items():
        pack = sources.get("packs", {}).get(pack_id)
        if pack is None:
            errs.append(f"{used_by}: pack {pack_id} isn't in assets/sources.json")
            continue
        errs += [f"pack {pack_id}: no {key}" for key in PACK_KEYS if not pack.get(key)]
        if pack.get("license") not in ALLOWED_LICENSES:
            errs.append(f"pack {pack_id}: licence {pack.get('license')!r} is not allowed ({', '.join(ALLOWED_LICENSES)} only)")
    return errs


def main(_argv=None):
    sources = json.loads(SOURCES.read_text())
    errs = errors(sources)
    for e in errs:
        print(f"check_sounds: {e}")
    print(f"check_sounds: {len(sources.get('sounds', {}))} sounds, {len(errs)} error(s)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
