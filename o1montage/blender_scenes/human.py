"""Runs INSIDE Blender 4.2 with the MPFB2 extension: builds a realistic human (MakeHuman-based, CC0 assets),
retargets a Quaternius/UE-skeleton animation onto it, lights it and renders frames with Cycles."""
import bpy, json, sys, math, os
import mathutils
from mathutils import Matrix, Quaternion, Vector

P = json.load(open(sys.argv[sys.argv.index("--") + 1]))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")
from bl_ext.user_default.mpfb.services import HumanService, TargetService, AssetService
AssetService.update_all_asset_lists()
sc = bpy.context.scene


def hexrgb(h):
    h = h.lstrip("#")
    return [(int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)]


def build_human():
    hi = HumanService._create_default_human_info_dict()
    hi["phenotype"].update({"gender": P.get("gender", 1.0), "age": P.get("age", 0.5), "muscle": P.get("muscle", 0.5),
                            "weight": P.get("weight", 0.5), "height": P.get("height_macro", 0.5)})
    if P.get("race"):
        hi["phenotype"]["race"].update(P["race"])
    hi["targets"] = [TargetService.translate_mhm_target_line_to_target_fragment(f"{k} {v}") for k, v in (P.get("face_targets") or {}).items()]
    hi["rig"] = "game_engine"
    hi["eyes"] = "high-poly/high-poly.mhclo"
    hi["eyebrows"] = P.get("eyebrows", "eyebrow003") + "/" + P.get("eyebrows", "eyebrow003") + ".mhclo"
    hi["eyelashes"] = "eyelashes02/eyelashes02.mhclo"
    hi["teeth"] = "teeth_base/teeth_base.mhclo"
    hi["tongue"] = "tongue01/tongue01.mhclo"
    if P.get("hair"):
        hi["hair"] = f"{P['hair']}/{P['hair']}.mhclo"
    hi["skin_mhmat"] = f"skins/{P['skin']}/{P['skin']}.mhmat"
    hi["skin_material_type"] = "ENHANCED_SSS"
    hi["clothes"] = [f"{c}/{c}.mhclo" for c in P.get("clothes", [])]
    s = HumanService.get_default_deserialization_settings()
    body = HumanService.deserialize_from_dict(hi, s)
    return body


def retarget(tgt, src, act, f0, f1, step=1):
    """Match each target bone's world orientation to the source pose (roll corrected), copy hip motion."""
    tmw = tgt.matrix_world.to_3x3().normalized()
    smw = src.matrix_world.to_3x3().normalized()
    smap = {b.name.lower(): b.name for b in src.data.bones}
    order = []
    def walk(b):
        order.append(b)
        for c in b.children:
            walk(c)
    for b in tgt.data.bones:
        if b.parent is None:
            walk(b)
    t_rest = {b.name: tmw @ b.matrix_local.to_3x3().normalized() for b in tgt.data.bones}
    s_rest = {n: smw @ src.data.bones[n].matrix_local.to_3x3().normalized() for n in src.data.bones.keys()}
    twist = {}
    for b in tgt.data.bones:
        sn = smap.get(b.name.lower())
        if sn:
            q = (s_rest[sn].inverted() @ t_rest[b.name]).to_quaternion()
            twist[b.name] = Quaternion((q.w, 0, q.y, 0)).normalized().to_matrix()
    tpel = tgt.data.bones["pelvis"].head_local.z * tgt.matrix_world.to_scale().z
    spel = src.data.bones[smap["pelvis"]].head_local.z * src.matrix_world.to_scale().z
    k = tpel / spel if spel else 1.0
    src.animation_data_create()
    src.animation_data.action = act
    tgt.animation_data_create()
    tact = bpy.data.actions.new("retarget")
    tgt.animation_data.action = tact
    for pb in tgt.pose.bones:
        pb.rotation_mode = "QUATERNION"
    n_out = 0
    f = f0
    while f <= f1 + 1e-6:
        sc.frame_set(int(f), subframe=f - int(f))
        bpy.context.view_layer.update()
        Ra = {}
        for b in order:
            pb = tgt.pose.bones[b.name]
            par = b.parent
            Rp = Ra[par.name] if par else Matrix.Identity(3)
            rest_par = (tmw @ par.matrix_local.to_3x3().normalized()) if par else None
            Rrl = ((tmw.inverted() @ rest_par).inverted() @ (tmw.inverted() @ t_rest[b.name])) if par else (tmw.inverted() @ t_rest[b.name])
            sn = smap.get(b.name.lower())
            if sn:
                Rs_pose = smw @ src.pose.bones[sn].matrix.to_3x3().normalized()
                Rt_world = Rs_pose @ twist[b.name]
                Rt_arm = tmw.inverted() @ Rt_world
                basis = (Rp @ Rrl).inverted() @ Rt_arm
                pb.rotation_quaternion = basis.to_quaternion()
                Ra[b.name] = Rt_arm
            else:
                pb.rotation_quaternion = (1, 0, 0, 0)
                Ra[b.name] = Rp @ Rrl
            pb.keyframe_insert("rotation_quaternion", frame=n_out + 1)
            if b.name == "pelvis":
                sp = src.pose.bones[smap["pelvis"]]
                d = (src.matrix_world @ sp.head) - (src.matrix_world @ src.data.bones[smap["pelvis"]].head_local)
                if P.get("root_motion", False) is False:
                    d.x = d.y = 0.0
                d = tmw.inverted() @ (d * k)
                pb.location = (Rp @ Rrl).inverted() @ d
                pb.keyframe_insert("location", frame=n_out + 1)
        n_out += 1
        f += step
    return n_out


