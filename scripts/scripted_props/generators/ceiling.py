"""A crypt ceiling on the 4 m grid. slab: a tile of long stones laid in five rows (rows and teeth as the floor's, so a tile
turned half round still interlocks), its underside at the origin; lost: the same with a stone fallen out; half: 2 m long.
rib: the beam under every second joint, standing on the pillars. corbel: three courses that step in from a wall's top, the
Keepers' three lines in stone, its back at the origin."""
import numpy as np

from generators.floor import ROWS, TEETH
from generators.masonry import course

STEPS = [0.0, 0.46, 0.94, 1.45]  # the corbel's beds
REACH = [1.06, 1.52, 1.98]  # and how far each course stands out from its back
CORBEL_TEETH = [0.12, -0.18, 0.15]
RIB_DEPTH = 0.42


def build(b, variant):
    if variant == "corbel":
        return corbel(b)
    if variant == "rib":
        return rib(b)
    rng = b.rng
    half = 1.0 if variant == "half" else 2.0
    lost = int(rng.integers(1, 4)) if variant == "lost" else None
    # The rows are laid as courses of a wall, then the wall is tipped onto its face
    for r in range(5):
        course(b, ROWS[r] + 2, ROWS[r + 1] + 2, [(-half + TEETH[r], half + TEETH[r], 0, 0)], 0.20, 0.045, 1.15, stagger=0.16 * (-1) ** r,
               chip=0.35, back=0.12, missing=(1,) if r == lost else ())
    b.loft([[(x, y, z) for x, z in ((-half, 0.0), (half, 0.0), (half, 4.0), (-half, 4.0))] for y in (-0.09, 0.10)], "dark")
    b.deform(lambda p: np.array([p[0], 2 - p[2], p[1]]))
    b.ground()


def rib(b):
    """Three stones end to end; the ends step the same way, so the next rib's meet them."""
    course(b, 0.0, RIB_DEPTH, [(-2.0 + 0.12, 2.0 + 0.12, -0.24, -0.24)], 0.26, 0.04, 1.35, chip=0.6)
    b.beam((-1.98, 0, 0.22), (1.98, 0, 0.22), 0.36, 0.30, (0, -1, 0), "dark", wobble=0, wear=0.02, ends=("dark", "dark"), jag=0)


def corbel(b):
    for i in range(3):
        course(b, STEPS[i], STEPS[i + 1], [(-2 + CORBEL_TEETH[i], 2 + CORBEL_TEETH[i], 0, 0)], REACH[i], 0.05, 1.3,
               stagger=0.2 * (-1) ** i, chip=0.6, back=-0.04, most=2.1)
        x0, x1 = -1.97 + CORBEL_TEETH[i], 1.97 + CORBEL_TEETH[i]
        z0, z1 = STEPS[i] + 0.05, STEPS[i + 1] + (0.06 if i < 2 else -0.04)  # up into the course above, which hides it
        b.loft([[(x, y, z) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))] for y in (0.14 - REACH[i], -0.06)], "dark")
