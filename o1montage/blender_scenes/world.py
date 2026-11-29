"""Runs INSIDE Blender: an imaginary night world (sky, moon, stars, dunes, rocks, mountains), optional rigged character,
optional full-3D procedural product on a podium, the 3D title standing in the scene, and a camera move through it."""
import bpy, json, sys, math, random, os
import bmesh

P = json.load(open(sys.argv[sys.argv.index("--") + 1]))
W, H, FPS, N = P["width"], P["height"], P["fps"], int(P["frames"])
random.seed(P.get("seed", 7))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
sc.render.fps = FPS
sc.view_settings.view_transform = "Standard"
sc.render.image_settings.file_format = "PNG"
sc.render.engine = "BLENDER_EEVEE"
sc.eevee.taa_render_samples = P["samples"]
sc.eevee.use_soft_shadows = True
sc.eevee.use_bloom = True
sc.eevee.bloom_intensity = 0.12
sc.eevee.bloom_threshold = 0.9


def rgb(h, g=2.2):
    h = h.lstrip("#")
    return [(int(h[i:i + 2], 16) / 255) ** g for i in (0, 2, 4)]


def mat(name, color, rough=0.6, metal=0.0, emit=0.0, ecolor=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = rgb(color) + [1]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission"].default_value = rgb(ecolor or color) + [1]
        b.inputs["Emission Strength"].default_value = emit
    return m


def put(o, m, smooth=True):
    o.data.materials.append(m)
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = True
    return o


TH = P["theme"]
# ---- sky (world gradient by height)
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
nt = w.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
out = nt.nodes.new("ShaderNodeOutputWorld")
bg = nt.nodes.new("ShaderNodeBackground")
ramp = nt.nodes.new("ShaderNodeValToRGB")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
tc = nt.nodes.new("ShaderNodeTexCoord")
nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
mr = nt.nodes.new("ShaderNodeMapRange")
mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.5, 1.0
nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
ramp.color_ramp.elements[0].color = rgb(TH["horizon"]) + [1]
ramp.color_ramp.elements[1].color = rgb(TH["zenith"]) + [1]
nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 1.0
nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

# ---- dunes ground
bpy.ops.mesh.primitive_grid_add(x_subdivisions=120, y_subdivisions=120, size=140, location=(0, 40, 0))
gd = bpy.context.object
tex = bpy.data.textures.new("dune", "CLOUDS")
tex.noise_scale = 9.0
disp = gd.modifiers.new("d", "DISPLACE")
disp.texture = tex
disp.strength = 2.6
disp.mid_level = 0.45
# flatten the play area around the origin region so the stage stays level
vg = gd.vertex_groups.new(name="far")
for v in gd.data.vertices:
    d = math.hypot(v.co.x, v.co.y - 40 - 0) 
    wgt = 1.0 if (abs(v.co.x) > 9 or v.co.y > 22) else 0.0
    vg.add([v.index], wgt, "REPLACE")
disp.vertex_group = "far"
put(gd, mat("sand", TH["ground"], 0.95))

# stage disc
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=7.5, depth=0.12, location=(0, 4, -0.06))
st = put(bpy.context.object, mat("stage", TH["stage"], 0.5, 0.1))

# ---- moon
bpy.ops.mesh.primitive_uv_sphere_add(radius=5.5, location=(-34, 80, 16), segments=48, ring_count=24)
put(bpy.context.object, mat("moon", TH["moon"], 1.0, 0.0, 4.0, TH["moon"]))
# ---- stars
for _ in range(220):
    a, e = random.uniform(-1.3, 1.3), random.uniform(0.15, 1.1)
    r = 120
    bpy.ops.mesh.primitive_ico_sphere_add(radius=random.uniform(0.15, 0.4), subdivisions=1,
                                          location=(r * math.sin(a) * math.cos(e), r * math.cos(a) * math.cos(e) + 20, r * math.sin(e) + 3))
    put(bpy.context.object, mat("star", "#FFFFFF", 1.0, 0.0, 6.0), False)
# ---- mountains + rocks
for i in range(9):
    x = -60 + i * 15 + random.uniform(-4, 4)
    bpy.ops.mesh.primitive_cone_add(vertices=7, radius1=random.uniform(9, 16), depth=random.uniform(14, 30), location=(x, random.uniform(55, 80), 5))
    put(bpy.context.object, mat("mtn", TH["mountain"], 0.9), False)