def box(sc, name, loc, dim, col, rough=0.6, emit=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    o = bpy.context.object; o.name = name; o.scale = (dim[0] / 2, dim[1] / 2, dim[2] / 2)
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexrgb(col) + [1]; b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = hexrgb(col) + [1]; b.inputs["Emission Strength"].default_value = emit
    o.data.materials.append(m)
    return o


def office_set(sc, hexrgb):
    box(sc, "wallb", (0, 3.2, 1.5), (9, 0.1, 3), "#E9E2D2", 0.9)
    box(sc, "walll", (-3.6, 0, 1.5), (0.1, 9, 3), "#0E3A43", 0.9)
    box(sc, "win", (-3.53, 0.2, 1.7), (0.02, 3.2, 1.6), "#BFE6F2", 0.3, emit=6.0)
    box(sc, "rug", (0, 0.5, 0.01), (4, 4, 0.02), "#14505C", 1.0)
    box(sc, "desk", (1.9, 2.3, 0.74), (2.2, 0.8, 0.05), "#C9A27A", 0.5)
    for dx in (-1.0, 1.0):
        box(sc, "leg", (1.9 + dx, 2.3, 0.37), (0.05, 0.7, 0.74), "#222222", 0.5)
    box(sc, "mon", (1.6, 2.5, 1.12), (0.7, 0.04, 0.42), "#FFD9C9", 0.2, emit=2.5)
    box(sc, "mon2", (2.4, 2.5, 1.12), (0.7, 0.04, 0.42), "#8FD6C4", 0.2, emit=2.5)
    box(sc, "shelf", (-2.2, 3.05, 1.0), (1.8, 0.35, 2.0), "#2B2F33", 0.7)
    box(sc, "coral", (0, 3.12, 1.9), (1.4, 0.03, 0.08), "#FF8A70", 0.4, emit=4.0)
    box(sc, "chair", (0.6, 1.7, 0.45), (0.55, 0.55, 0.08), "#092830", 0.7)
    box(sc, "chairb", (0.6, 1.95, 0.75), (0.55, 0.08, 0.6), "#092830", 0.7)


class _MT:
    def __init__(self, name, nt):
        self.name = name; self.node_tree = nt; self.use_nodes = True


def tree_mats(mats):
    out = []
    for m in mats:
        if not m or not m.use_nodes: continue
        out.append(_MT(m.name, m.node_tree))
        for n in m.node_tree.nodes:
            if n.type == "GROUP" and n.node_tree: out.append(_MT(m.name, n.node_tree))
    return out


def tint_skin(body, tone):
    for m in tree_mats(body.data.materials):
        nt = m.node_tree
        for n in list(nt.nodes):
            if n.type == "BSDF_PRINCIPLED" and n.inputs["Base Color"].links:
                src = n.inputs["Base Color"].links[0].from_socket
                mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
                mix.inputs[0].default_value = 1.0
                mix.inputs[7].default_value = tone + [1]
                nt.links.new(src, mix.inputs[6]); nt.links.new(mix.outputs[2], n.inputs["Base Color"])


def main():
    body = build_human()
    for o in bpy.data.objects:
        if o.type == "MESH" and ("hair" in o.name.lower() or "short" in o.name.lower() or "long" in o.name.lower()):
            for m in o.data.materials:
                if m and m.use_nodes:
                    for n in m.node_tree.nodes:
                        if n.type == "BSDF_PRINCIPLED":
                            n.inputs["Base Color"].default_value = hexrgb(P.get("hair_color") or "#16110D") + [1]
                            for l in list(n.inputs["Base Color"].links): m.node_tree.links.remove(l)
    if P.get("skin_tone"):
        tint_skin(body, hexrgb(P["skin_tone"]))
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    for o in list(bpy.data.objects):
        if o.name == "Cube":
            bpy.data.objects.remove(o, do_unlink=True)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=P["anim_fbx"], automatic_bone_orientation=False)
    src = next(o for o in bpy.data.objects if o not in before and o.type == "ARMATURE")
    want = P["anim"].lower()
    act = next((a for a in bpy.data.actions if a.name.lower().split("|")[-1].startswith(want)), None)
    if act is None:
        print("O1_ERR no such animation: " + P["anim"])
        sys.exit(1)
    f0, f1 = act.frame_range
    src_fps = 30.0
    step = src_fps / P["fps"]
    n = retarget(rig, src, act, f0, f1, step)
    for o in [o for o in bpy.data.objects if o not in before]:   # the animation file's mannequin meshes + skeleton
        bpy.data.objects.remove(o, do_unlink=True)
    # stage
    sc.render.engine = "CYCLES"
    sc.cycles.samples = P["samples"]
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = P["width"], P["height"]
    sc.render.image_settings.file_format = "PNG"
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = hexrgb(P.get("bg", "#2A3038")) + [1]
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
    fl = bpy.context.object
    fm = bpy.data.materials.new("floor"); fm.use_nodes = True
    fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = hexrgb(P.get("ground", "#3A424D")) + [1]
    fm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8
    fl.data.materials.append(fm)
    tgt = bpy.data.objects.new("t", None); sc.collection.objects.link(tgt)
    cam = bpy.data.cameras.new("c"); cam.lens = P.get("lens", 50)
    co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
    tc = co.constraints.new("TRACK_TO"); tc.target = tgt; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
    def area(loc, e, size, col):
        l = bpy.data.lights.new("a", "AREA"); l.energy = e; l.size = size; l.color = col
        o = bpy.data.objects.new("a", l); sc.collection.objects.link(o); o.location = loc
        c = o.constraints.new("TRACK_TO"); c.target = tgt; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    area((-2.5, -3, 2.6), 700, 2.5, (1, 0.95, 0.9)); area((2.5, -2, 2.0), 250, 2.0, (0.8, 0.9, 1)); area((0, 2.5, 2.5), 400, 2.0, (1, 1, 1))
    if P.get("shot") == "medium":
        office_set(sc, hexrgb)
        tgt.location = (0, 0, 1.15); co.location = (1.2, -4.2, 1.35); co.data.lens = 50
    elif P.get("shot") == "face":
        tgt.location = (0, 0, 1.62); co.location = (0.0, -1.1, 1.64)
    else:
        tgt.location = (0, 0, 0.9); co.location = (0, -3.6, 1.1)
    os.makedirs(P["out_dir"], exist_ok=True)
    sel = P.get("frames") or list(range(n))
    for i in sel:
        sc.frame_set(i + 1)
        sc.render.filepath = f"{P['out_dir']}/f_{i + 1:04d}.png"
        bpy.ops.render.render(write_still=True)
    print("O1_BLENDER_DONE", n)


