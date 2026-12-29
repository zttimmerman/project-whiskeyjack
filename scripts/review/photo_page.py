#!/usr/bin/env python3
"""Build the page the user compares photos on: the human check in .claude/skills/asset-pipeline/SKILL.md.

    python3 scripts/review/photo_page.py spec.json <new-out-dir>

Writes index.html and the photos into <out-dir>, ready to publish as a private Claude artifact. Same spec, same page.
The spec (image paths are relative to it):

    {"title": "Helmet comparison", "question": "Which helmet should the hero wear?",
     "blind": true,
     "options": [{"id": "script", "label": "Made by a script"}, {"id": "live", "label": "Made live in Blender"}],
     "views": [{"id": "back", "label": "From behind", "images": {"script": "a/back.png", "live": "b/back.png"}}],
     "facts": [{"label": "Triangles", "values": {"script": "1,420", "live": "1,488"}}],
     "known_flaws": {"script": ["The crest looks thin"], "live": []}}

Every option needs a photo of every view, all of a view's photos need the same pixel size, and every option needs a
known_flaws list (empty if there are none). With "blind", options are shown as A, B, ... in an order taken from the
photos' own hashes, `facts` is refused because it could give a method away, and the key is written next to the
output folder as <out-dir>.key.json. Never publish the key; tell the user after they choose.
"""

import hashlib
import html
import json
import pathlib
import re
import struct
import sys

MAX_BYTES = 60 * 1024 * 1024  # one publish call takes 64 MiB
MAX_OPTIONS = 4
ID = re.compile(r"[a-z0-9][a-z0-9_-]*")

STYLE = """
:root{color-scheme:dark}*{box-sizing:border-box;min-width:0}
body{margin:0;background:#15130f;color:#ece4d6;font:17px/1.5 Georgia,serif}
header,section,footer{padding:20px clamp(16px,3vw,48px)}h1{font-size:clamp(28px,4vw,44px);line-height:1.1;margin:0 0 8px}
h2{font-size:22px;margin:0 0 10px}p{margin:0;max-width:65ch}.row{display:grid;gap:12px;grid-template-columns:repeat(var(--n),minmax(0,1fr))}
figure{margin:0}figcaption{padding:6px 0;font-weight:bold}button{display:block;width:100%;padding:0;border:0;background:none;cursor:zoom-in}
button:focus-visible{outline:3px solid #ff9d3c}img{display:block;width:100%;height:auto}
dialog{width:100vw;height:100vh;max-width:none;max-height:none;border:0;padding:12px;background:#0b0a08;color:inherit}
dialog img{width:100%;height:calc(100vh - 90px);object-fit:contain}dialog div{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
dialog button{width:auto;min-height:44px;padding:0 16px;background:#3a3226;color:inherit;font:inherit;cursor:pointer}
@media(max-width:560px){.row{grid-template-columns:minmax(0,1fr)}}
"""

SCRIPT = """
{const box=document.querySelector('dialog'),big=box.querySelector('img'),name=box.querySelector('strong');let row=[],at=0;
const show=i=>{at=(i+row.length)%row.length;const s=row[at].querySelector('img');big.src=s.src;big.alt=s.alt;name.textContent=s.alt};
document.querySelectorAll('.row').forEach(r=>{const all=[...r.querySelectorAll('figure button')];
all.forEach((b,i)=>b.addEventListener('click',()=>{row=all;show(i);box.showModal()}))});
box.querySelector('.swap').addEventListener('click',()=>show(at+1));box.querySelector('.close').addEventListener('click',()=>box.close());
box.addEventListener('keydown',e=>{if(e.key==='ArrowRight')show(at+1);if(e.key==='ArrowLeft')show(at-1)})}
"""


class SpecError(Exception):
    pass


def picture(path):
    """(bytes, extension, (width, height)) of a PNG or JPEG."""
    if not path.is_file():
        raise SpecError(f"no such photo: {path}")
    data = path.read_bytes()
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return data, "png", struct.unpack(">II", data[16:24])
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(data) and data[i] == 0xFF:
            marker, length = data[i + 1], struct.unpack(">H", data[i + 2:i + 4])[0]
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return data, "jpg", (w, h)
            i += 2 + length
    raise SpecError(f"not a readable PNG or JPEG: {path}")


