"""Runs INSIDE Blender: a rigged glTF character playing one of its animations, lit, with a camera move."""
import bpy, json, sys, math, mathutils

P = json.load(open(sys.argv[sys.argv.index("--") + 1]))
W, H, FPS, N = P["width"], P["height"], P["fps"], int(P["frames"])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
sc.render.fps = FPS
sc.view_settings.view_transform = "Standard"
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA" if P["transparent"] else "RGB"
sc.render.film_transparent = bool(P["transparent"])
sc.render.engine = "BLENDER_EEVEE"
sc.eevee.taa_render_samples = P["samples"]
sc.eevee.use_soft_shadows = True


def hexrgb(h):
    h = h.lstrip("#")
    return [(int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)]


bpy.ops.import_scene.gltf(filepath=P["model"])
arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
for hp in P.get("hair", []):   # hair/beard meshes rigged to the same bones: re-point them at the base armature
    b4_ = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=hp)
    for o in [o for o in bpy.data.objects if o not in b4_]:
        if o.type == "ARMATURE":
            bpy.data.objects.remove(o, do_unlink=True)
        elif o.type == "MESH":
            for md in o.modifiers:
                if md.type == "ARMATURE":
                    md.object = arm
            o.parent = arm
            if P.get("hair_color"):
                for m in o.data.materials:
                    if m and m.use_nodes:
                        for n_ in m.node_tree.nodes:
                            if n_.type == "BSDF_PRINCIPLED":
                                bc = n_.inputs["Base Color"]
                                col = hexrgb(P["hair_color"]) + [1]
                                if bc.links:   # textured hair: tint by multiply
                                    src = bc.links[0].from_socket
                                    mx = m.node_tree.nodes.new("ShaderNodeMixRGB")
                                    mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1.0
                                    mx.inputs[2].default_value = col
                                    m.node_tree.links.new(src, mx.inputs[1])
                                    m.node_tree.links.new(mx.outputs[0], bc)
                                else:
                                    bc.default_value = col
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
if P.get("hair_color"):
    for o in bpy.data.objects:
        if o.type == "MESH" and "yebrow" in o.name and not o.name.startswith("Hair"):
            for m in o.data.materials:
                if m and m.use_nodes:
                    for n_ in m.node_tree.nodes:
                        if n_.type == "BSDF_PRINCIPLED":
                            bc = n_.inputs["Base Color"]; col = hexrgb(P["hair_color"]) + [1]
                            if bc.links:
                                mx = m.node_tree.nodes.new("ShaderNodeMixRGB"); mx.blend_type = "MULTIPLY"
                                mx.inputs[0].default_value = 1.0; mx.inputs[2].default_value = col
                                m.node_tree.links.new(bc.links[0].from_socket, mx.inputs[1]); m.node_tree.links.new(mx.outputs[0], bc)
                            else:
                                bc.default_value = col
if P.get("anim_model"):   # base character + animations from another file with the same rig (UE-style names)
    before_ = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=P["anim_model"], automatic_bone_orientation=False)
    for o in [o for o in bpy.data.objects if o not in before_]:
        bpy.data.objects.remove(o, do_unlink=True)
if P.get("list"):
    print("O1_ANIMS " + json.dumps(sorted(a.name for a in bpy.data.actions)))
    sys.exit(0)
act = None
if arm is not None:
    want = P["anim"].lower()
    for a in bpy.data.actions:
        if a.name.lower().split("|")[-1].startswith(want):
            act = a
            break
    if act is None:
        print("O1_ERR no such animation: " + P["anim"] + " | " + ", ".join(sorted(a.name for a in bpy.data.actions)))
        sys.exit(1)
    arm.animation_data_create()
    arm.animation_data.action = act
f0, f1 = (act.frame_range if act else (1, 1))
alen = max(f1 - f0, 1.0)
afps = P["action_fps"]

import mathutils
def zrange():
    dg = bpy.context.evaluated_depsgraph_get(); zs = []
    for o in meshes:
        e = o.evaluated_get(dg)
        for c in e.bound_box:
            zs.append((e.matrix_world @ mathutils.Vector(c)).z)
    return min(zs), max(zs)
