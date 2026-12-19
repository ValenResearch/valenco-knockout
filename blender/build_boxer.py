import bpy, math, os
from mathutils import Vector

OUT_GLB = os.environ.get("OUT_GLB", "/Users/roninstern25/Desktop/Valenco/Game/assets/boxer.glb")
OUT_PNG = os.environ.get("OUT_PNG", "/Users/roninstern25/Desktop/Valenco/Game/blender/preview-boxer.png")
os.makedirs(os.path.dirname(OUT_GLB), exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def mat(name, color, rough, metal=0.0, emis=None, emisI=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emis is not None and emisI>0:
        try:
            b.inputs["Emission Color"].default_value=(*emis,1)
            b.inputs["Emission Strength"].default_value=emisI
        except Exception: pass
    return m

skin   = mat("Skin",   (0.36, 0.26, 0.21), 0.62)     # stylized mid-tone figure
trunks = mat("Trunks", (0.015,0.015,0.02), 0.5)      # near-black shorts
gold   = mat("Gold",   (0.80,0.63,0.26), 0.3, metal=0.9, emis=(0.5,0.38,0.12), emisI=0.15)
shoe   = mat("Shoe",   (0.03,0.03,0.035), 0.45)

parts = []
def smooth(o):
    for p in o.data.polygons: p.use_smooth = True
def ell(loc, radii, m, rot=(0,0,0)):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0, location=loc)
    o=bpy.context.object; o.scale=radii; o.rotation_euler=rot
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    smooth(o); o.data.materials.append(m); parts.append(o); return o
def limb(p0, p1, r0, r1, m):
    p0=Vector(p0); p1=Vector(p1); d=p1-p0; L=d.length
    bpy.ops.mesh.primitive_cone_add(radius1=r0, radius2=r1, depth=L, vertices=20, location=(p0+p1)/2)
    o=bpy.context.object; o.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    bpy.ops.object.transform_apply(rotation=True)
    smooth(o); o.data.materials.append(m); parts.append(o); return o

# coords: x=left/right, y=front(+)/back, z=height. Front faces +Y.
# ---- legs (athletic stance, slightly apart) ----
for sx in (-1,1):
    hip=(sx*0.2,0,1.08); knee=(sx*0.24,0.08,0.56); ankle=(sx*0.24,0.10,0.12)
    limb(hip,knee,0.21,0.15,skin)         # thigh
    limb(knee,ankle,0.15,0.09,skin)       # calf
    ell((sx*0.18,0,1.08),(0.17,0.17,0.17),skin)   # hip joint
    ell((sx*0.24,0,0.56),(0.13,0.13,0.13),skin)   # knee
    ell((sx*0.26,0.20,0.06),(0.12,0.21,0.09),shoe)# foot
# ---- hips / trunks ----
ell((0,0,1.12),(0.40,0.30,0.34),trunks)
bpy.ops.mesh.primitive_torus_add(major_radius=0.40, minor_radius=0.045, location=(0,0,1.32))
wb=bpy.context.object; wb.scale=(1,0.78,1); bpy.ops.object.transform_apply(scale=True)
smooth(wb); wb.data.materials.append(gold); parts.append(wb)
# ---- torso: V-taper from waist up to chest ----
limb((0,0,1.30),(0,0.02,1.95),0.34,0.44,skin)
ell((0,0.05,1.82),(0.47,0.30,0.30),skin)          # chest mass
ell((0,0.04,1.52),(0.36,0.26,0.26),skin)          # abs/midsection
for sx in (-1,1):
    ell((sx*0.20,0.26,1.84),(0.19,0.13,0.15),skin) # pec
# ---- shoulders ----
for sx in (-1,1):
    ell((sx*0.50,0,1.92),(0.24,0.24,0.24),skin)
# ---- arms in guard: upper arm down-forward, forearm up-inward to fists at face ----
for sx in (-1,1):
    sh=(sx*0.50,0,1.90); elbow=(sx*0.56,0.42,1.44); fist=(sx*0.30,0.46,2.02)
    limb(sh,elbow,0.17,0.145,skin)        # upper arm (bicep)
    limb(elbow,fist,0.145,0.135,skin)     # forearm
    ell(elbow,(0.14,0.14,0.14),skin)      # elbow
# ---- neck + head (tucked slightly behind the guard) ----
limb((0,0,1.98),(0,0.04,2.22),0.13,0.11,skin)
ell((0,0.04,2.36),(0.26,0.27,0.29),skin)          # head
ell((0,0.26,2.33),(0.14,0.06,0.10),trunks)        # brow/visor hint (dark)

# ---- join ----
bpy.ops.object.select_all(action='DESELECT')
for p in parts: p.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join()
boxer = bpy.context.object; boxer.name="Boxer"

# ======== PREVIEW (game-like 3/4 front view) ========
scene.render.engine='BLENDER_EEVEE'
try: scene.view_settings.view_transform='Standard'
except Exception: pass
scene.render.resolution_x=820; scene.render.resolution_y=1000
world=bpy.data.worlds.new("W"); scene.world=world; world.use_nodes=True
world.node_tree.nodes["Background"].inputs[0].default_value=(0.02,0.02,0.025,1)
world.node_tree.nodes["Background"].inputs[1].default_value=0.5
tgt=bpy.data.objects.new("tgt",None); tgt.location=(0,0,1.5); scene.collection.objects.link(tgt)
def area(name,loc,energy,size,color):
    ld=bpy.data.lights.new(name,'AREA'); ld.energy=energy; ld.size=size; ld.color=color
    o=bpy.data.objects.new(name,ld); o.location=loc; scene.collection.objects.link(o)
    c=o.constraints.new('TRACK_TO'); c.target=tgt; c.track_axis='TRACK_NEGATIVE_Z'; c.up_axis='UP_Y'; return o
area("key",(2.6,4.5,3.4),2600,5,(1.0,0.96,0.88))
area("fill",(-3.2,3.0,1.6),700,6,(0.55,0.62,1.0))
area("rim",(-2.0,-3.5,3.0),1500,4,(0.85,0.7,0.35))
cam_d=bpy.data.cameras.new("cam"); cam=bpy.data.objects.new("cam",cam_d); scene.collection.objects.link(cam); scene.camera=cam
cam.location=(1.7,5.4,2.1); cam_d.lens=58
cc=cam.constraints.new('TRACK_TO'); cc.target=tgt; cc.track_axis='TRACK_NEGATIVE_Z'; cc.up_axis='UP_Y'
scene.render.filepath=OUT_PNG
bpy.ops.render.render(write_still=True)
print("PREVIEW:",OUT_PNG)

# ======== EXPORT GLB ========
bpy.ops.object.select_all(action='DESELECT')
boxer.select_set(True); bpy.context.view_layer.objects.active=boxer
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format='GLB', use_selection=True, export_apply=True, export_yup=True)
print("GLB:",OUT_GLB)
