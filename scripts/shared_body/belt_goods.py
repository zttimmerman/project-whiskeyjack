"""Shared body: what somebody carries at the belt of a loose tunic, which says what they do: a leather pouch, and bundles of
dried herbs hung up by their stalks. Two parts, worn alone or together, on either body and any build. Shaped live with the herb
seller's cloak (cloak.py).

They're rigid: each hangs on the hips' bone alone. So they're placed where the legs don't swing (HERBS, POUCH), and lean out
as far as the thigh under them needs in any frame of any clip. Settings in the brief: `side`, and the dyes (leather and metal
of the pouch, cord of the twine; the herbs have their own colours).
"""
import catalog
import cloth
import clothes
import numpy as np
from cloth import TURN, smooth
from mathutils import Vector

BONE = "pelvis"
BELT = 1.035  # the middle of the tunic's belt in the pose they stand in, on her
MIDDLE = 0.05  # the hips' middle, y
SAGE, HEATHER, YARROW, TWINE, POUCH, FLAP, STUD = range(7)  # piece numbers for the painter

# The herbs: (which, degrees round from the front, metres under the belt, long, wide, how far its end swings aside)
HERBS = ((SAGE, 18, -0.012, 0.150, 0.086, 0.05), (HEATHER, 36, -0.008, 0.128, 0.074, -0.04), (YARROW, 52, -0.014, 0.138, 0.080, 0.04))
SIDES = 10
# Down a bundle: (share of its length, half width as a share of the whole): cut stalks, the tie, leaves
TUFT = ((0.0, 0.26), (0.09, 0.22), (0.16, 0.15), (0.24, 0.28), (0.42, 0.72), (0.64, 1.0), (0.84, 0.80), (1.0, 0.26))
FLAT = 0.62  # as deep as this share of its width
AT, POUCH_WIDE, POUCH_HIGH, POUCH_DEEP = -42, 0.100, 0.104, 0.042  # degrees and metres
UNDER = 0.022  # the pouch's top under the belt's middle
MOVES = (0, 3, -3, 6, -6, 9, -9, 13, -13, 17, -17)  # degrees a thing may move round to keep clear of legs and hands: the first that does
SHORTER = (1, 0.85, 0.7)  # and then how much shorter a bundle may be
A_DEGREE, ALL_OF_IT = 0.05, 2.0  # what those cost, in cm of thigh or hand coming over it
HANDS = ("f_wool_sleeves", "wool_sleeves", "f_sleeves", "ranger_sleeves", "f_hands", "hands", "bare_arms")
MOST_LEAN = 0.46  # the most it leans out, in metres a metre
CLEAR = 0.004
HERS = 0.150  # how far her belt is from the hips' middle, at the front
BURIED_MOST = 1.0  # cm a thigh or a hand may come over the front of anything here in any frame

COLOURS = {SAGE: (0.350, 0.355, 0.270), HEATHER: (0.375, 0.300, 0.315), YARROW: (0.480, 0.400, 0.255)}
STALK = np.array([0.270, 0.235, 0.150])


class Hips:
    """The clothes over their hips in every frame, seen from the bone everything here hangs on."""

    def __init__(self, who, extra):
        self.who, self.body = who, who.body
        body, i = who.body, who.body.names.index(BONE)
        self.belt = BELT + who.rise
        self.weight = np.eye(len(body.names))[i]
        pieces = [(who.tunic, body.bones("upperarm", "lowerarm", "hand")), (who.trousers, []), *((n, []) for n in extra)]
        hands = [(n, body.bones("upperarm", "spine", "clavicle")) for n in HANDS if n in who.parts]
        self.still = body.bvh(pieces, body.fit)
        self.round = np.mean([self.seat(np.array([np.sin(a), -np.cos(a), 0]), self.belt) for a in np.radians((-50, -25, 25, 50))])
        self.seen, self.hands, k = {}, {}, 0
        for clip, count in body.clips.items():
            back = [(m, cloth.after(body.fit[i], cloth.inverse(m[i]))) for m in body.frames[k:k + count]]
            self.seen[clip], self.hands[clip] = ([self._seen_from(body, what, *b) for b in back] for what in (pieces, hands))
            k += count

    @staticmethod
    def _seen_from(body, pieces, mats, back):
        v, t, _ = body.soup(pieces, mats)
        return cloth.bvh_of(v @ back[:, :3].T + back[:, 3], t)

    def seat(self, way, z):
        """How far out the clothes reach at a height, in the pose they stand in."""
        return cloth.last_hit(self.still, (0, MIDDLE, z), way, 0.40)

    def reach(self, way, z):
        """How far out they reach there in any frame."""
        return max(cloth.last_hit(bvh, (0, MIDDLE, z), way, 0.40) for clip in self.seen.values() for bvh in clip)

    def hung(self, degrees, top, long, wide, deep):
        """Where a thing of this size hangs from `top` metres under the belt: (where its top is, which way is out, how far it
        leans out a metre). `degrees` are hers: round wider hips it goes as far along the belt, not as far round, or it'd hang
        at the side, where the hand swings."""
        degrees = degrees * min(1, HERS / self.round)
        ways = [np.array([np.sin(a), -np.cos(a), 0]) for a in np.radians(degrees) + np.array([0, -1, 1]) * wide * 0.35 / 0.17]
        way, z = ways[0], self.belt - top
        first = max(self.seat(w, z - down) for w in ways for down in (0, 0.01)) + CLEAR
        lean = 0.0
        for down in np.linspace(0.3, 0.95, 5) * long:
            for w in ways:
                needs = max(self.seat(w, z - down), self.reach(w, z - down) - deep * 0.4) + CLEAR
                lean = max(lean, (needs - first) / down)
        return np.array([0, MIDDLE, z]) + way * first, way, min(lean, MOST_LEAN)

    def buried(self, points, ways, seen):
        """How deep the clothes, or the hands, come over the fronts of these things in each clip, in cm."""
        out = {}
        for clip, frames in seen.items():
            deepest = 0.0
            for bvh in frames:
                for q, d in zip(points, ways):
                    hit, normal, _, far = bvh.ray_cast(Vector(q), Vector(d), 0.12)
                    if hit is not None and normal.dot(Vector(d)) > 0:
                        deepest = max(deepest, far)
            out[clip] = round(100 * deepest, 1)
        return out