sc.frame_set(int(f0))
mn_, mx_ = zrange()
if arm is not None:
    arm.location.z -= mn_
    bpy.context.view_layer.update()
    mn_, mx_ = zrange()
hgt = max(mx_ - mn_, 0.1)
P["distance"] = hgt * P.get("dist_k", 2.0)
P["focus_z"] = mn_ + hgt * 0.55

OUTFITS = {   # name: [(label, bone prefixes, z low, z high, offset m, default colour, roughness)]
    "casual": [("top", ["spine", "clavicle", "upperarm"], 0.46, 1.0, 0.014, "#2F5D6B", 0.85),
               ("bottom", ["pelvis", "thigh", "calf"], 0.05, 0.62, 0.018, "#222B3A", 0.8),
               ("shoes", ["foot", "ball"], 0.0, 0.09, 0.012, "#EDEDED", 0.5)],
    "suit": [("top", ["spine", "clavicle", "upperarm", "lowerarm"], 0.43, 1.0, 0.020, "#1B1F2A", 0.65),
             ("bottom", ["pelvis", "thigh", "calf"], 0.05, 0.62, 0.016, "#1B1F2A", 0.65),
             ("shoes", ["foot", "ball"], 0.0, 0.09, 0.012, "#0B0B0D", 0.35)],
    "hoodie": [("top", ["spine", "clavicle", "upperarm", "lowerarm"], 0.42, 1.0, 0.024, "#FF8A70", 0.9),
               ("bottom", ["pelvis", "thigh", "calf"], 0.05, 0.62, 0.016, "#262A33", 0.85),
               ("shoes", ["foot", "ball"], 0.0, 0.09, 0.014, "#F2F2F2", 0.5)],
    "sport": [("top", ["spine", "clavicle", "upperarm"], 0.46, 1.0, 0.010, "#FF8A70", 0.7),
              ("bottom", ["pelvis", "thigh"], 0.27, 0.62, 0.012, "#101418", 0.7),
              ("shoes", ["foot", "ball"], 0.0, 0.09, 0.012, "#8FD6C4", 0.5)],
}


LOOSE = {"casual": 0.6, "suit": 0.9, "hoodie": 1.0, "sport": 0.1}


def make_outfit(name, colors):
    import bmesh
    body = max((o for o in bpy.data.objects if o.type == "MESH" and any(g.name == "pelvis" for g in o.vertex_groups)), key=lambda o: len(o.data.vertices))
    mw = body.matrix_world
    zs = [(mw @ v.co).z for v in body.data.vertices]
    z0, z1 = min(zs), max(zs)
    gn = [g.name for g in body.vertex_groups]
    out = []
    for gi, (label, pre, zl, zh, off, dcol, rough) in enumerate(OUTFITS[name]):
        col = colors[gi] if gi < len(colors) and colors[gi] else dcol
        bm = bmesh.new()
        bm.from_mesh(body.data)
        dl = bm.verts.layers.deform.active
        keep = set()
        for v in bm.verts:
            w = sum(wt for g, wt in v[dl].items() if any(gn[g].startswith(p) for p in pre))
            zn = ((mw @ v.co).z - z0) / (z1 - z0)
            if w >= 0.5 and zl <= zn <= zh:
                keep.add(v.index)
        bad = [f for f in bm.faces if not all(v.index in keep for v in f.verts)]
        bmesh.ops.delete(bm, geom=bad, context="FACES")
        for v in [v for v in bm.verts if not v.link_faces]:
            bm.verts.remove(v)
        bm.normal_update()
        for v in bm.verts:
            ws = sum(wt for g, wt in v[dl].items() if gn[g].startswith("spine")) if label == "top" else 0.0
            v.co += v.normal * off * (1.0 + LOOSE[name] * min(ws, 1.0) * 1.5)
        me = bpy.data.meshes.new("g_" + label)
        bm.to_mesh(me)
        bm.free()
        ob = body.copy()
        ob.data = me
        ob.name = "outfit_" + label
        for g_ in body.vertex_groups:   # names live on the mesh: recreate them in the same order
            ob.vertex_groups.new(name=g_.name)
        bpy.context.scene.collection.objects.link(ob)
        ob.shape_key_clear() if ob.data.shape_keys else None
        for md in list(ob.modifiers):
            if md.type != "ARMATURE":
                ob.modifiers.remove(md)
        m = bpy.data.materials.new("cloth_" + label)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = hexrgb(col) + [1]
        b.inputs["Roughness"].default_value = rough
        b.inputs["Specular"].default_value = 0.25
        me.materials.clear()
        me.materials.append(m)
        me.use_auto_smooth = False
        for p_ in me.polygons:
            p_.use_smooth = True
        sd = ob.modifiers.new("thick", "SOLIDIFY")
        sd.thickness = 0.006
        sd.offset = -1
        out.append(ob)
    return out