def load(spec, base):
    """Checks the spec and returns {(view id, option id): picture}."""
    for key in ("title", "question", "options", "views", "known_flaws"):
        if key not in spec:
            raise SpecError(f"the spec has no {key!r}")
    options, views = [o["id"] for o in spec["options"]], [v["id"] for v in spec["views"]]
    if not 1 <= len(options) <= MAX_OPTIONS or not views:
        raise SpecError(f"a page shows 1 to {MAX_OPTIONS} options and at least one view")
    for ids in (options, views):
        if len(set(ids)) != len(ids) or not all(ID.fullmatch(i) for i in ids):
            raise SpecError(f"ids must be unique, lower case and without spaces: {ids}")
    if spec.get("blind") and len(options) < 2:
        raise SpecError("a blind page needs at least two options")
    if spec.get("blind") and spec.get("facts"):
        raise SpecError("a blind page can't show facts: they could give the method away. Tell the user after they choose")
    if set(spec["known_flaws"]) != set(options):
        raise SpecError("known_flaws needs a list for every option (empty if there are none)")
    pictures = {}
    for view in spec["views"]:
        if set(view["images"]) != set(options):
            raise SpecError(f"view {view['id']!r} needs one photo of every option: {options}")
        for o in options:
            pictures[view["id"], o] = picture(base / view["images"][o])
        sizes = {pictures[view["id"], o][2] for o in options}
        if len(sizes) > 1:
            raise SpecError(f"view {view['id']!r} has photos of different sizes {sorted(sizes)}: take them with one camera")
    if sum(len(p[0]) for p in pictures.values()) > MAX_BYTES:
        raise SpecError("the photos are over 60 MB together: save them smaller")
    return pictures


def build(spec, base, out):
    pictures = load(spec, base)
    if out.exists():
        raise SpecError(f"{out} already exists: give a new folder, so no old photo is published")
    options = {o["id"]: o["label"] for o in spec["options"]}
    order = list(options)
    if spec.get("blind"):
        order.sort(key=lambda o: hashlib.sha256(b"".join(pictures[v["id"], o][0] for v in spec["views"])).hexdigest())
        options = {o: f"Option {chr(65 + i)}" for i, o in enumerate(order)}
    e = html.escape
    out.mkdir(parents=True)
    body = []
    for view in spec["views"]:
        cells = []
        for i, o in enumerate(order):
            data, ext, (w, h) = pictures[view["id"], o]
            name = f"{view['id']}-{i + 1}.{ext}"
            (out / name).write_bytes(data)
            alt = e(f"{options[o]}, {view['label']}")
            cells.append(f'<figure><figcaption>{e(options[o])}</figcaption><button><img src="{name}" alt="{alt}" '
                         f'width="{w}" height="{h}"></button></figure>')
        body.append(f'<section><h2>{e(view["label"])}</h2><div class="row">{"".join(cells)}</div></section>')
    if spec.get("facts"):
        rows = "".join(f"<li>{e(f['label'])}: " + "; ".join(f"{e(options[o])} {e(str(f['values'][o]))}" for o in order)
                       + "</li>" for f in spec["facts"])
        body.append(f"<section><h2>Numbers</h2><ul>{rows}</ul></section>")
    flaws = "".join(f"<li>{e(options[o])}: {e('; '.join(spec['known_flaws'][o]) or 'none found')}</li>" for o in order)
    body.append(f"<section><h2>What I can still see wrong</h2><ul>{flaws}</ul></section>")
    title = e(spec["title"])
    page = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{title}</title>'
            f'<meta name="claude:search" content="{title}: photos of the options side by side, view by view, to compare and choose.">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><style>{STYLE}</style></head>'
            f'<body style="--n:{len(order)}"><header><h1>{e(spec["question"])}</h1>'
            f"<p>Select a photo to enlarge it, then switch between options in the same spot. Answer in the chat.</p></header>"
            f'{"".join(body)}<dialog aria-label="Enlarged photo"><div><strong></strong><button class="swap">Next option</button>'
            f'<button class="close">Close</button></div><img src="data:," alt=""></dialog><script>{SCRIPT}</script></body></html>\n')
    (out / "index.html").write_text(page)
    if spec.get("blind"):
        labels = {o["id"]: o["label"] for o in spec["options"]}
        key = {options[o]: {"id": o, "label": labels[o]} for o in order}
        out.with_name(out.name + ".key.json").write_text(json.dumps(key, indent=2) + "\n")


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    path, out = pathlib.Path(argv[0]), pathlib.Path(argv[1])
    try:
        build(json.loads(path.read_text()), path.resolve().parent, out)
    except (SpecError, OSError, ValueError, KeyError, TypeError) as err:
        print(f"photo_page: {type(err).__name__}: {err}", file=sys.stderr)
        return 1
    print(f"wrote {out}/index.html and {len(list(out.iterdir())) - 1} photos")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
