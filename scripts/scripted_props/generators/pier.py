"""Piers in the walls' own courses: pier, a 0.85 m square one for corners and the sides of an opening, each course a single
stone turned the other way from the last; buttress, 1.5 m wide, over a gap between two bays."""
from generators.masonry import BEDS, TOP, core, stone


def build(b, variant):
    rng = b.rng
    wide = 0.72 if variant == "buttress" else 0.41
    for i in range(7):
        plinth, coping = i == 0, i == 6
        long = i % 2 == 0
        half = wide + (0.09 if plinth or coping else 0.02 if long else -0.03) + rng.uniform(-0.012, 0.012)
        depth = 0.43 if plinth or coping else 0.36 if long else 0.33
        z0, z1 = BEDS[i] + (0.006 if i else 0), (TOP if coping else BEDS[i + 1] - 0.006)
        slip = rng.uniform(-0.012, 0.012)
        cuts = [slip - half, slip + half]
        if variant == "buttress" and not long:  # two stones here, one long one over them
            cuts.insert(1, rng.uniform(-0.18, 0.18))
        for x0, x1 in zip(cuts, cuts[1:]):
            stone(b, (x0 + 0.004, x0 + 0.004), (x1 - 0.004, x1 - 0.004), z0, z1, depth, 0.045, 0.75)
    core(b, [(-wide + 0.10, 0.02), (wide - 0.10, 0.02), (wide - 0.10, 3.95), (-wide + 0.10, 3.95)], 0.25, "dark")