if P.get("outfit"):
    outfit_objs = make_outfit(P["outfit"], P.get("outfit_colors") or [])
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
# body colour
if P.get("body"):
    for o in meshes:
        for m in o.data.materials:
            if m and m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        n.inputs["Base Color"].default_value = hexrgb(P["body"]) + [1]
                        n.inputs["Roughness"].default_value = 0.55

if P.get("style") == "clay":   # one grey diffuse material on everything, AO on: the layout look
    cm = bpy.data.materials.new("clay")
    cm.use_nodes = True
    cb = cm.node_tree.nodes["Principled BSDF"]
    cb.inputs["Base Color"].default_value = (0.42, 0.42, 0.42, 1)
    cb.inputs["Roughness"].default_value = 0.85
    cb.inputs["Specular"].default_value = 0.15
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.data.materials.clear()
            o.data.materials.append(cm)
    sc.eevee.use_gtao = True
    sc.eevee.gtao_distance = 0.5
    P["ground"], P["bg"] = "#6A6A6A", "#8C8C8C"

# ground + background + light
if not P["transparent"] and not P.get("env"):
    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=3.2, fill_type="NGON", location=(0, 0, -0.002))
    g = bpy.context.object
    gm = bpy.data.materials.new("ground")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = hexrgb(P["ground"]) + [1]
    gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    g.data.materials.append(gm)
w = bpy.data.worlds.new("w")
sc.world = w
w.use_nodes = True
bgn = w.node_tree.nodes["Background"]
bgn.inputs["Color"].default_value = hexrgb(P["bg"]) + [1]
bgn.inputs["Strength"].default_value = 0.9
if P.get("hdri"):
    env = w.node_tree.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(P["hdri"])
    nt_ = w.node_tree
    lp = nt_.nodes.new("ShaderNodeLightPath")
    mixc = nt_.nodes.new("ShaderNodeMixRGB")
    mixc.inputs[1].default_value = env_color = hexrgb(P["bg"]) + [1]   # what the camera sees
    nt_.links.new(lp.outputs["Is Camera Ray"], mixc.inputs["Fac"])
    nt_.links.new(env.outputs["Color"], mixc.inputs[1])              # lighting comes from the HDRI
    mixc.inputs[2].default_value = env_color
    nt_.links.new(mixc.outputs["Color"], bgn.inputs["Color"])
    bgn.inputs["Strength"].default_value = P.get("hdri_strength", 1.0)

