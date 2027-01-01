#!/usr/bin/env python3
"""Cut, layer and level every sound the game ships, from scripts/audio/sounds.json.

    /Applications/Blender.app/Contents/Resources/5.0/python/bin/python3.11 scripts/audio/build_sounds.py [--check] [set ...]

Needs numpy (Blender's Python has it), ffmpeg and 7z, and the packs in .downloads/<pack>/ (git ignores them: get them
again from `source_url`; a changed archive is refused). It writes:
  assets/audio/<set>_<n>.ogg   one file per take
  data/audio/<set>.tres        an AudioStreamRandomizer: another take each time, a little higher or lower
  assets/sources.json          "packs" and "sounds": where each came from, its hash, loudness and peak
--check builds into a temporary folder and compares hashes.

A take is a list of layers, mixed: {pack, file} and, if wanted, from and to (seconds into the file), gain (dB against
the other layers), at (seconds), and "strike": true, which drops what comes before the blow itself, such as a whoosh, and "lowpass" (Hz), which
takes out what rings above it.
A set may also have peak_at (its loudest moment falls that many seconds in), fade (seconds), single (one plain file, no
set) and stereo.
"""

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ci"))
import check_sounds  # noqa: E402

RECIPE = Path(__file__).with_name("sounds.json")
RATE = 44100
STEP = 220  # 5 ms, the grain every level is measured at
PEAK = -1.5  # dBFS before encoding, which adds a little
STRIKE = -12.0  # dB under the loudest: where a blow begins


def run(cmd, data=None):
    done = subprocess.run([str(c) for c in cmd], input=data, capture_output=True, timeout=120)
    if done.returncode:
        raise SystemExit(f"{cmd[0]} failed: {done.stderr.decode(errors='replace')[-400:]}")
    return done


def original(pack_id, pack, name):
    """The bytes of one file of a pack, read out of its archive without unpacking the rest."""
    archive = ROOT / pack["archive"]["file"]
    if not archive.exists():
        raise SystemExit(f"{pack_id}: {archive} is missing; download it from {pack['source_url']}")
    if hashlib.sha256(archive.read_bytes()).hexdigest() != pack["archive"]["sha256"]:
        raise SystemExit(f"{pack_id}: {archive.name} isn't the archive that was recorded")
    if archive.suffix not in (".zip", ".7z"):
        return archive.read_bytes()
    data = run(["7z", "e", "-so", "-bd", archive, name]).stdout
    if not data:
        raise SystemExit(f"{pack_id}: no {name} in {archive.name}")
    return data


def decode(data, channels):
    with tempfile.NamedTemporaryFile() as tmp:  # a pipe can't be searched, which some WAVs need
        tmp.write(data)
        tmp.flush()
        raw = run(["ffmpeg", "-v", "error", "-i", tmp.name, "-f", "f32le", "-ac", channels, "-ar", RATE, "-"]).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, channels).astype(np.float64)


def levels(x):
    """Level every 5 ms, in dB under the loudest."""
    n = len(x) // STEP
    e = 10 * np.log10((x[: n * STEP].reshape(n, -1) ** 2).mean(1) + 1e-12)
    return e - e.max()