def still():
    import bmesh
    body = build_human()
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    for o in list(bpy.data.objects):
        if o.name == "Cube": bpy.data.objects.remove(o, do_unlink=True)
    sc.render.engine = "CYCLES"; sc.cycles.samples = P["samples"]; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = P["width"], P["height"]
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "Filmic" if "Filmic" in [t.identifier for t in bpy.types.ColorManagedViewSettings.bl_rna.properties["view_transform"].enum_items] else "AgX"
    tone = hexrgb(P.get("skin_tone", "#FFFFFF"))
    # skin: SSS, pores, roughness variation
    for m in tree_mats(body.data.materials):
        nt = m.node_tree; ln = nt.links
        for n in list(nt.nodes):
            if n.type != "BSDF_PRINCIPLED": continue
            n.subsurface_method = "RANDOM_WALK_SKIN"; n.inputs["Subsurface Weight"].default_value = 1.0; n.inputs["Subsurface IOR"].default_value = 1.4; n.inputs["Coat Weight"].default_value = 0.18; n.inputs["Coat Roughness"].default_value = 0.18
            n.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
            n.inputs["Subsurface Scale"].default_value = 0.008
            n.inputs["Roughness"].default_value = 0.42
            n.inputs["Specular IOR Level"].default_value = 0.45
            n.inputs["Sheen Weight"].default_value = 0.15
            tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexVoronoi"); nz.feature = "SMOOTH_F1"
            nz.inputs["Scale"].default_value = 420; nz.inputs["Smoothness"].default_value = 0.35
            bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.12; bp.inputs["Distance"].default_value = 0.0004
            ln.new(tc.outputs["Object"], nz.inputs["Vector"]); ln.new(nz.outputs["Distance"], bp.inputs["Height"])
            ln.new(bp.outputs["Normal"], n.inputs["Normal"])
            rr = nt.nodes.new("ShaderNodeMapRange"); n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 25
            rr.inputs["To Min"].default_value = 0.32; rr.inputs["To Max"].default_value = 0.58
            ln.new(tc.outputs["Object"], n2.inputs["Vector"]); ln.new(n2.outputs["Fac"], rr.inputs["Value"]); ln.new(rr.outputs["Result"], n.inputs["Roughness"])
            if n.inputs["Base Color"].links and P.get("skin_tone"):
                src = n.inputs["Base Color"].links[0].from_socket
                mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1
                mx.inputs[7].default_value = tone + [1]; ln.new(src, mx.inputs[6]); ln.new(mx.outputs[2], n.inputs["Base Color"])
    # eyes: wet cornea coat
    print("O1_MATS", [(o.name, [m.name if m else None for m in o.data.materials]) for o in bpy.data.objects if o.type=="MESH"])
    for o in bpy.data.objects:
        if o.type != "MESH": continue
        for m in o.data.materials:
            if m and m.use_nodes and ("eye" in m.name.lower() or "high-poly" in m.name.lower()) and "brow" not in m.name.lower() and "lash" not in m.name.lower():
                print("O1_EYE", m.name, [(n.type, n.name) for n in m.node_tree.nodes])
                for n in m.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        n.inputs["Coat Weight"].default_value = 1.0; n.inputs["Coat Roughness"].default_value = 0.0; n.inputs["Coat IOR"].default_value = 1.38
                        n.inputs["Roughness"].default_value = 0.15
                        if n.inputs["Base Color"].links and P.get("iris_color"):
                            # recolor only the saturated iris pixels of the eye texture (sclera and pupil keep their values)
                            _nt = m.node_tree; _src = n.inputs["Base Color"].links[0].from_socket
                            _sp = _nt.nodes.new("ShaderNodeSeparateColor"); _sp.mode = "HSV"; _nt.links.new(_src, _sp.inputs[0])
                            _mm = _nt.nodes.new("ShaderNodeMath"); _mm.operation = "MULTIPLY"; _mm.use_clamp = True; _mm.inputs[1].default_value = 4.0
                            _nt.links.new(_sp.outputs[1], _mm.inputs[0])
                            _mx = _nt.nodes.new("ShaderNodeMix"); _mx.data_type = "RGBA"; _mx.blend_type = "MIX"
                            _vv = _nt.nodes.new("ShaderNodeMix"); _vv.data_type = "RGBA"; _vv.blend_type = "MULTIPLY"; _vv.inputs[0].default_value = 1
                            _vv.inputs[7].default_value = hexrgb(P["iris_color"]) + [1]
                            _nt.links.new(_sp.outputs[2], _vv.inputs[6])
                            _nt.links.new(_mm.outputs[0], _mx.inputs[0]); _nt.links.new(_src, _mx.inputs[6]); _nt.links.new(_vv.outputs[2], _mx.inputs[7])
                            _nt.links.new(_mx.outputs[2], n.inputs["Base Color"])
            # cloth: fine weave bump + sheen
            if m and m.use_nodes and any(k in o.name.lower() for k in ("shirt", "suit", "casual", "pants", "jean")):
                nt = m.node_tree
                for n in nt.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        tc = nt.nodes.new("ShaderNodeTexCoord"); wv = nt.nodes.new("ShaderNodeTexChecker")
                        wv.inputs["Scale"].default_value = 1400
                        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.2; bp.inputs["Distance"].default_value = 0.0005
                        nt.links.new(tc.outputs["UV"], wv.inputs["Vector"]); nt.links.new(wv.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], n.inputs["Normal"])
                        n.inputs["Roughness"].default_value = 0.8; n.inputs["Sheen Weight"].default_value = 0.6; n.inputs["Sheen Roughness"].default_value = 0.4
    # hair: particle hair on a scalp group (fade: short sides, longer top)
    skin_o = body
    print("O1_DBG scale", tuple(body.scale), tuple(body.matrix_world.translation), body.parent and body.parent.name, tuple(rig.scale))
    head = next((g for g in skin_o.vertex_groups if g.name.lower() in ("head",)), None)
    mw = skin_o.matrix_world
    hv = [v for v in skin_o.data.vertices if any(skin_o.vertex_groups[g.group].name.lower() == "head" and g.weight > 0.5 for g in v.groups)]
    _masks = [m for m in skin_o.modifiers if m.type == "MASK"]
    for m in _masks: m.show_viewport = False
    bpy.context.view_layer.update()
    evm = skin_o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    print("O1_DBG ev", len(evm.vertices), len(skin_o.data.vertices), [m.type for m in skin_o.modifiers])
    for m in _masks: m.show_viewport = True
    zs = [(mw @ evm.vertices[v.index].co).z for v in hv]; zmax = max(zs)
    ys = [(mw @ evm.vertices[v.index].co).y for v in hv]; yface = min(ys)
    print("O1_DBG head", zmax, yface, len(hv))
    vg = skin_o.vertex_groups.new(name="scalp"); vl = skin_o.vertex_groups.new(name="hairlen"); vt = skin_o.vertex_groups.new(name="toph")
    for v in hv:
        wv = mw @ evm.vertices[v.index].co
        top = zmax - wv.z
        if top < 0.115 and (wv.y > yface + 0.05 or top < 0.035):
            vg.add([v.index], 1.0, "REPLACE")
            vl.add([v.index], 1.0, "REPLACE")
            if top < 0.045: vt.add([v.index], 1.0, "REPLACE")
    # stubble shell on the sides (fade): copy of the scalp faces, pushed out 1.2 mm, speckled transparent gradient
    import bmesh
    me = skin_o.data
    sg = {v.index for v in hv if any(skin_o.vertex_groups[g.group].name == "scalp" and g.weight > 0 for g in v.groups)}
    bm = bmesh.new(); bm.from_mesh(evm); bm.faces.ensure_lookup_table()
    drop = [f for f in bm.faces if not all(v.index in sg for v in f.verts)]
    bmesh.ops.delete(bm, geom=drop, context="FACES")
    bm.verts.ensure_lookup_table()
    for v in bm.verts:
        v.co = v.co + v.normal * 0.0012
    sme = bpy.data.meshes.new("stubble"); bm.to_mesh(sme); bm.free()
    sh = bpy.data.objects.new("stubble", sme); sc.collection.objects.link(sh); sh.matrix_world = skin_o.matrix_world
    smat = bpy.data.materials.new("stubble"); smat.use_nodes = True
    nt = smat.node_tree; nt.nodes.clear(); ln = nt.links
    out = nt.nodes.new("ShaderNodeOutputMaterial"); mixs = nt.nodes.new("ShaderNodeMixShader")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); pb = nt.nodes.new("ShaderNodeBsdfPrincipled")
    pb.inputs["Base Color"].default_value = hexrgb(P.get("hair_color") or "#14100D") + [1]; pb.inputs["Roughness"].default_value = 0.55
    tcn = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    zz = nt.nodes.new("ShaderNodeMapRange"); zz.inputs["From Min"].default_value = zmax - 0.10; zz.inputs["From Max"].default_value = zmax - 0.05
    ln.new(tcn.outputs["Object"], sep.inputs[0]); ln.new(sep.outputs["Z"], zz.inputs["Value"])
    nz2 = nt.nodes.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 2500; nz2.inputs["Detail"].default_value = 1
    ln.new(tcn.outputs["Object"], nz2.inputs["Vector"])
    add_ = nt.nodes.new("ShaderNodeMath"); add_.operation = "ADD"; sub_ = nt.nodes.new("ShaderNodeMath"); sub_.operation = "SUBTRACT"; sub_.inputs[1].default_value = 0.5
    ln.new(nz2.outputs["Fac"], sub_.inputs[0]); ln.new(sub_.outputs[0], add_.inputs[0]); ln.new(zz.outputs["Result"], add_.inputs[1])
    mul_ = nt.nodes.new("ShaderNodeMath"); mul_.operation = "MULTIPLY"; mul_.inputs[1].default_value = 1.0; mul_.use_clamp = True
    ln.new(add_.outputs[0], mul_.inputs[0])
    ln.new(mul_.outputs[0], mixs.inputs[0]); ln.new(tr.outputs[0], mixs.inputs[1]); ln.new(pb.outputs[0], mixs.inputs[2]); ln.new(mixs.outputs[0], out.inputs[0])
    sme.materials.append(smat)
    bpy.context.view_layer.objects.active = skin_o
    skin_o.modifiers.new("hair", "PARTICLE_SYSTEM")
    ps = skin_o.particle_systems[-1]; st = ps.settings
    st.type = "HAIR"; st.count = 12000; st.hair_length = 0.07; st.hair_step = 4
    ps.vertex_group_density = "toph"; ps.vertex_group_length = "hairlen"
    st.child_type = "INTERPOLATED"; st.rendered_child_count = 12
    st.child_length = 1.0; st.clump_factor = 0.4; st.roughness_endpoint = 0.05; st.child_radius = 0.003; st.roughness_1 = 0.01; st.roughness_2 = 0.01; st.clump_factor = 0.8; st.brownian_factor = 0.0; st.child_roundness = 1.0; st.use_parent_particles = False
    st.radius_scale = 0.0012; st.root_radius = 1.0; st.tip_radius = 0.5
    st.use_hair_bspline = True
    
    st.hair_length = P.get("hair_len", 0.017)
    hm = bpy.data.materials.new("hairmat"); hm.use_nodes = True
    hn = hm.node_tree.nodes; hn.clear()
    out = hn.new("ShaderNodeOutputMaterial"); hb = hn.new("ShaderNodeBsdfHairPrincipled")
    hb.parametrization = "COLOR"; hb.inputs["Color"].default_value = hexrgb(P.get("hair_color") or "#14100D") + [1]
    hb.inputs["Roughness"].default_value = 0.3; hb.inputs["Radial Roughness"].default_value = 0.35; hb.inputs["Coat"].default_value = 0.1
    hm.node_tree.links.new(hb.outputs[0], out.inputs[0])
    skin_o.data.materials.append(hm); st.material = len(skin_o.data.materials)
    # lighting: HDRI + 3 point
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes["Background"]; et = nt.nodes.new("ShaderNodeTexEnvironment")
    et.image = bpy.data.images.load(P["hdri"]); nt.links.new(et.outputs[0], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 0.8
    tgt = bpy.data.objects.new("t", None); sc.collection.objects.link(tgt)
    hz = zmax - 0.2
    tgt.location = (0, 0, hz)
    cam = bpy.data.cameras.new("c"); cam.lens = P.get("lens", 85)
    cam.dof.use_dof = P.get("dof", True); cam.dof.focus_object = tgt; cam.dof.aperture_fstop = 2.8
    co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
    co.location = (P.get("cam_x", 0.55), P.get("cam_y", -1.7), hz + 0.05)
    tc = co.constraints.new("TRACK_TO"); tc.target = tgt; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
    def area(loc, e, size, col):
        l = bpy.data.lights.new("a", "AREA"); l.energy = e; l.size = size; l.color = col
        o = bpy.data.objects.new("a", l); sc.collection.objects.link(o); o.location = loc
        c = o.constraints.new("TRACK_TO"); c.target = tgt; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    area((-1.2, -1.6, hz + 0.5), 140, 1.2, (1, 0.93, 0.85)); area((1.6, -1.0, hz + 0.1), 40, 1.0, (0.8, 0.9, 1)); area((0.2, 1.2, hz + 0.4), 150, 0.8, (1, 0.7, 0.6))
    os.makedirs(os.path.dirname(P["out"]), exist_ok=True)
    sc.render.filepath = P["out"]
    bpy.ops.render.render(write_still=True)
    print("O1_BLENDER_DONE 1")


if P.get("still"):
    still()
else:
    main()
