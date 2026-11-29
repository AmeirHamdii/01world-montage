"""Runs INSIDE Blender (blender -b -P title3d.py -- params.json). 3D title: the text mask is stacked in depth
(real geometry, real camera moves), so Arabic is shaped by our own text engine, never by Blender."""
import bpy, json, sys, math, mathutils

P = json.load(open(sys.argv[sys.argv.index("--") + 1]))
W, H, FPS = P["width"], P["height"], P["fps"]
N = int(P["frames"])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
sc.render.fps = FPS
sc.view_settings.view_transform = "Standard"
sc.frame_start, sc.frame_end = 1, N
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA" if P["transparent"] else "RGB"
sc.render.film_transparent = bool(P["transparent"])
sc.render.filepath = P["out_dir"] + "/f_"
eng = P["engine"]
if eng == "cycles":
    sc.render.engine = "CYCLES"
    sc.cycles.samples = P["samples"]
    sc.cycles.use_denoising = True
    sc.cycles.device = "CPU"
else:
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = P["samples"]


def hexrgb(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]


def lin(c):
    return [x ** 2.2 for x in c]


def emit_mat(name, color, img=None, alpha_img=None, textured=False, alpha_mul=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = lin(color) + [1]
    em.inputs["Strength"].default_value = 1.0
    if alpha_img:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = alpha_img
        tex.interpolation = "Linear"
        tex.extension = "CLIP"
        if textured:
            nt.links.new(tex.outputs["Color"], em.inputs["Color"])
        if alpha_mul != 1.0:
            mu = nt.nodes.new("ShaderNodeMath")
            mu.operation = "MULTIPLY"
            mu.inputs[1].default_value = alpha_mul
            nt.links.new(tex.outputs["Alpha"], mu.inputs[0])
            nt.links.new(mu.outputs["Value"], mix.inputs["Fac"])
        else:
            nt.links.new(tex.outputs["Alpha"], mix.inputs["Fac"])
        nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
        nt.links.new(em.outputs["Emission"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
        m.blend_method = "BLEND"
        m.shadow_method = "NONE"
        m.show_transparent_back = False
    else:
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


# background: radial gradient plane
bg1, bg2 = hexrgb(P["bg"]), hexrgb(P["bg2"])
bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 14, 0), rotation=(math.pi / 2, 0, 0))
bgp = bpy.context.object
m = bpy.data.materials.new("bg")
m.use_nodes = True
nt = m.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
out = nt.nodes.new("ShaderNodeOutputMaterial")
em = nt.nodes.new("ShaderNodeEmission")
ramp = nt.nodes.new("ShaderNodeValToRGB")
grad = nt.nodes.new("ShaderNodeTexGradient")
grad.gradient_type = "QUADRATIC_SPHERE"
tc = nt.nodes.new("ShaderNodeTexCoord")
mp = nt.nodes.new("ShaderNodeMapping")
mp.inputs["Location"].default_value = (-0.5, -0.5, 0)
nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
nt.links.new(mp.outputs["Vector"], grad.inputs["Vector"])
nt.links.new(grad.outputs["Fac"], ramp.inputs["Fac"])
ramp.color_ramp.elements[0].position = 0.0
ramp.color_ramp.elements[1].position = 0.9
ramp.color_ramp.elements[0].color = lin(bg2) + [1]
ramp.color_ramp.elements[1].color = lin(bg1) + [1]
nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
bgp.data.materials.append(m)
if P["transparent"]:
    bgp.hide_render = True

# text stack
front, side = hexrgb(P["front"]), hexrgb(P["side"])
total_h = 0.0
rows = []
for L in P["lines"]:
    img = bpy.data.images.load(L["png"])
    img.colorspace_settings.name = "sRGB" if L.get("textured") else "Non-Color"
    if L.get("textured"):
        img.alpha_mode = "STRAIGHT"
    w_world = L["scale"] * 6.0
    h_world = w_world * L["h"] / L["w"]
    rows.append((img, w_world, h_world, L.get("textured", False)))
    total_h += h_world
gap = 0.25
total_h += gap * (len(rows) - 1)
y = total_h / 2
depth = P["depth"]
S = int(P["slices"])
root = bpy.data.objects.new("title", None)
sc.collection.objects.link(root)
for img, ww, hh, tx in rows:
    cy = y - hh / 2
    y -= hh + gap
    for i in range(S):
        k = i / max(S - 1, 1)
        col = front if i == 0 else [side[j] * (0.55 + 0.45 * (1 - k)) for j in range(3)]
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, i * depth / S, cy), rotation=(math.pi / 2, 0, 0))
        o = bpy.context.object
        o.scale = (ww, hh, 1)
        o.data.materials.append(emit_mat(f"s{i}", col, alpha_img=img, textured=(tx and i == 0)))
        o.parent = root
    if tx and P.get("reflect", True):
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, cy - hh - 0.02), rotation=(math.pi / 2, 0, 0))
        r = bpy.context.object
        r.scale = (ww, -hh, 1)
        r.data.materials.append(emit_mat("refl", front, alpha_img=img, textured=True, alpha_mul=0.22))
        r.parent = root

# camera
cam = bpy.data.cameras.new("cam")
cam.lens = P["lens"]
co = bpy.data.objects.new("cam", cam)
sc.collection.objects.link(co)
sc.camera = co
tgt = bpy.data.objects.new("tgt", None)
sc.collection.objects.link(tgt)
tgt.location = (0, depth / 2, 0)
tc_ = co.constraints.new("TRACK_TO")
tc_.target = tgt
tc_.track_axis, tc_.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
D = P["distance"]
move = P["move"]
for f in range(1, N + 1):
    t = (f - 1) / max(N - 1, 1)
    e = t * t * (3 - 2 * t)
    if move == "orbit":
        yaw = math.radians(-26 + 52 * e)
        r = D * (1.12 - 0.17 * e)
        pos = (math.sin(yaw) * r, -math.cos(yaw) * r, 0.25 * r * (0.5 - e) * 0.6)
    elif move == "push":
        r = D * (1.6 - 0.6 * e)
        pos = (0.35 * r * (0.5 - e), -r, 0.1 * r)
    elif move == "rise":
        r = D * 1.05
        pos = (0, -r * math.cos(math.radians(-35 + 35 * e)), r * math.sin(math.radians(35 - 35 * e)))
    elif move == "swing":
        yaw = math.radians(42 - 48 * (1 - (1 - t) ** 3))
        r = D * (1.3 - 0.3 * (1 - (1 - t) ** 3))
        pos = (math.sin(yaw) * r, -math.cos(yaw) * r, 0.08 * r)
    else:
        pos = (0, -D, 0)
    co.location = pos
    co.keyframe_insert("location", frame=f)
    co.data.lens = P["lens"]

bpy.ops.render.render(animation=True)
print("O1_BLENDER_DONE")