for i in range(14):
    a = random.uniform(0.15, math.pi - 0.15)
    rr = random.uniform(6.2, 7.2) if i < 8 else random.uniform(9, 16)
    bpy.ops.mesh.primitive_ico_sphere_add(radius=random.uniform(0.3, 0.9), subdivisions=2, location=(rr * math.cos(a), 4 + rr * math.sin(a) * 0.9, 0.2))
    o = bpy.context.object
    o.scale = (random.uniform(0.8, 1.4), random.uniform(0.8, 1.3), random.uniform(0.5, 0.9))
    o.rotation_euler = (random.random(), random.random(), random.random())
    put(o, mat("rock", TH["rock"], 0.85), False)

# ---- lights
sun = bpy.data.lights.new("moonlight", "SUN")
sun.energy = 2.4
sun.color = (0.62, 0.72, 1.0)
sun.angle = math.radians(8)
so = bpy.data.objects.new("moonlight", sun)
sc.collection.objects.link(so)
so.rotation_euler = (math.radians(52), 0, math.radians(-38))
warm = bpy.data.lights.new("warm", "POINT")
warm.energy = 900
warm.color = rgb(TH["accent"], 1.0)
warm.shadow_soft_size = 1.2
wo = bpy.data.objects.new("warm", warm)
sc.collection.objects.link(wo)
wo.location = (1.5, 1.2, 2.4)

# ---- title standing in the world
rows = []
tot = 0.0
for L in P["lines"]:
    img = bpy.data.images.load(L["png"])
    img.colorspace_settings.name = "Non-Color"
    ww = L["scale"] * P["title_width"]
    hh = ww * L["h"] / L["w"]
    rows.append((img, ww, hh))
    tot += hh
tot += 0.3 * (len(rows) - 1)
y = P["title_z"] + tot / 2
S = int(P["slices"])
depth = P["title_depth"]
front, side = rgb(TH["title"]), rgb(TH["title_side"])


def alpha_emit(name, color, img, emit):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    for n in list(t.nodes):
        t.nodes.remove(n)
    o_ = t.nodes.new("ShaderNodeOutputMaterial")
    e_ = t.nodes.new("ShaderNodeEmission")
    e_.inputs["Color"].default_value = color + [1]
    e_.inputs["Strength"].default_value = emit
    tr = t.nodes.new("ShaderNodeBsdfTransparent")
    mx = t.nodes.new("ShaderNodeMixShader")
    tx = t.nodes.new("ShaderNodeTexImage")
    tx.image = img
    tx.extension = "CLIP"
    t.links.new(tx.outputs["Alpha"], mx.inputs["Fac"])
    t.links.new(tr.outputs["BSDF"], mx.inputs[1])
    t.links.new(e_.outputs["Emission"], mx.inputs[2])
    t.links.new(mx.outputs["Shader"], o_.inputs["Surface"])
    m.blend_method = "BLEND"
    m.shadow_method = "NONE"
    return m


for img, ww, hh in rows:
    cy = y - hh / 2
    y -= hh + 0.3
    for i in range(S):
        k = i / max(S - 1, 1)
        col = front if i == 0 else [c * (0.5 + 0.5 * (1 - k)) for c in side]
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, P["title_y"] + i * depth / S, cy), rotation=(math.pi / 2, 0, 0))
        o = bpy.context.object
        o.scale = (ww, hh, 1)
        o.data.materials.append(alpha_emit(f"t{i}", col, img, 1.6 if i == 0 else 0.9))

# ---- full 3D procedural product (lathe), on a podium
if P.get("product"):
    kind = P["product"]
    prof = {  # (radius, height) profile, revolved around Z: real 3D with true sides
        "bottle": [(0, 0), (0.42, 0), (0.46, 0.04), (0.46, 0.95), (0.40, 1.1), (0.16, 1.28), (0.14, 1.5), (0.17, 1.52), (0.17, 1.62), (0, 1.62)],
        "can": [(0, 0), (0.36, 0), (0.38, 0.03), (0.38, 1.1), (0.34, 1.14), (0.30, 1.16), (0, 1.16)],
        "jar": [(0, 0), (0.55, 0), (0.58, 0.05), (0.58, 0.7), (0.5, 0.78), (0.5, 0.86), (0.54, 0.88), (0.54, 1.02), (0, 1.02)],
    }[kind]
    me = bpy.data.meshes.new("prod")
    me.from_pydata([(r, 0, z) for r, z in prof], [(i, i + 1) for i in range(len(prof) - 1)], [])
    po = bpy.data.objects.new("prod", me)
    sc.collection.objects.link(po)
    sw = po.modifiers.new("lathe", "SCREW")
    sw.angle = math.radians(360)
    sw.steps = sw.render_steps = 64
    sw.axis = "Z"
    sw.use_merge_vertices = True
    po.location = (P["product_x"], 2.4, 0.5)
    po.scale = (1.15, 1.15, 1.15)
    po.data.materials.append(mat("glass", TH["accent"], 0.12, 0.35))
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.95, depth=0.5, location=(P["product_x"], 2.4, 0.25))
    put(bpy.context.object, mat("podium", TH["stage"], 0.35, 0.25))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.95, minor_radius=0.03, location=(P["product_x"], 2.4, 0.5))
    put(bpy.context.object, mat("ring", TH["accent"], 0.3, 0.0, 5.0))
    po.parent_type = "OBJECT"

