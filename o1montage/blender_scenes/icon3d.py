"""Original extruded icon geometry. Run inside local Blender, no external models."""
import bpy,sys,json,math
from mathutils import Vector
p=json.load(open(sys.argv[sys.argv.index('--')+1]))
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=48;s.cycles.use_denoising=True
s.render.resolution_x=s.render.resolution_y=p.get('size',720);s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.filepath=p['output']
s.view_settings.view_transform='Standard';s.view_settings.look='Medium High Contrast';s.world=bpy.data.worlds.new('World');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.12,.16,.18,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.2

def mat(name,h,metal=.12,rough=.28):
    v=[int(h[i:i+2],16)/255 for i in (1,3,5)];m=bpy.data.materials.new(name);m.diffuse_color=(*v,1);m.use_nodes=True;n=m.node_tree.nodes.get('Principled BSDF');n.inputs['Base Color'].default_value=(*(c**2.2 for c in v),1);n.inputs['Metallic'].default_value=metal;n.inputs['Roughness'].default_value=rough;return m
mats={k:mat(k,v) for k,v in p['palette'].items()}
def xy(x,y,z):return ((x-256)/100,(256-y)/100,z)
def finish(o,m):
    o.data.materials.append(m)
    if o.type=='MESH':
        mod=o.modifiers.new('Soft edges','BEVEL');mod.width=.035;mod.segments=3
        o.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    return o
for i,(typ,c,col) in enumerate(p['shapes']):
    z=0.0 if p.get("concept")=="growth" else i*.015
    if typ=='rect':
        x,y,w,h=c
        if w<=0 or h<=0:continue
        bpy.ops.mesh.primitive_cube_add(size=1,location=xy(x+w/2,y+h/2,z));o=bpy.context.object;o.dimensions=(w/100,h/100,.22);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);finish(o,mats[col])
    elif typ=='circle':
        x,y,r=c
        if r<=0:continue
        bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=r/100,depth=.22,location=xy(x,y,z));finish(bpy.context.object,mats[col])
    elif typ=='poly':
        curve=bpy.data.curves.new('Polygon','CURVE');curve.dimensions='2D';curve.resolution_u=1;curve.fill_mode='BOTH';curve.extrude=.11;curve.bevel_depth=.025;curve.bevel_resolution=3
        sp=curve.splines.new('POLY');sp.points.add(len(c)-1)
        for v,(x,y) in zip(sp.points,c):v.co=(*xy(x,y,0),1)
        sp.use_cyclic_u=True;o=bpy.data.objects.new('Shape',curve);s.collection.objects.link(o);o.location.z=z;finish(o,mats[col])
    else:
        pts,width=c;curve=bpy.data.curves.new('Stroke','CURVE');curve.dimensions='3D';curve.bevel_depth=width/200;curve.bevel_resolution=4
        sp=curve.splines.new('POLY');sp.points.add(len(pts)-1)
        for v,(x,y) in zip(sp.points,pts):v.co=(*xy(x,y,z+.1),1)
        o=bpy.data.objects.new('Line',curve);s.collection.objects.link(o);finish(o,mats[col])
# A reflective backing plane catches real soft shadows and reflections.
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.2));finish(bpy.context.object,mat('Floor',p['palette']['petrol'],.3,.23))
for loc,power,size in [((-3,1,7),220,5),((4,-1,5),110,4),((0,5,3),120,3)]:
    bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.data.energy=power;o.data.shape='DISK';o.data.size=size;o.rotation_euler=(Vector((0,0,0))-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(0,-.8,10));cam=bpy.context.object;cam.rotation_euler=(math.atan(.08),0,0);cam.data.type='ORTHO';cam.data.ortho_scale=5.6;s.camera=cam
bpy.ops.wm.save_as_mainfile(filepath=p['blend'])
bpy.ops.render.render(write_still=True)