if P.get("env") == "office":
    import random
    rnd = random.Random(11)
    sc.eevee.use_gtao = True
    sc.eevee.gtao_distance = 0.8
    sc.eevee.use_ssr = True
    sc.eevee.use_bloom = True
    sc.eevee.bloom_threshold = 1.0
    sc.eevee.bloom_intensity = 0.08
    def pmat(name, col, rough=0.6, metal=0.0, alpha=1.0, emit=None):
        m_ = bpy.data.materials.new(name)
        m_.use_nodes = True
        b_ = m_.node_tree.nodes["Principled BSDF"]
        b_.inputs["Base Color"].default_value = hexrgb(col) + [1]
        b_.inputs["Roughness"].default_value = rough
        b_.inputs["Metallic"].default_value = metal
        if alpha < 1:
            b_.inputs["Alpha"].default_value = alpha
            m_.blend_method = "BLEND"
        if emit:
            b_.inputs["Emission"].default_value = hexrgb(emit) + [1]
            b_.inputs["Emission Strength"].default_value = 6.0
        return m_
    def box(name, loc, size, m_):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
        o_ = bpy.context.object
        o_.name = name
        o_.scale = size
        o_.data.materials.append(m_)
        return o_
    M = dict(floor=pmat("carpet", "#3B4048", 0.9), wall=pmat("wall", "#E9E6DF", 0.85), wood=pmat("wood", "#8A5A36", 0.45),
             white=pmat("deskwhite", "#F1F1F1", 0.4), dark=pmat("dark", "#15171B", 0.5), metal=pmat("metal", "#9AA0A8", 0.3, 0.9),
             chair=pmat("chair", "#2F5D6B", 0.7), glass=pmat("glass", "#BFE6EE", 0.05, 0.0, 0.14), leaf=pmat("leaf", "#2E7D4F", 0.7),
             pot=pmat("pot", "#E8E2D6", 0.6), accent=pmat("accent", "#FF8A70", 0.6), sky=pmat("sky", "#FFFFFF", 1.0, 0.0, 1.0, "#CFE6FF"),
             lamp=pmat("lamp", "#FFFFFF", 1.0, 0.0, 1.0, "#FFF4E0"))
    RW, RD, RH = 14.0, 22.0, 3.2
    box("floor", (0, 8, -0.02), (RW, RD, 0.04), M["floor"])
    box("ceil", (0, 8, RH + 0.02), (RW, RD, 0.04), M["wall"])
    box("backwall", (0, 8 + RD / 2, RH / 2), (RW, 0.1, RH), M["wall"])
    box("lwall", (-RW / 2, 8, RH / 2), (0.1, RD, RH), M["wall"])
    box("rwall", (RW / 2, 8, RH / 2), (0.1, RD, RH), M["wall"])
    # window band on the right wall (bright sky), accent stripe on back wall
    box("window", (RW / 2 - 0.07, 6, 1.7), (0.02, 9, 1.5), M["sky"])
    box("stripe", (0, 8 + RD / 2 - 0.07, 1.4), (6, 0.02, 0.5), M["accent"])
    # ceiling light panels
    for ix in (-3.5, 0, 3.5):
        for iy in (1, 5, 9, 13):
            box("panel", (ix, iy, RH - 0.01), (1.6, 0.5, 0.02), M["lamp"])
    for ix, iy in ((-3.5, 3), (3.5, 3), (0, 8), (-3.5, 11), (3.5, 11)):
        ld = bpy.data.lights.new("ceil", "AREA")
        ld.energy, ld.size, ld.size_y, ld.shape = 600, 3.0, 3.0, "RECTANGLE"
        lo = bpy.data.objects.new("ceil", ld)
        sc.collection.objects.link(lo)
        lo.location = (ix, iy, RH - 0.1)
    def screen(loc, rot_z, img):
        sm_ = bpy.data.materials.new("scr")
        sm_.use_nodes = True
        nt_ = sm_.node_tree
        for n_ in list(nt_.nodes):
            nt_.nodes.remove(n_)
        im_ = nt_.nodes.new("ShaderNodeTexImage")
        im_.image = bpy.data.images.load(img)
        em_ = nt_.nodes.new("ShaderNodeEmission")
        em_.inputs["Strength"].default_value = 1.6
        ou_ = nt_.nodes.new("ShaderNodeOutputMaterial")
        nt_.links.new(im_.outputs["Color"], em_.inputs["Color"])
        nt_.links.new(em_.outputs[0], ou_.inputs[0])
        bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
        p_ = bpy.context.object
        p_.scale = (0.52, 0.30, 1)
        p_.rotation_euler = (math.radians(90), 0, rot_z)
        p_.data.materials.append(sm_)
    def workstation(x, y, face):   # face = +1 monitor looks towards -y (the camera), -1 away
        box("desk", (x, y, 0.73), (1.5, 0.75, 0.04), M["wood"])
        for lx in (-0.7, 0.7):
            box("leg", (x + lx, y, 0.36), (0.04, 0.65, 0.72), M["metal"])
        mz = 0.73 + 0.02
        yoff = 0.18 * face
        box("stand", (x, y + yoff, mz + 0.1), (0.05, 0.05, 0.2), M["metal"])
        box("bezel", (x, y + yoff, mz + 0.36), (0.56, 0.025, 0.34), M["dark"])
        screen((x, y + yoff - 0.0145 * face, mz + 0.36), 0 if face > 0 else math.pi, P["screens"][rnd.randrange(len(P["screens"]))])
        box("keyboard", (x, y - 0.12 * face, mz + 0.01), (0.42, 0.14, 0.02), M["dark"])
        box("mouse", (x + 0.35, y - 0.12 * face, mz + 0.015), (0.06, 0.1, 0.03), M["dark"])
        cy_ = y - 0.7 * face
        box("seat", (x, cy_, 0.47), (0.46, 0.46, 0.07), M["chair"])
        box("back", (x, cy_ - 0.22 * face, 0.75), (0.44, 0.06, 0.5), M["chair"])
        bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=0.4, location=(x, cy_, 0.24))
        bpy.context.object.data.materials.append(M["metal"])
        bpy.ops.mesh.primitive_cone_add(radius1=0.3, radius2=0.04, depth=0.07, location=(x, cy_, 0.05))
        bpy.context.object.data.materials.append(M["dark"])
    # open-plan rows behind the subject: monitors face the camera side so screens read on camera
    for row, y in enumerate((3.2, 5.6)):
        for x in (-4.6, -2.6, -0.6 if False else 2.6, 4.6):
            workstation(x, y, 1)
    # meeting room at the back-left: glass walls, table, chairs
    mx, my = -3.8, 10.5
    box("mtable", (mx, my, 0.74), (2.6, 1.1, 0.05), M["white"])
    box("mbase", (mx, my, 0.37), (0.2, 0.8, 0.72), M["metal"])
    for sx in (-1.0, -0.33, 0.33, 1.0):
        for sy in (-0.85, 0.85):
            box("mchair", (mx + sx, my + sy, 0.46), (0.45, 0.45, 0.06), M["chair"])
            box("mchairb", (mx + sx, my + sy + 0.22 * (1 if sy > 0 else -1), 0.72), (0.43, 0.06, 0.45), M["chair"])
    box("screenwall", (mx, my + 2.3, 1.6), (2.0, 0.04, 1.1), M["dark"])
    screen((mx, my + 2.27, 1.6), math.pi, P["screens"][0])
    box("glass1", (mx, my - 2.3, 1.5), (4.0, 0.03, 3.0), M["glass"])
    box("glass2", (mx + 2.0, my, 1.5), (0.03, 4.6, 3.0), M["glass"])
    # plants
    for (px, py) in ((-6.2, 1.0), (6.2, 2.0), (2.0, 13.5), (-6.2, 13.5)):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.25, depth=0.45, location=(px, py, 0.22))
        bpy.context.object.data.materials.append(M["pot"])
        for k in range(5):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=rnd.uniform(0.2, 0.32), location=(px + rnd.uniform(-0.18, 0.18), py + rnd.uniform(-0.18, 0.18), 0.7 + 0.18 * k))
            bpy.context.object.data.materials.append(M["leaf"])
    bgn.inputs["Strength"].default_value = 0.3