# ---- user 3D model (glTF/GLB/OBJ) as the product
if P.get("product_model"):
    before = set(bpy.data.objects)
    pm = P["product_model"]
    if pm.lower().endswith(".obj"):
        bpy.ops.wm.obj_import(filepath=pm)
    else:
        bpy.ops.import_scene.gltf(filepath=pm)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    if not meshes:
        print("O1_ERR model has no mesh")
        sys.exit(1)
    import mathutils
    pts = [o.matrix_world @ mathutils.Vector(c) for o in meshes for c in o.bound_box]
    mn = mathutils.Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = mathutils.Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    size = max(mx.z - mn.z, mx.x - mn.x, mx.y - mn.y)
    k = P["product_height"] / size if size > 0 else 1.0
    root = bpy.data.objects.new("pm_root", None)
    sc.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    cx, cy_ = (mn.x + mx.x) / 2, (mn.y + mx.y) / 2
    root.scale = (k, k, k)
    root.location = (P["product_x"] - cx * k, 2.4 - cy_ * k, 0.5 - mn.z * k)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.95, depth=0.5, location=(P["product_x"], 2.4, 0.25))
    put(bpy.context.object, mat("podium", TH["stage"], 0.35, 0.25))

# ---- character
arm = None
act = None
afps = P["action_fps"]
if P.get("model"):
    bpy.ops.import_scene.gltf(filepath=P["model"])
    arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name == "Mannequin":
            for m in o.data.materials:
                if m and m.use_nodes:
                    for n in m.node_tree.nodes:
                        if n.type == "BSDF_PRINCIPLED":
                            n.inputs["Base Color"].default_value = rgb(TH["character"]) + [1]
                            n.inputs["Roughness"].default_value = 0.5
    if arm is not None:
        want = P["anim"].lower()
        act = next((a for a in bpy.data.actions if a.name.lower().startswith(want)), None)
        if act is None:
            print("O1_ERR no such animation: " + P["anim"])
            sys.exit(1)
        arm.animation_data_create()
        arm.animation_data.action = act
        arm.location = (P["char_x"], 2.4, 0)
        arm.rotation_euler = (0, 0, math.radians(P["char_turn"]))
        for o in bpy.data.objects:
            if o.type == "MESH" and o.parent == arm:
                pass
f0, f1 = (act.frame_range if act else (1, 1))
alen = max(f1 - f0, 1.0)

# ---- camera
cam = bpy.data.cameras.new("cam")
cam.lens = P["lens"]
co = bpy.data.objects.new("cam", cam)
sc.collection.objects.link(co)
sc.camera = co
tgt = bpy.data.objects.new("tgt", None)
sc.collection.objects.link(tgt)
tc_ = co.constraints.new("TRACK_TO")
tc_.target = tgt
tc_.track_axis, tc_.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
os.makedirs(P["out_dir"], exist_ok=True)
D0, D1 = P["cam_start"], P["cam_end"]
for i in range(N):
    t = i / max(N - 1, 1)
    e = t * t * (3 - 2 * t)
    af = f0 + ((i / FPS) * afps) % alen
    sc.frame_set(int(af), subframe=af - int(af))
    # dolly from far/low to closer, drifting sideways and rising: a real move through the scene
    cy = D0 + (D1 - D0) * e
    co.location = (P["cam_x0"] + (P["cam_x1"] - P["cam_x0"]) * e, cy, P["cam_z0"] + (P["cam_z1"] - P["cam_z0"]) * e)
    tgt.location = (0, 4.2, P["look_z0"] + (P["look_z1"] - P["look_z0"]) * e)
    sc.render.filepath = f"{P['out_dir']}/f_{i + 1:04d}.png"
    bpy.ops.render.render(write_still=True)
print("O1_BLENDER_DONE")
