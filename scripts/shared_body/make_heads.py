#!/usr/bin/env python3
"""Shared body: write assets/shared_body/heads.npz, how each kind of head and each setting below moves our two heads, from
MakeHuman's shape data (CC0, assets/sources.json -> packs -> makehuman; none of its code). Needs numpy, so Blender's Python:

    blender -b --factory-startup -P scripts/shared_body/make_heads.py

MakeHuman's head has another mesh, so its shapes are carried over by position: its average young man and woman are fitted to
our heads by their landmarks (4 mm apart at the median), and faces.py reads each point's move from the nearest ones there.
"""
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT / ".downloads" / "makehuman" / "data" / "makehuman" / "data"
OUT = ROOT / "assets" / "shared_body" / "heads.npz"

# What each is made of: {target: share}, "@" standing for both sides. A setting has its -1 and its 1.
KINDS = {
    "round": {"head/head-round": 0.45, "head/head-fat-incr": 0.35, "cheek/@cheek-volume-incr": 0.5, "nose/nose-volume-incr": 0.4,
              "nose/nose-point-up": 0.4, "chin/chin-height-decr": 0.3},
    "square": {"head/head-square": 0.8, "chin/chin-width-incr": 0.9, "chin/chin-prominent-incr": 0.8,
               "nose/nose-compression-compress": 0.6, "eyes/@eye-trans-out": 0.5, "head/head-scale-vert-incr": 0.25},
    "long": {"head/head-rectangular": 0.4, "head/head-scale-horiz-decr": 0.2, "nose/nose-scale-vert-incr": 0.4,
             "chin/chin-height-incr": 0.35, "cheek/@cheek-volume-decr": 0.7, "head/head-scale-vert-incr": 0.1},
    "wedge": {"head/head-invertedtriangular": 1.05, "nose/nose-point-down": 0.8, "nose/nose-scale-horiz-decr": 0.5, "cheek/@cheek-bones-incr": 1.0,
              "chin/chin-prominent-incr": 0.6, "chin/chin-width-incr": 0.35, "forehead/forehead-scale-vert-incr": 0.12},
    "pear": {"head/head-triangular": 0.2, "head/head-fat-incr": 0.4, "neck/neck-double-incr": 0.8, "chin/chin-prognathism-decr": 0.5,
             "nose/nose-scale-horiz-incr": 0.6, "forehead/forehead-trans-backward": 0.3, "mouth/mouth-scale-horiz-incr": 0.4},
    "craggy": {"head/head-diamond": 0.9, "nose/nose-hump-incr": 1.0, "nose/nose-scale-depth-incr": 0.8,
               "cheek/@cheek-bones-incr": 1.0, "cheek/@cheek-volume-decr": 1.0, "chin/chin-prognathism-incr": 0.8,
               "eyes/@eye-trans-in": 0.4},
}
HERS = {"long": 0.75, "pear": 0.75, "square": 0.8, "wedge": 0.7}  # how much of these her head takes: in full they read as a man's
SETTINGS = {
    "eye_spacing": ({"eyes/@eye-trans-in": 2.0}, {"eyes/@eye-trans-out": 2.0}),
    "forehead": ({"forehead/forehead-scale-vert-decr": 0.45, "forehead/forehead-trans-backward": 0.9},
                 {"forehead/forehead-scale-vert-incr": 0.38, "forehead/forehead-trans-forward": 0.8}),
    "chin": ({"chin/chin-prognathism-decr": 1.0, "chin/chin-prominent-decr": 0.8, "chin/chin-height-decr": 0.7},
             {"chin/chin-prognathism-incr": 0.7, "chin/chin-prominent-incr": 0.7, "chin/chin-height-incr": 0.45}),
    "ears": ({"ears/@ear-scale-decr": 1.0, "ears/@ear-wing-decr": 0.6}, {"ears/@ear-scale-incr": 0.7, "ears/@ear-wing-incr": 1.2}),
    "nose_hook": ({"nose/nose-curve-concave": 1.8, "nose/nose-point-up": 1.4},
                  {"nose/nose-hump-incr": 1.2, "nose/nose-curve-convex": 0.8, "nose/nose-point-down": 0.8}),
    "mouth": ({"mouth/mouth-scale-horiz-decr": 1.6}, {"mouth/mouth-scale-horiz-incr": 1.6}),
    "broken_nose": tuple({f"asym/asym-nose-{k}-{side}": 2.5 for k in (1, 2, 3)} for side in "rl"),
    "uneven": tuple({f"asym/asym-jaw-1-{side}": 1.6, f"asym/asym-eye-1-{side}": 1.5, f"asym/asym-mouth-1-{side}": 1.6,
                     f"asym/asym-brown-1-{side}": 1.7} for side in "rl"),
}