if P.get("env") == "neon-street":
    import random
    rnd = random.Random(7)
    sc.eevee.use_bloom = True
    sc.eevee.bloom_threshold = 0.8
    sc.eevee.bloom_intensity = 0.25
    sc.eevee.bloom_radius = 6.0
    sc.eevee.use_ssr = True
    sc.eevee.use_ssr_refraction = False
    sc.eevee.ssr_quality = 0.8
    bgn.inputs["Color"].default_value = (0.004, 0.008, 0.02, 1)
    bgn.inputs["Strength"].default_value = 1.0
    for l_ in list(w.node_tree.links):
        w.node_tree.links.remove(l_)
    def mat_emit(name, col, strength):
        m_ = bpy.data.materials.new(name)
        m_.use_nodes = True
        nt_ = m_.node_tree
        for n_ in list(nt_.nodes):
            nt_.nodes.remove(n_)
        e_ = nt_.nodes.new("ShaderNodeEmission")
        e_.inputs["Color"].default_value = col
        e_.inputs["Strength"].default_value = strength
        o_ = nt_.nodes.new("ShaderNodeOutputMaterial")
        nt_.links.new(e_.outputs[0], o_.inputs[0])
        return m_
    # wet road
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 12, -0.002))
    road = bpy.context.object
    rm = bpy.data.materials.new("road")
    rm.use_nodes = True
    rb = rm.node_tree.nodes["Principled BSDF"]
    rb.inputs["Base Color"].default_value = (0.012, 0.014, 0.02, 1)
    rb.inputs["Roughness"].default_value = 0.12
    rb.inputs["Metallic"].default_value = 0.5
    road.data.materials.append(rm)
    # buildings: lit windows through a brick texture, random per-brick colour
    bm = bpy.data.materials.new("bld")
    bm.use_nodes = True
    nt_ = bm.node_tree
    bp = nt_.nodes["Principled BSDF"]
    bp.inputs["Base Color"].default_value = (0.02, 0.025, 0.04, 1)
    bp.inputs["Roughness"].default_value = 0.6
    tc = nt_.nodes.new("ShaderNodeTexCoord")
    br = nt_.nodes.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = 1.2
    br.inputs["Mortar Size"].default_value = 0.35
    br.inputs["Mortar Smooth"].default_value = 0.0
    br.inputs["Brick Width"].default_value = 0.6
    br.inputs["Row Height"].default_value = 0.8
    br.inputs["Color1"].default_value = (0, 0, 0, 1)
    br.inputs["Color2"].default_value = (1.0, 0.65, 0.3, 1)
    br.inputs["Bias"].default_value = -0.4
    nt_.links.new(tc.outputs["Object"], br.inputs["Vector"])
    nt_.links.new(br.outputs["Color"], bp.inputs["Emission"])
    bp.inputs["Emission Strength"].default_value = 1.4
    for side in (-1, 1):
        y = 2.0
        while y < 30:
            d = rnd.uniform(3.5, 7.0)
            hh = rnd.uniform(6, 16)
            wd = rnd.uniform(3.0, 5.5)
            x = side * (3.6 + wd / 2 + rnd.uniform(0, 0.4))
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y + d / 2, hh / 2))
            b_ = bpy.context.object
            b_.scale = (wd, d, hh)
            b_.data.materials.append(bm)
            y += d + rnd.uniform(0.2, 1.0)
    # end-of-street wall so the sky is never empty
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 34, 9))
    ew = bpy.context.object
    ew.scale = (14, 1, 18)
    ew.data.materials.append(bm)
    # neon signs (text rendered by our own engine, so Arabic is shaped correctly) + coloured lights
    cols = [(1.0, 0.1, 0.55), (0.1, 0.9, 1.0), (1.0, 0.45, 0.08), (0.6, 0.3, 1.0)]
    for i, s_ in enumerate(P.get("signs", [])):
        side = -1 if i % 2 == 0 else 1
        col = cols[i % len(cols)]
        y = 4.5 + 3.2 * i
        h_sign = 1.1
        w_sign = h_sign * s_["w"] / s_["h"]
        bpy.ops.mesh.primitive_plane_add(size=1, location=(side * 3.55, y, 3.4 + 0.9 * (i % 2)))
        sp = bpy.context.object
        sp.rotation_euler = (math.radians(90), 0, math.radians(90 * side) * -1 + (math.pi if False else 0))
        sp.rotation_euler = (math.radians(90), 0, math.radians(-90 if side > 0 else 90))
        sp.scale = (w_sign, h_sign, 1)
        sm = bpy.data.materials.new(f"sign{i}")
        sm.use_nodes = True
        snt = sm.node_tree
        for n_ in list(snt.nodes):
            snt.nodes.remove(n_)
        im = snt.nodes.new("ShaderNodeTexImage")
        im.image = bpy.data.images.load(s_["png"])
        em = snt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = col + (1,)
        em.inputs["Strength"].default_value = 9.0
        tr = snt.nodes.new("ShaderNodeBsdfTransparent")
        mixs = snt.nodes.new("ShaderNodeMixShader")
        out_ = snt.nodes.new("ShaderNodeOutputMaterial")
        snt.links.new(im.outputs["Alpha"], mixs.inputs["Fac"])
        snt.links.new(tr.outputs[0], mixs.inputs[1])
        snt.links.new(em.outputs[0], mixs.inputs[2])
        snt.links.new(mixs.outputs[0], out_.inputs[0])
        sm.blend_method = "BLEND"
        sp.data.materials.append(sm)
        ld = bpy.data.lights.new(f"sl{i}", "POINT")
        ld.color, ld.energy, ld.shadow_soft_size = col, 900, 0.4
        lo = bpy.data.objects.new(f"sl{i}", ld)
        sc.collection.objects.link(lo)
        lo.location = (side * 2.6, y - 0.5, 3.0)
    # a few vertical neon tubes for depth
    for i in range(6):
        side = -1 if i % 2 else 1
        bpy.ops.mesh.primitive_cylinder_add(radius=0.04, depth=rnd.uniform(2, 4), location=(side * 3.5, 6 + i * 3.5, 4))
        cy = bpy.context.object
        cy.data.materials.append(mat_emit(f"tube{i}", cols[i % 4] + (1,), 12))

