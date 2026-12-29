"""A fire, drawn unshaded and moved by scenes/world/crypt/flame.gdshader: leaning tongues, each a smooth twisted teardrop,
with a pale heart showing between them. Its base is at the origin, on the coals."""
import math


def build(b, variant):
    rng = b.rng
    tongues = [(0.0, 0.01, 0.135, 0.66), (-0.13, -0.05, 0.095, 0.43), (0.13, -0.03, 0.090, 0.37), (0.03, 0.12, 0.085, 0.33), (-0.05, 0.13, 0.07, 0.26)]
    if variant == "torch":
        tongues = [(0.0, 0.0, 0.065, 0.34), (-0.035, 0.02, 0.045, 0.22), (0.035, -0.02, 0.040, 0.18)]
    elif variant == "candle":
        tongues = [(0.0, 0.0, 0.016, 0.085)]
    for x, y, r, h in tongues:
        lean, turn = b.jit(0.12 * h, 2), rng.uniform(0, 6)
        rings = []
        for t, k in ((0.0, 0.50), (0.10, 0.88), (0.24, 1.0), (0.42, 0.80), (0.62, 0.48), (0.82, 0.20), (1.0, 0.02)):
            sway = 0.09 * h * math.sin(t * 5 + turn)
            rings.append([(x + lean[0] * t + sway + r * k * math.cos(q), y + lean[1] * t + r * k * math.sin(q) * 0.85, h * t)
                          for q in (2 * math.pi * i / 8 + t * 2.0 + turn for i in range(8))])
        cuts = [1 - abs(1 - i / 4) for i in range(9)]  # hot side to cool side and back round
        b.loft(rings, [("flame", cuts[i], cuts[i + 1]) for i in range(8)], ("flame", "flame"))
    b.ground()
