"""The crate's joinery in other shapes: chest (long and low) and case (0.62 m)."""
import numpy as np

from generators import crate

SCALE = {"chest": (1.50, 0.70, 0.64), "case": (0.62, 0.62, 0.60)}


def build(b, variant):
    crate.build(b, "plain")
    scale = np.array(SCALE[variant])
    b.deform(lambda p: p * scale)