if P.get("lighting") == "duo" or (P.get("env") == "neon-street" and P.get("lighting") != "studio"):   # teal key front-left, warm orange rim behind-right, low fill
    def area(name, loc, col, watt, size):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy, ld.size, ld.color = watt, size, col
        lo = bpy.data.objects.new(name, ld)
        sc.collection.objects.link(lo)
        lo.location = loc
        c_ = lo.constraints.new("TRACK_TO")
        c_.target = tg_
        c_.track_axis, c_.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
    tg_ = bpy.data.objects.new("lt", None)
    sc.collection.objects.link(tg_)
    tg_.location = (0, 0, mn_ + hgt * 0.6)
    k = hgt / 1.8
    area("key", (-2.4 * k, -2.6 * k, mn_ + hgt * 1.1), (0.4, 0.85, 1.0), 1500 * k * k, 2.5 * k)
    area("rim", (2.6 * k, 2.2 * k, mn_ + hgt * 1.0), (1.0, 0.5, 0.15), 1300 * k * k, 1.5 * k)
    area("fill", (1.5 * k, -3.0 * k, mn_ + hgt * 0.5), (0.9, 0.75, 0.7), 120 * k * k, 3 * k)
    if P.get("hdri"):
        bgn.inputs["Strength"].default_value = 0.25
