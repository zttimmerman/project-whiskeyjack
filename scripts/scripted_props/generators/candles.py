"""Votive candles burning on a shared spill of wax. CANDLES is (x, y, radius, height) per variant, in Blender's axes; the
scenes stand a flame on each (tests/unit/test_crypt_pieces.gd checks they meet)."""
import numpy as np

CANDLES = {
    "row": [(-0.21, 0.01, 0.034, 0.17), (-0.09, -0.02, 0.028, 0.26), (0.02, 0.03, 0.036, 0.11), (0.12, -0.02, 0.030, 0.20), (0.23, 0.02, 0.026, 0.13)],
    "pair": [(-0.06, 0.02, 0.036, 0.22), (0.07, -0.02, 0.030, 0.12), (0.02, 0.09, 0.026, 0.16)],
}


def build(b, variant):
    rng = b.rng
    for x, y, r, high in CANDLES[variant]:
        spill = r * rng.uniform(1.9, 2.4)
        b.lathe([(spill, 0.0), (spill * 0.85, 0.014), (r * 1.15, 0.030), (r, high * 0.45), (r * 1.06, high * 0.9), (r * 0.72, high)], 7, "wax", 0.09, (x, y),
                caps=("wax", "wax"))
        b.tube([(x, y, high - 0.01), (x + 0.004, y, high + 0.02)], 0.004, 3, "dark", ("dark", "dark"))
        a = rng.uniform(0, 2 * np.pi)  # a run of wax down one side
        d = np.array([np.cos(a), np.sin(a), 0]) * r
        b.tube([(x, y, high * 0.88) + d * 0.9, (x, y, high * 0.5) + d * 1.1, (x, y, 0.01) + d * 1.5], [0.005, 0.010, 0.016], 4, "wax", ("wax", "wax"))
    xs = [c[0] for c in CANDLES[variant]]
    ys = [c[1] for c in CANDLES[variant]]
    b.loft([[((max(xs) - min(xs)) / 2 * 0.95 * k * np.cos(t) + (max(xs) + min(xs)) / 2,
              ((max(ys) - min(ys)) / 2 + 0.03) * k * np.sin(t) + (max(ys) + min(ys)) / 2, z) for t in np.linspace(0, 2 * np.pi, 9)[:-1]]
            for z, k in ((0.0, 1.0), (0.010, 0.9))], "wax", ("wax", "wax"))
