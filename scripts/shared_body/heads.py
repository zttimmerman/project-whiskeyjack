"""Shared body: the kinds of head, and the settings that make a face one person's own. How each moves our two heads is in
assets/shared_body/heads.npz, written by make_heads.py from MakeHuman's CC0 shape data."""
from pathlib import Path

import numpy as np

FILE = Path(__file__).resolve().parents[2] / "assets" / "shared_body" / "heads.npz"
REACH = 0.008  # metres: a point moves as the shape's points about this near it do, so nothing finer than that shows
AT_ONCE = 512


def chosen(face, settings):
    """{shape in the file: share} for a brief's `face`."""
    out = {face["head"]: 1.0} if face.get("head", "plain") != "plain" else {}
    out.update({name + ("+" if face[name] > 0 else "-"): abs(face[name]) for name in settings if face.get(name)})
    return out


def move(v, face, body, settings):
    """How far each point goes."""
    shapes = chosen(face, settings)
    if not shapes:
        return np.zeros((len(v), 3))
    with np.load(FILE) as f:
        at = f[f"{body}/at"] / 1e4
        moves = sum(share * (f[f"{body}/{name}"] / 1e5) for name, share in shapes.items())
    out = np.empty((len(v), 3))
    for i in range(0, len(v), AT_ONCE):
        away = ((v[i:i + AT_ONCE, None] - at[None]) ** 2).sum(axis=2)
        near = np.exp((away.min(axis=1, keepdims=True) - away) / (2 * REACH ** 2))
        out[i:i + AT_ONCE] = near @ moves / near.sum(axis=1, keepdims=True)
    return out