class Thing:
    """One rigid thing: its grids in the fitting pose, and the fronts of them that nothing may come over."""

    def __init__(self, hips):
        self.hips, self.grids, self.tapes, self.fronts, self.ways = hips, [], [], [], []

    def ring(self, p, u, v, code, way, close=True, front=True):
        """`front` says it's one a thigh or a hand mustn't come over."""
        self.grids.append((p, u, v, code, close))
        if front:
            flat = p.reshape(-1, 3)
            outer = flat[((p - p.mean(axis=1, keepdims=True)) @ way).ravel() > 0]
            self.fronts += list(outer)
            self.ways += [way] * len(outer)

    def strap(self, top, way, side, down, width, code):
        """A loop from over the belt down to `top`."""
        z = np.linspace(self.hips.belt + 0.024, top[2] - down, 5)
        out = np.array([self.hips.seat(way, h) + 0.004 for h in z])
        out[-1] = max(out[-1], (top - [0, MIDDLE, 0]) @ way)
        path = np.array([0, MIDDLE, 0]) + way * out[:, None] + np.array([0, 0, 1.0]) * z[:, None]
        self.tapes.append((path + side * (top @ side - path[-1] @ side), way, width, code))

    def covered(self):
        """What comes over it, in cm (Hips.buried)."""
        return {k: self.hips.buried(self.fronts, self.ways, seen) for k, seen in (("buried_cm", self.hips.seen), ("in_the_hand_cm", self.hips.hands))}

    def sew(self, sheet):
        body, one = self.hips.body, self.hips.weight
        for p, u, v, code, close in self.grids:
            w = np.broadcast_to(one, (*p.shape[:2], len(one)))
            sheet.grid(cloth.unposed(p, w, body.fit), w, u, v, code, close=close)
        for path, way, width, code in self.tapes:
            cloth.tape(sheet, body, path, [way] * len(path), [one] * len(path), width, 0.003, code)


def placed(hips, make):
    """The best of the MOVES: (thing, what comes over it, the move). A degree or a shorter bundle must be worth it, or they'd
    slide onto the pouch for a millimetre."""
    tried = []
    for move, share in ((m, k) for k in SHORTER for m in MOVES):
        thing = make(Thing(hips), move, share)
        found = thing.covered()
        worst = max(max(f.values()) for f in found.values())
        tried.append((max(worst, 0.3) + A_DEGREE * abs(move) + ALL_OF_IT * (1 - share), len(tried), thing, found, move))
        if move == 0 and worst <= 0.3:
            break
    return min(tried)[2:]