# The same places on MakeHuman's average head and on ours, from the neck up: neck, under the chin, between the lips, nose
# tip, eyes, brow, crown. (heights, how far forward (-y) the front of the head is there, eye's and widest point's x)
MARKS = {
    "male": (((0.620, 0.7063, 0.7505, 0.7822, 0.8222, 0.845, 0.930), (-0.081, -0.150, -0.1535, -0.176, -0.1465, -0.1563, -0.0653),
              0.0293, 0.084),
             ((1.500, 1.578, 1.6245, 1.656, 1.6986, 1.715, 1.810), (-0.021, -0.086, -0.0912, -0.1152, -0.0806, -0.0945, 0.010),
              0.0345, 0.091)),
    "female": (((0.500, 0.580, 0.619, 0.6512, 0.6796, 0.702, 0.7864), (-0.069, -0.129, -0.1365, -0.159, -0.1272, -0.1418, -0.0438),
                0.0288, 0.078),
               ((1.460, 1.539, 1.585, 1.615, 1.656, 1.677, 1.767), (-0.012, -0.083, -0.093, -0.1119, -0.075, -0.091, 0.010),
                0.0345, 0.0865)),
}
FAR = 0.2  # past the ears nothing is stretched
DEEPER = 1.06  # our heads are this much longer from front to back
GROWN = np.array([1.14, 1.06, 1.06])  # so a move on theirs is this much bigger on ours
CELL = 0.0045  # keep one point per cube this size: finer than faces.py reads them


def ours(points):
    """MakeHuman's decimetres, y up and +z forward, as metres, z up and -y forward."""
    return np.stack([points[:, 0], -points[:, 2], points[:, 1]], axis=1) * 0.1


def base_mesh():
    points, groups, name = [], {}, None
    for line in (DATA / "3dobjs" / "base.obj").read_text().splitlines():
        kind, _, rest = line.partition(" ")
        if kind == "v":
            points.append([float(x) for x in rest.split()[:3]])
        elif kind == "g":
            name = rest.strip()
        elif kind == "f":
            groups.setdefault(name, set()).update(int(x.split("/")[0]) - 1 for x in rest.split())
    head = groups["body"] | groups["helper-l-eye"] | groups["helper-r-eye"]
    return np.array(points), np.array(sorted(head))


def target(name, count):
    out = np.zeros((count, 3))
    for line in (DATA / "targets" / f"{name}.target").read_text().splitlines():
        if line and not line.startswith("#"):
            i, *move = line.split()
            out[int(i)] = [float(x) for x in move]
    return out


def mixed(mix, count):
    out = np.zeros((count, 3))
    for name, share in mix.items():
        for side in ("l-", "r-") if "@" in name else ("",):
            out += share * target(name.replace("@", side), count)
    return out


def fit(p, theirs, mine):
    (z0, y0, eye0, side0), (z1, y1, eye1, side1) = theirs, mine
    z = np.interp(p[:, 2], z0, z1)
    x = np.sign(p[:, 0]) * np.interp(np.abs(p[:, 0]), [0, eye0, side0, FAR], [0, eye1, side1, FAR + side1 - side0])
    y = np.interp(z, z1, y1) + (p[:, 1] - np.interp(p[:, 2], z0, y0)) * DEEPER
    return np.stack([x, y, z], axis=1)


def recipe():
    return json.dumps({"kinds": KINDS, "hers": HERS, "settings": SETTINGS}, sort_keys=True)


def main():
    if not DATA.exists():
        raise SystemExit(f"{DATA} is missing: download it again (assets/sources.json -> packs -> makehuman has the commit and hash)")
    points, head = base_mesh()
    out = {"recipe": np.array(recipe())}
    for body, (theirs, mine) in MARKS.items():
        average = points + target(f"macrodetails/caucasian-{body}-young", len(points)) + target(
            f"macrodetails/universal-{body}-young-averagemuscle-averageweight", len(points))
        p = ours(average)
        near = head[(p[head, 2] > theirs[0][0]) & (np.abs(p[head, 0]) < 0.12)]
        at = fit(p[near], theirs, mine)
        _, first = np.unique(np.round(at / CELL).astype(int), axis=0, return_index=True)
        near, at = near[np.sort(first)], at[np.sort(first)]
        out[f"{body}/at"] = np.round(at * 1e4).astype(np.int16)  # tenths of a millimetre
        for name, mix in [*KINDS.items(), *((f"{k}{sign}", m) for k, pair in SETTINGS.items() for sign, m in zip("-+", pair))]:
            share = HERS.get(name, 1) if body == "female" else 1
            move = ours(mixed(mix, len(points)))[near] * GROWN * share
            out[f"{body}/{name}"] = np.round(move * 1e5).astype(np.int16)  # hundredths
    np.savez_compressed(OUT, **out)
    print(f"{OUT.relative_to(ROOT)}: {OUT.stat().st_size} bytes, " + ", ".join(f"{b} {len(out[f'{b}/at'])} points" for b in MARKS))


if __name__ == "__main__":
    main()
