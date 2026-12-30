#!/usr/bin/env python3
"""How much a person's hair breaks up into dots, from the photo taken at the talk camera.

    <python with numpy> scripts/tools/trials/hair/speckle.py mask <mesh.glb> <build report.json> <out.png>
    <python with numpy> scripts/tools/trials/hair/speckle.py measure <photo.png> <hair photo.png> [...pairs]

`mask` marks the hair in the texture, by which triangles are hair, so the photo scene can take the same photo with the hair green.
`measure` compares each pixel with its right and lower neighbour, only where both are hair, so the outline doesn't count:
speckle = the average difference in brightness, as a share of the hair's own; dark = the share of hair pixels under 40% of it.
Needs ImageMagick to read and write pictures.
"""
import json
import struct
import subprocess
import sys

import numpy as np

SIZE, GROW = 1024, 2  # the atlas, and how far past its triangles the hair is marked, in texels
DARK = 0.4


def read(path):
    size = subprocess.run(["magick", "identify", "-format", "%w %h", path], capture_output=True, text=True, check=True).stdout.split()
    raw = subprocess.run(["magick", path, "-depth", "8", "rgb:-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(int(size[1]), int(size[0]), 3).astype(float) / 255


def accessor(doc, blob, i):
    a = doc["accessors"][i]
    view = doc["bufferViews"][a["bufferView"]]
    kind = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}[a["componentType"]]
    wide = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
    return np.frombuffer(blob, kind, a["count"] * wide, view.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, wide)


def hair_uvs(glb, report):
    """Every hair triangle's three corners in the atlas. The build joins its parts in order and the exporter keeps it, except that
    cut-out strips, which are all hair, become the second surface."""
    data = open(glb, "rb").read()
    length = struct.unpack("<I", data[12:16])[0]
    doc, blob = json.loads(data[20:20 + length]), data[28 + length:]
    counts, order = report["parts"], [n for n in report["source_triangles"] if n in report["parts"]]
    surfaces = [p for mesh in doc["meshes"] for p in mesh["primitives"]]
    tris = [accessor(doc, blob, p["attributes"]["TEXCOORD_0"])[accessor(doc, blob, p["indices"]).ravel()].reshape(-1, 3, 2) for p in surfaces]
    assert sum(map(len, tris)) == sum(counts.values())
    cut = sum(map(len, tris[1:]))
    out, at = tris[1:], 0
    for name in order:
        hair = "hair" in name
        n = counts[name] - (cut if hair else 0)
        if hair:
            out.append(tris[0][at:at + n])
        at += n
    return np.concatenate(out)


def mask(glb, report, path):
    out = np.zeros((SIZE, SIZE), np.uint8)
    for tri in hair_uvs(glb, json.loads(open(report).read())) * SIZE:
        low, high = np.floor(tri.min(axis=0) - GROW).astype(int), np.ceil(tri.max(axis=0) + GROW).astype(int)
        low, high = np.clip(low, 0, SIZE), np.clip(high, 0, SIZE)
        x, y = np.meshgrid(np.arange(low[0], high[0]) + 0.5, np.arange(low[1], high[1]) + 0.5)
        edge = np.roll(tri, -1, axis=0) - tri
        turn = np.sign(edge[0, 0] * edge[1, 1] - edge[0, 1] * edge[1, 0]) or 1
        inside = np.ones(x.shape, bool)
        for a, e in zip(tri, edge):
            inside &= turn * (e[0] * (y - a[1]) - e[1] * (x - a[0])) >= -GROW * np.hypot(*e)
        out[low[1]:high[1], low[0]:high[0]][inside] = 255
    subprocess.run(["magick", "-size", f"{SIZE}x{SIZE}", "-depth", "8", "gray:-", path], input=out.tobytes(), check=True)


def speckle(photo, hair):
    """(speckle, share of near-black pixels, pixels of hair, their average colour): `photo` in 0 to 1, `hair` true where it's hair."""
    light = photo @ np.array([0.299, 0.587, 0.114])
    middle = light[hair].mean()
    across = np.abs(np.diff(light, axis=1))[hair[:, 1:] & hair[:, :-1]]
    down = np.abs(np.diff(light, axis=0))[hair[1:] & hair[:-1]]
    return np.concatenate([across, down]).mean() / middle, (light[hair] < DARK * middle).mean(), int(hair.sum()), photo[hair].mean(axis=0)


def main():
    do, *args = sys.argv[1:]
    if do == "mask":
        mask(*args)
        return
    for photo, marked in zip(args[::2], args[1::2]):
        m = read(marked)
        hair = (m[..., 1] > 0.25) & (m[..., 0] < 0.5 * m[..., 1]) & (m[..., 2] < 0.5 * m[..., 1])
        a, dark, n, tone = speckle(read(photo), hair)
        print(f"SPECKLE {photo.split('/hair/')[-1]}: {100 * a:.1f}% near-black {100 * dark:.1f}% of {n} px, tone {np.rint(tone * 255).astype(int)}")


if __name__ == "__main__":
    main()
