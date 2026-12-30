"""Shared body: one packed atlas per character and its baked maps (headless Blender, Cycles on the CPU).

Each part keeps its artist UVs in the layer 'src'; the layer 'atlas' packs every part into one square.
Colours are then set in numpy from a few baked passes, so a palette change needs no repainting.
"""
import bpy
import numpy as np

FAR = 40.0  # keeps the parts' UVs apart while packing, so only a part's own overlaps are merged


def pack(objects, importance):
    """Write the 'atlas' UV layer on each object: equal texel density, times each part's importance."""
    for i, o in enumerate(objects):
        me = o.data
        src = np.empty(len(me.loops) * 2)
        me.uv_layers["src"].data.foreach_get("uv", src)
        src = src.reshape(-1, 2)
        me.calc_loop_triangles()
        loops = np.array([t.loops[:] for t in me.loop_triangles])
        co = np.array([v.co[:] for v in me.vertices])
        vi = np.array([lp.vertex_index for lp in me.loops])
        a, b, c = (src[loops[:, k]] for k in range(3))
        uv_area = np.abs((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])).sum()
        p, q, r = (co[vi[loops[:, k]]] for k in range(3))
        area = np.linalg.norm(np.cross(q - p, r - p), axis=1).sum()
        scale = np.sqrt(area / max(uv_area, 1e-9)) * importance[o.name]
        layer = me.uv_layers.new(name="atlas")
        layer.data.foreach_set("uv", (src * scale + [FAR * i, 0]).ravel())
        me.uv_layers.active = layer
        layer.active_render = True
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(
        rotate=True, scale=True, merge_overlap=True, margin_method="ADD", margin=0.002, shape_method="CONCAVE"
    )
    bpy.ops.object.mode_set(mode="OBJECT")


def image(path, colorspace):
    img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


class Baker:
    def __init__(self, objects, parts, size):
        self.objects, self.parts, self.size = objects, parts, size
        sc = bpy.context.scene
        sc.render.engine = "CYCLES"
        sc.cycles.device = "CPU"
        sc.cycles.use_denoising = False
        sc.render.bake.margin = 6
        sc.render.bake.margin_type = "EXTEND"
        if sc.world is None:
            sc.world = bpy.data.worlds.new("bake")
        sc.world.light_settings.distance = 0.18
        for o in objects:
            o.data.materials.clear()
            o.data.materials.append(bpy.data.materials.new("bake_" + o.name))
            o.data.materials[0].use_nodes = True

    def run(self, kind, build, samples=1, non_color=True):
        """Bake one pass. build(nodes, links, part name) returns the socket (emission) or a BSDF normal socket."""
        target = bpy.data.images.new("t", self.size, self.size, float_buffer=True, is_data=non_color)
        for o in self.objects:
            tree = o.data.materials[0].node_tree
            tree.nodes.clear()
            out = tree.nodes.new("ShaderNodeOutputMaterial")
            if kind == "EMIT":
                shader = tree.nodes.new("ShaderNodeEmission")
                tree.links.new(build(tree, o.name), shader.inputs["Color"])
            else:
                shader = tree.nodes.new("ShaderNodeBsdfDiffuse")
                normal = build(tree, o.name) if build else None
                if normal:
                    tree.links.new(normal, shader.inputs["Normal"])
            tree.links.new(shader.outputs[0], out.inputs["Surface"])
            node = tree.nodes.new("ShaderNodeTexImage")
            node.image = target
            tree.nodes.active = node
        sc = bpy.context.scene
        sc.cycles.samples = samples
        bpy.ops.object.select_all(action="DESELECT")
        for o in self.objects:
            o.select_set(True)
        bpy.context.view_layer.objects.active = self.objects[0]
        bpy.ops.object.bake(type=kind)
        px = np.empty(self.size * self.size * 4, dtype=np.float32)
        target.pixels.foreach_get(px)
        bpy.data.images.remove(target)
        return px.reshape(self.size, self.size, 4)[:, :, :3]


    def occlusion(self, reach, samples):
        """How open to the light each point is, from 0 to 1, counting only what's nearer than `reach`: no light has a direction."""
        light = bpy.context.scene.world.light_settings
        before, light.distance = light.distance, reach
        px = self.run("AO", None, samples)[:, :, 0]
        light.distance = before
        return px


def texture(tree, img, layer="src"):
    uv = tree.nodes.new("ShaderNodeUVMap")
    uv.uv_map = layer
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tree.links.new(uv.outputs[0], tex.inputs[0])
    return tex.outputs["Color"]


def constant(tree, rgb):
    node = tree.nodes.new("ShaderNodeRGB")
    node.outputs[0].default_value = (*rgb, 1)
    return node.outputs[0]


def attribute(tree, name):
    node = tree.nodes.new("ShaderNodeAttribute")
    node.attribute_name = name
    return node.outputs["Vector"]


def noise(tree, scale, detail):
    pos = tree.nodes.new("ShaderNodeNewGeometry")
    n = tree.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    tree.links.new(pos.outputs["Position"], n.inputs["Vector"])
    return n.outputs[0]


def combine(tree, *sockets):
    node = tree.nodes.new("ShaderNodeCombineXYZ")
    for i, s in enumerate(sockets):
        tree.links.new(s, node.inputs[i])
    return node.outputs[0]


def height(tree):
    pos = tree.nodes.new("ShaderNodeNewGeometry")
    sep = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(pos.outputs["Position"], sep.inputs[0])
    return sep.outputs[2]


def normal_map(tree, img):
    node = tree.nodes.new("ShaderNodeNormalMap")
    node.uv_map = "src"
    tree.links.new(texture(tree, img), node.inputs["Color"])
    return node.outputs[0]


def to_srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def halve(px, times):
    for _ in range(times):
        px = (px[0::2, 0::2] + px[1::2, 0::2] + px[0::2, 1::2] + px[1::2, 1::2]) / 4
    return px


def save(px, path, quality=None):
    size = px.shape[0]
    img = bpy.data.images.new("out", size, size, alpha=px.shape[2] == 4)
    img.colorspace_settings.name = "sRGB"
    rgba = np.ones((size, size, 4), dtype=np.float32)
    rgba[:, :, :px.shape[2]] = np.clip(px, 0, 1)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = str(path)
    img.file_format = "JPEG" if quality else "PNG"
    img.save(quality=quality or 0)
    bpy.data.images.remove(img)