else:
    sun = bpy.data.lights.new("key", "SUN")
    sun.energy = 3.2
    sun.angle = math.radians(12)
    so = bpy.data.objects.new("key", sun)
    sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(50), math.radians(8), math.radians(35))
    rim = bpy.data.lights.new("rim", "SUN")
    rim.energy = 1.6
    ro = bpy.data.objects.new("rim", rim)
    sc.collection.objects.link(ro)
    ro.rotation_euler = (math.radians(70), 0, math.radians(-150))
    ro.data.color = (0.6, 0.8, 1.0)

cam = bpy.data.cameras.new("cam")
cam.lens = P["lens"]
co = bpy.data.objects.new("cam", cam)
sc.collection.objects.link(co)
sc.camera = co
tgt = bpy.data.objects.new("tgt", None)
sc.collection.objects.link(tgt)
tgt.location = (0, 0, P["focus_z"])
tc = co.constraints.new("TRACK_TO")
tc.target = tgt
tc.track_axis, tc.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
if P.get("shot") == "closeup":
    cam.lens = P["lens"] = max(P["lens"], 70)
    P["distance"] = hgt * 0.95
    P["focus_z"] = mn_ + hgt * 0.87
    cam.dof.use_dof = True
    cam.dof.focus_object = tgt
    cam.dof.aperture_fstop = 2.0
    sc.eevee.bokeh_max_size = 40