def measure(x):
    """The loudest 400 ms in LUFS, with silence either side so short sounds count, and the true peak in dBFS."""
    ch = x.shape[1]
    padded = np.concatenate([np.zeros((RATE // 2, ch)), x, np.zeros((RATE, ch))]).astype(np.float32)
    log = run(["ffmpeg", "-hide_banner", "-nostats", "-loglevel", "verbose", "-f", "f32le", "-ac", ch, "-ar", RATE,
               "-i", "-", "-af", "ebur128=peak=true:framelog=verbose", "-f", "null", "-"], padded.tobytes()).stderr.decode()
    return max(float(v) for v in re.findall(r" M:\s*(-?[\d.]+)", log)), float(re.findall(r"Peak:\s*(-?[\d.]+)", log)[-1])


def lowpass(x, hz):
    """Nothing lost below `hz`, falling to nothing half as high again."""
    f = np.fft.rfftfreq(len(x), 1 / RATE)
    keep = np.cos(np.clip((f - hz) / (hz * 0.5), 0, 1) * np.pi / 2) ** 2
    return np.fft.irfft(np.fft.rfft(x, axis=0) * keep[:, None], len(x), axis=0)


def peak_at(x, seconds):
    """Moves the loudest moment to `seconds` in, with silence before it or a cut."""
    shift = int(seconds * RATE) - int(levels(x).argmax()) * STEP
    if shift >= 0:
        return np.concatenate([np.zeros((shift, x.shape[1])), x])
    x = x[-shift:].copy()
    x[:88] *= np.linspace(0, 1, 88)[:, None]  # 2 ms, against a click
    return x


def layer(spec, packs, channels):
    x = decode(original(spec["pack"], packs[spec["pack"]], spec.get("file")), channels)
    x = x[int(spec.get("from", 0) * RATE): int(spec["to"] * RATE) if "to" in spec else None]
    if "lowpass" in spec:
        x = lowpass(x, spec["lowpass"])
    if not spec.get("whole"):
        loud = np.where(levels(x) > (STRIKE if spec.get("strike") else -40))[0]
        end = np.where(levels(x) > -45)[0][-1]
        x = x[max(0, loud[0] - 1) * STEP: (end + 4) * STEP].copy()
        x[:88] *= np.linspace(0, 1, 88)[:, None]  # 2 ms, against a click
    loudness, _ = measure(x)
    return x * 10 ** ((-20 - loudness + spec.get("gain", 0)) / 20)


def take(layers, recipe, packs):
    channels = 2 if recipe.get("stereo") else 1
    parts = [(int(spec.get("at", 0) * RATE), layer(spec, packs, channels)) for spec in layers]
    x = np.zeros((max(at + len(p) for at, p in parts), channels))
    for at, part in parts:
        x[at: at + len(part)] += part
    if "seconds" in recipe:
        x = x[: int(recipe["seconds"] * RATE)]
    if not any(spec.get("whole") for spec in layers):
        n = min(int(recipe.get("fade", 0.03) * RATE), len(x))
        x[-n:] *= np.linspace(1, 0, n)[:, None]
    if "peak_at" in recipe:
        x = peak_at(x, recipe["peak_at"])
    loudness, peak = measure(x)
    target = check_sounds.KINDS[recipe["kind"]]["loudness"]
    return x * 10 ** (min(target - loudness, PEAK - peak) / 20)


def encode(x, path, quality):
    # bitexact keeps the stream's serial number and the encoder's name out, so a rebuild gives the same bytes
    run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", x.shape[1], "-ar", RATE, "-i", "-", "-map_metadata", "-1",
         "-fflags", "+bitexact", "-flags:a", "+bitexact", "-c:a", "libvorbis", "-q:a", quality, path],
        x.astype(np.float32).tobytes())


def randomizer(names, pitch):
    lines = ['[gd_resource type="AudioStreamRandomizer" format=3]', ""]
    lines += [f'[ext_resource type="AudioStream" path="res://assets/audio/{n}" id="{i + 1}"]' for i, n in enumerate(names)]
    lines += ["", "[resource]", f"random_pitch = {pitch}", f"streams_count = {len(names)}"]
    lines += [f'stream_{i}/stream = ExtResource("{i + 1}")' for i in range(len(names))]
    return "\n".join(lines) + "\n"


def main():
    args = argparse.ArgumentParser()
    args.add_argument("sets", nargs="*")
    args.add_argument("--check", action="store_true")
    args = args.parse_args()
    recipe = json.loads(RECIPE.read_text())
    sources = json.loads(check_sounds.SOURCES.read_text())
    packs, sounds = recipe["packs"], sources.setdefault("sounds", {})
    wanted = args.sets or list(recipe["sets"])
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        for name in wanted:
            entry, files = recipe["sets"][name], []
            for i, layers in enumerate(entry["takes"]):
                file = f"{name}.ogg" if entry.get("single") else f"{name}_{i + 1}.ogg"
                files.append(file)
                path = Path(tmp) / file
                encode(take(layers, entry, packs), path, entry.get("quality", 5))
                made = decode(path.read_bytes(), 2 if entry.get("stereo") else 1)
                loudness, peak = measure(made)
                record = {"kind": entry["kind"],
                          "from": [{k: v for k, v in spec.items() if k in ("pack", "file")} for spec in layers],
                          "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                          "loudness": loudness, "peak": peak, "seconds": round(len(made) / RATE, 2)}
                if args.check:
                    same = sounds.get(file, {}).get("sha256") == record["sha256"]
                    bad += not same
                    print(f"{file}: {'same' if same else 'DIFFERENT'}")
                    continue
                (check_sounds.AUDIO / file).write_bytes(path.read_bytes())
                sounds[file] = record
                print(f"{file}: {record['seconds']} s, {loudness} LUFS, peak {peak}")
            if not args.check and not entry.get("single"):
                out = ROOT / "data/audio" / f"{name}.tres"
                out.parent.mkdir(exist_ok=True)
                out.write_text(randomizer(files, entry.get("pitch", 1.05)))
    if args.check:
        return 1 if bad else 0
    made_now = {f"{n}.ogg" if e.get("single") else f"{n}_{i + 1}.ogg"
                for n, e in recipe["sets"].items() for i in range(len(e["takes"]))}
    for gone in set(sounds) - made_now:
        del sounds[gone]
        (check_sounds.AUDIO / gone).unlink(missing_ok=True)
    used = {part["pack"] for s in sounds.values() for part in s["from"]}
    sources["packs"].update({k: packs[k] for k in sorted(used)})
    sources["sounds"] = dict(sorted(sounds.items()))
    check_sounds.SOURCES.write_text(json.dumps(sources, indent=2, ensure_ascii=False) + "\n")
    return check_sounds.main()


if __name__ == "__main__":
    sys.exit(main())
