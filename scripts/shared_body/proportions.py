"""Shared body: is a finished head still a human one? Landmarks on our two heads are carried along by everything the brief's
`face` does (faces.apply), measured the way anthropometrists do, and held to what real faces span. build.py refuses a head
outside it, so the settings can't add up to a caricature. `cast.py` asks people to differ; this says how far they may.
"""
import faces
import numpy as np

# On each head as the pack made it, on their left side (metres; axes as faces.py)
POINTS = {
    "male": {
        "sellion": (0, -0.0920, 1.6960), "subnasale": (0, -0.0930, 1.6410), "stomion": (0, -0.0880, 1.6245), "menton": (0, -0.0680, 1.5770),
        "nose_tip": (0, -0.1150, 1.6560), "temple": (0.0536, -0.0753, 1.7120), "cheekbone": (0.0727, -0.0020, 1.6720),
        "cheek": (0.0681, -0.0240, 1.6500), "jowl": (0.0611, -0.0210, 1.6245), "jaw": (0.0580, 0.0180, 1.5940), "chin": (0.0186, -0.0749, 1.5900),
        "skull": (0.0623, -0.0150, 1.7780), "nostril": (0.0185, -0.0896, 1.6545), "mouth": (0.0280, -0.0760, 1.6240),
        "eye_in": (0.0198, -0.0689, 1.6951), "eye_out": (0.0485, -0.0665, 1.6996), "eye_low": (0.0302, -0.0782, 1.6914), "eye_up": (0.0325, -0.0801, 1.7019),
        "ear_top": (0.0825, 0.0125, 1.7155), "ear_low": (0.0757, 0.0103, 1.6525), "ear_out": (0.0906, 0.0280, 1.7041),
    },
    "female": {
        "sellion": (0, -0.0890, 1.6530), "subnasale": (0, -0.0930, 1.6020), "stomion": (0, -0.0870, 1.5835), "menton": (0, -0.0710, 1.5380),
        "nose_tip": (0, -0.1120, 1.6160), "temple": (0.0527, -0.0689, 1.6740), "cheekbone": (0.0737, -0.0010, 1.6720),
        "cheek": (0.0686, -0.0290, 1.6260), "jowl": (0.0595, -0.0190, 1.5840), "jaw": (0.0520, -0.0130, 1.5720), "chin": (0.0206, -0.0702, 1.5500),
        "skull": (0.0581, -0.0130, 1.7380), "nostril": (0.0186, -0.0881, 1.6145), "mouth": (0.0263, -0.0740, 1.5850),
        "eye_in": (0.0190, -0.0617, 1.6523), "eye_out": (0.0508, -0.0625, 1.6560), "eye_low": (0.0328, -0.0731, 1.6483), "eye_up": (0.0435, -0.0723, 1.6590),
        "ear_top": (0.0850, 0.0300, 1.6720), "ear_low": (0.0750, 0.0220, 1.6100), "ear_out": (0.0889, 0.0411, 1.6598),
    },
}