fg = None
if P.get("fg_prop"):
    b4_ = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=P["fg_prop"])
    new_ = [o for o in bpy.data.objects if o not in b4_]
    fg = bpy.data.objects.new("fg", None)
    sc.collection.objects.link(fg)
    for o in new_:
        if o.parent is None:
            o.parent = fg
    ms_ = [o for o in new_ if o.type == "MESH"]
    bpy.context.view_layer.update()
    ext = max(max(o.dimensions) for o in ms_) or 1.0
    fg.scale = (0.09 * hgt / ext,) * 3
if P.get("grade") == "cine":
    sc.view_settings.view_transform = "Filmic"
    sc.view_settings.look = "Medium High Contrast"
    sc.use_nodes = True
    nt = sc.node_tree
    for n_ in list(nt.nodes):
        nt.nodes.remove(n_)
    rl = nt.nodes.new("CompositorNodeRLayers")
    cb_ = nt.nodes.new("CompositorNodeColorBalance")
    cb_.correction_method = "LIFT_GAMMA_GAIN"
    cb_.lift = (0.92, 1.0, 1.06)
    cb_.gain = (1.06, 1.0, 0.92)
    el = nt.nodes.new("CompositorNodeEllipseMask")
    el.width, el.height = 0.95, 0.95
    bl_ = nt.nodes.new("CompositorNodeBlur")
    bl_.size_x = bl_.size_y = 220 if W > 1000 else 100
    bl_.use_relative = False
    mx = nt.nodes.new("CompositorNodeMixRGB")
    mx.blend_type = "MULTIPLY"
    mx.inputs[0].default_value = 0.55
    cp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], cb_.inputs["Image"])
    nt.links.new(el.outputs["Mask"], bl_.inputs["Image"])
    nt.links.new(cb_.outputs["Image"], mx.inputs[1])
    nt.links.new(bl_.outputs["Image"], mx.inputs[2])
    nt.links.new(mx.outputs["Image"], cp.inputs["Image"])
D, move, fz = P["distance"], P["move"], P["focus_z"]
import os
os.makedirs(P["out_dir"], exist_ok=True)
for i in range(N):
    t = i / max(N - 1, 1)
    e = t * t * (3 - 2 * t)
    af = f0 + ((i / FPS) * afps) % alen
    sc.frame_set(int(af), subframe=af - int(af))
    if move == "orbit":
        yaw = math.radians(-35 + 70 * e)
        r = D * (1.05 - 0.1 * e)
        pos = (math.sin(yaw) * r, -math.cos(yaw) * r, fz + 0.08 * D)
    elif move == "push":
        r = D * (1.5 - 0.5 * e)
        pos = (0.25 * r, -r, fz + 0.05 * D)
    elif move == "rise":
        a = math.radians(-8 + 38 * (1 - e))
        pos = (0.2 * D, -D * math.cos(a), fz + D * math.sin(a))
    else:
        pos = (0.3 * D, -D, fz + 0.06 * D)
    co.location = pos
    if P.get("shot") == "closeup":   # keep the subject on the left third whatever the camera angle
        f2 = mathutils.Vector((-pos[0], -pos[1], 0)).normalized()
        r2 = f2.cross(mathutils.Vector((0, 0, 1)))
        tgt.location = (r2.x * 0.04 * hgt, r2.y * 0.04 * hgt, P["focus_z"])
    if fg is not None:
        c_ = mathutils.Vector(pos)
        fwd = (mathutils.Vector((tgt.location.x, 0, P["focus_z"])) - c_).normalized()
        rgt = fwd.cross(mathutils.Vector((0, 0, 1))).normalized()
        fg.location = c_ + fwd * (D * 0.3) + rgt * (0.065 * D) + mathutils.Vector((0, 0, -0.05 * D))
        fg.rotation_euler = (0.3 + 0.4 * t, 0.2, 0.6 * t)
    sc.render.filepath = f"{P['out_dir']}/f_{i + 1:04d}.png"
    bpy.ops.render.render(write_still=True)
print("O1_BLENDER_DONE")