def bundle(which, degrees, top, long, wide, aside):
    """One bundle of herbs, heads down: the function that makes it on a side, moved round."""
    def make(goods, move, side, share):
        high = long * share
        rng = np.random.default_rng(3 + which)
        t = np.arange(SIDES) * TURN / SIDES
        tooth = np.tile([1.22, 0.70], SIDES // 2)
        at, way, lean = goods.hips.hung((degrees + move) * side, top, high, wide, wide * FLAT)
        across = np.array([-way[1], way[0], 0]) * side
        rows, down = [], []
        for s, w in TUFT:
            leafy = s > 0.2
            r = wide / 2 * w * ((tooth if leafy else 1) + (rng.uniform(-0.12, 0.12, SIDES) if leafy else 0))
            middle = at + way * (wide * FLAT / 2 * min(w + 0.1, 1) + lean * high * s) + across * aside * s * high
            ends = (np.tile([-0.05, 0.05], SIDES // 2) + rng.uniform(-0.05, 0.03, SIDES)) * high * (s > 0.8)
            p = middle + across * (np.cos(t) * r)[:, None] + way * (np.sin(t) * r * FLAT)[:, None]
            p[:, 2] += ends - high * s
            rows.append(p)
            down.append(np.full(SIDES, s))
        p, down = np.array(rows), np.array(down)
        shade = np.where(down > 0.2, 0.30 + 0.36 * (tooth > 1), 0.45) * (0.75 + 0.35 * down)
        goods.ring(p, np.broadcast_to(t * wide / 2, down.shape), down * long, which + np.clip(shade, 0.05, 0.88), way)
        middle = p[2].mean(axis=0)
        tie = [middle + (p[2] - middle) * k + [0, 0, h] for k, h in ((1.05, 0.009), (1.45, 0.005), (1.45, -0.005), (1.05, -0.009))]
        goods.ring(np.array(tie), np.broadcast_to(t * 0.012, (4, SIDES)), np.repeat([[0.0], [0.005], [0.015], [0.02]], SIDES, axis=1),
                   np.full((4, SIDES), TWINE + 0.5), way, front=False)
        goods.strap(at + way * 0.004, way, across, high * 0.14, 0.009, TWINE + 0.55)
        return goods
    return make


def pouch(goods, move, side, _share):
    """A small flat bag with a flap and a stud, on two loops."""
    at, way, lean = goods.hips.hung((AT + move) * -side, UNDER, POUCH_HIGH, POUCH_WIDE, POUCH_DEEP)
    across, t = np.array([-way[1], way[0], 0]), np.arange(14) * TURN / 14
    round_ = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** 0.6, np.sign(np.sin(t)) * np.abs(np.sin(t)) ** 0.7

    def middle(s):
        return at + way * (POUCH_DEEP / 2 + lean * POUCH_HIGH * s) - np.array([0, 0, POUCH_HIGH * s])

    shape = ((0, 0.02, 0.10), (0.0, 0.80, 0.55), (0.14, 0.88, 0.78), (0.40, 0.99, 1.0), (0.72, 1.0, 1.04), (0.93, 0.84, 0.80),
             (1.0, 0.52, 0.42), (1.0, 0.02, 0.10))
    p = np.array([middle(s) + across * (round_[0] * POUCH_WIDE / 2 * w)[:, None] + way * (round_[1] * POUCH_DEEP / 2 * d)[:, None]
                  for s, w, d in shape])
    down = np.array([s for s, _, _ in shape])[:, None] * np.ones(len(t))
    shade = np.clip(0.44 + 0.16 * np.sin(t)[None] - 0.12 * smooth(down, 0.75, 1.0), 0.05, 0.88)
    goods.ring(p, np.broadcast_to(t * 0.028, down.shape), down * POUCH_HIGH + np.arange(len(shape))[:, None] * 1e-3, POUCH + shade, way)
    u = np.linspace(-1, 1, 7)
    flap = ((-0.02, 0.84, -0.80), (-0.045, 0.90, 0.20), (0.02, 0.98, 0.98), (0.25, 1.05, 1.12), (0.44, 0.96, 1.16), (0.58, 0.56, 1.14))
    p = np.array([middle(s) + across * (u * POUCH_WIDE / 2 * w)[:, None] + way * (POUCH_DEEP / 2 * d + 0.003 - u**4 * 0.012 * (d > 0.5))[:, None]
                  for s, w, d in flap])
    v = np.array([0, 0.03, 0.045, 0.07, 0.095, 0.113])[:, None] * np.ones(len(u))
    goods.ring(p, np.broadcast_to(u * POUCH_WIDE / 2, v.shape), v, np.broadcast_to(FLAP + 0.5 + 0.12 * (v < 0.05) - 0.18 * (v > 0.11), v.shape),
               way, close=False)
    stud = p[-2, 3] + way * 0.003
    turn = np.arange(6) * TURN / 6
    disc = [stud + (across * np.cos(turn)[:, None] + np.array([0, 0, 1.0]) * np.sin(turn)[:, None]) * r + way * h
            for r, h in ((0.0075, -0.003), (0.0065, 0.004), (0.0008, 0.0055))]
    goods.ring(np.array(disc), np.broadcast_to(turn * 0.007, (3, 6)), np.repeat([[0.0], [0.007], [0.013]], 6, axis=1),
               np.repeat([[STUD + 0.3], [STUD + 0.6], [STUD + 0.8]], 6, axis=1), way, front=False)
    for k in (-0.30, 0.30):
        goods.strap(at + way * 0.006 + across * POUCH_WIDE * k, way, across, 0.012, 0.016, FLAP + 0.42)
    return goods


THINGS = {"belt_pouch": [pouch], "herb_bundles": [bundle(*herb) for herb in HERBS]}


def dress(parts, names, poses, kind, spec, build):
    """One of the two parts, over whatever is worn round the hips by then."""
    what = spec["part"].removeprefix("f_")
    who = clothes.Wearer(parts, names, poses, kind, build)
    over = [n for n in parts if n.removeprefix("f_") in ("apron", "belt_pouch", "herb_bundles")]
    hips, sheet = Hips(who, [n for n in over if n.endswith("apron")]), cloth.Sheet(who.body)
    side = 1 if spec.get("side", catalog.SIDES[what]) == "left" else -1
    found = []
    for make in THINGS[what]:
        thing, over_it, move = placed(hips, lambda t, m, k, make=make: make(t, m, side, k))
        thing.sew(sheet)
        found.append((over_it, move))
    sheet.measured = {k: {clip: max(f[k][clip] for f, _ in found) for clip in who.body.clips} for k in ("buried_cm", "in_the_hand_cm")}
    sheet.measured["moved_degrees"] = [move for _, move in found]
    print(what, sheet.measured)
    return sheet


def buried_errors(measured):
    """Things at the belt that a thigh comes over, in words."""
    said = {"buried_cm": "the clothes come", "in_the_hand_cm": "a hand comes"}
    return [f"{name}: {words} {cm} cm over it in {clip}, over {BURIED_MOST}" for name, m in measured.items()
            for what, words in said.items() for clip, cm in m.get(what, {}).items() if cm > BURIED_MOST]


# ---------- paint ----------


def paint(spec, noise, coords, dyes, _kind, _build):
    """Dried leaves on pale stalks, twine, and worn leather."""
    u, v = coords[:, 0], coords[:, 1]
    piece = np.clip(np.floor(coords[:, 2] + 1e-4), 0, STUD).astype(int)
    lift = np.clip(coords[:, 2] - piece, 0, 0.9)
    out = np.zeros((len(u), 3))
    for which, _, _, long, _, _ in HERBS:
        on = piece == which
        down, n = v[on] / long, noise[on]
        # Sprigs: dark between them, light along each, broken up so nothing repeats
        streak = 0.5 + 0.5 * np.sin(u[on] * 520 + 7 * n[:, 1] + 5 * down)
        leaf = np.array(COLOURS[which]) * (0.42 + 0.75 * lift[on] + 0.45 * (streak - 0.5) + 0.7 * (n[:, 2] - 0.5))[:, None]
        if which != SAGE:  # flower heads at the ends, leaves above them
            green = np.array(COLOURS[SAGE]) * (0.40 + 0.70 * lift[on] + 0.35 * (streak - 0.5))[:, None]
            heads = smooth(down + (n[:, 1] - 0.5) * 0.4, 0.40, 0.58)[:, None]
            leaf = green * (1 - heads) + leaf * heads
        stalk = STALK * (0.65 + 0.8 * lift[on] + 0.6 * (streak - 0.5))[:, None]
        share = smooth(down + (n[:, 1] - 0.5) * 0.12, 0.17, 0.32)[:, None]
        out[on] = stalk * (1 - share) + leaf * share
    twine, leather, metal = (np.array(dyes[spec.get(k, d)]) for k, d in (("cord", "oak"), ("leather", "leather"), ("metal", "iron")))
    on = piece == TWINE
    out[on] = (cloth.wool(twine, noise) * (0.62 + 0.35 * np.sin(v * 1300 + u * 500))[:, None])[on]
    hide = leather[None] * (1.15 + 0.9 * (lift - 0.42) + 0.75 * (noise[:, 1] - 0.5) + 0.35 * (noise[:, 2] - 0.5))[:, None]
    hide = hide * (1 + 0.5 * smooth(noise[:, 0], 0.55, 0.75))[:, None]  # rubbed pale
    out[(piece == POUCH) | (piece == FLAP)] = hide[(piece == POUCH) | (piece == FLAP)]
    on = piece == FLAP
    half = POUCH_WIDE / 2
    edge = np.minimum(half * np.interp(v, (0.045, 0.07, 0.095, 0.113), (0.98, 1.05, 0.96, 0.56)) - np.abs(u), 0.113 - v)
    out[on & (edge < 0.004)] *= 0.62
    out[on & cloth.stitches(u + v, edge - 0.0075, 0.009, half=0.0010, share=0.55)] = leather * 2.1
    on = piece == STUD
    out[on] = (metal * (0.8 + 1.3 * lift)[:, None])[on]
    return np.clip(out, 0.02, 1)