# How far a head may go: (lowest, highest) for men, then women, and the settings that ease it.
# SURVEY: the mean of real people +- 2.5 standard deviations, from Table VI of Zhuang and Bradtmiller, "Head-and-face
# anthropometric survey of U.S. respirator users", J Occup Environ Hyg 2(11), 2005, 567-576 (3,997 adults; US government work,
# https://stacks.cdc.gov/view/cdc/190020). A ratio's deviation is worked out as if its two lengths varied on their own. They
# don't quite, so these are a little wide: that's the stylised margin.
# SHAPES: not in the survey. Three quarters of the way to what the strongest one of MakeHuman's own shapes does to our head,
# or as far as one of the three heads the user called "different enough and well proportioned" (marked *).
SURVEY = {
    "face_length": ((0.695, 1.015), (0.688, 0.991), ("head", "length", "chin", "jaw")),
    "forehead_width": ((0.600, 0.870), (0.627, 0.896), ("head", "forehead")),
    "jaw_width": ((0.632, 1.046), (0.624, 1.006), ("head", "jaw")),
    "nose_length": ((0.321, 0.527), (0.321, 0.529), ("nose", "nose_hook", "head")),
    "nose_width": ((0.178, 0.333), (0.169, 0.323), ("nose_width", "head")),
    "nose_depth": ((0.112, 0.252), (0.111, 0.240), ("nose_hook", "nose", "head")),  # men * (0.232): the craggy head's
    "mouth_width": ((0.271, 0.441), (0.269, 0.442), ("mouth", "head")),
    "eye_spacing": ((0.367, 0.532), (0.373, 0.543), ("eye_spacing", "head")),
}
SHAPES = {
    "jowls": ((0.775, 0.960), (0.750, 0.925), ("head", "cheeks", "jaw")),  # men's lowest *
    "cheek": ((0.885, 1.010), (0.895, 0.970), ("head", "cheeks")),
    "skull": ((0.670, 0.900), (0.600, 0.830), ("head", "forehead")),  # both lowest *, hers at any age
    "chin_width": ((0.195, 0.355), (0.205, 0.365), ("head", "jaw", "chin")),  # men's highest *
    "chin_height": ((0.355, 0.470), (0.350, 0.470), ("chin", "head")),
    "eye_length": ((0.160, 0.210), (0.165, 0.225), ("eyes", "head")),
    "eye_opening": ((0.270, 0.415), (0.270, 0.390), ("eyes",)),
    "ear_height": ((0.435, 0.625), (0.420, 0.625), ("ears",)),
    "ear_spread": ((1.180, 1.315), (1.160, 1.250), ("ears", "head")),
}
LIMITS = SURVEY | SHAPES
WORDS = {
    "face_length": "the face's height over its width", "forehead_width": "the forehead's width over the cheekbones'",
    "jaw_width": "the jaw's width over the cheekbones'", "jowls": "the lower cheeks' width over the cheekbones'",
    "cheek": "the cheeks' width over the cheekbones'", "skull": "the top of the skull's width over the cheekbones'",
    "chin_width": "the chin's width over the cheekbones'", "chin_height": "the chin's height over the face's",
    "nose_length": "the nose's length over the face's", "nose_width": "the nose's width over the cheekbones'",
    "nose_depth": "how far the nose stands out over the face's height", "mouth_width": "the mouth's width over the cheekbones'",
    "eye_spacing": "the eyes' distance over the cheekbones'", "eye_length": "an eye's length over the cheekbones' width",
    "eye_opening": "an eye's height over its length", "ear_height": "the ear's height over the face's",
    "ear_spread": "the width across the ears over the cheekbones'",
}


def outside(measured, body):
    """[(what, its value, lowest, highest)] of a head's measurements that no believable face has."""
    out = []
    for name, value in measured.items():
        low, high = LIMITS[name][0 if body == "male" else 1]
        if not low <= value <= high:
            out.append((name, value, low, high))
    return out


def errors(face, body):
    """Why this head isn't a believable one, in words, with the settings that do it."""
    out = []
    for name, value, low, high in outside(measure(face, body), body):
        guilty = [f"{k} {face[k]}" for k in LIMITS[name][2] if face.get(k)]
        out.append(f"not a believable face: {WORDS[name]} is {value:.2f}, and people have {low:.2f} to {high:.2f}. "
                   f"Ease {', '.join(guilty) or 'the face settings together'}")
    return out


def points(face, body):
    names = list(POINTS[body])
    both = np.array([POINTS[body][n] for n in names])
    right = both * [-1, 1, 1]
    left, right = (faces.apply(v, face, body, ages=True)[0] for v in (both, right))
    return dict(zip(names, left)), dict(zip(names, right))


def measure(face, body):
    left, right = points(face, body)

    def wide(name):
        return left[name][0] - right[name][0]

    def tall(a, b):
        return left[a][2] - left[b][2]

    face_wide, face_tall = wide("cheekbone"), tall("sellion", "menton")
    eye = np.mean([abs(s["eye_out"][0] - s["eye_in"][0]) for s in (left, right)])
    return {
        "face_length": face_tall / face_wide,
        "forehead_width": wide("temple") / face_wide,
        "jaw_width": wide("jaw") / face_wide,
        "jowls": wide("jowl") / face_wide,
        "cheek": wide("cheek") / face_wide,
        "skull": wide("skull") / face_wide,
        "chin_width": wide("chin") / face_wide,
        "chin_height": tall("stomion", "menton") / face_tall,
        "nose_length": tall("sellion", "subnasale") / face_tall,
        "nose_width": wide("nostril") / face_wide,
        "nose_depth": (left["subnasale"][1] - left["nose_tip"][1]) / face_tall,
        "mouth_width": wide("mouth") / face_wide,
        "eye_spacing": (wide("eye_in") + wide("eye_out")) / 2 / face_wide,
        "eye_length": eye / face_wide,
        "eye_opening": np.mean([s["eye_up"][2] - s["eye_low"][2] for s in (left, right)]) / eye,
        "ear_height": tall("ear_top", "ear_low") / face_tall,
        "ear_spread": wide("ear_out") / face_wide,
    }
