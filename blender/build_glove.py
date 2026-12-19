import bpy, math, os

OUT_GLB = os.environ.get("OUT_GLB", "/Users/roninstern25/Desktop/Valenco/Game/assets/glove.glb")
OUT_PNG = os.environ.get("OUT_PNG", "/Users/roninstern25/Desktop/Valenco/Game/blender/preview-glove.png")
os.makedirs(os.path.dirname(OUT_GLB), exist_ok=True)
os.makedirs(os.path.dirname(OUT_PNG), exist_ok=True)

# ---- clean slate ----
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def mat(name, color, rough, metal=0.0, emis=None, emisI=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    try:
        b.inputs["Specular IOR Level"].default_value = 0.4
    except Exception: pass
    if emis is not None and emisI > 0:
        try:
            b.inputs["Emission Color"].default_value = (*emis, 1)
            b.inputs["Emission Strength"].default_value = emisI
        except Exception: pass
    return m

leather = mat("Leather", (0.016, 0.016, 0.020), 0.42)      # matte black
gold    = mat("Gold",    (0.80, 0.63, 0.26), 0.28, metal=0.9, emis=(0.5,0.38,0.12), emisI=0.15)
seam    = mat("Seam",    (0.05, 0.05, 0.06), 0.55)

parts = []

def smooth(o):
    for p in o.data.polygons: p.use_smooth = True

# ---- main fist pad ----
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=0.5, location=(0,0,0))
fist = bpy.context.object; fist.name = "fist"
fist.scale = (1.0, 0.92, 1.22)
bpy.ops.object.transform_apply(scale=True)
# shape into a mitt: flatten top, round the striking face forward (front = +Z)
for v in fist.data.vertices:
    if v.co.z > 0.40: v.co.z = 0.40 + (v.co.z-0.40)*0.55   # soften very front
    if v.co.y > 0.30: v.co.y = 0.30 + (v.co.y-0.30)*0.45   # flatten top
smooth(fist); fist.data.materials.append(leather); parts.append(fist)

# ---- knuckle crease: a shallow groove across the striking face ----
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0,-0.05,0.48))
k = bpy.context.object; k.name="crease"; k.scale=(0.52,0.015,0.10)
bpy.ops.object.transform_apply(scale=True)
smooth(k); k.data.materials.append(seam); parts.append(k)

# ---- thumb (lower-front-side) ----
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.25, location=(-0.44,-0.14,0.18))
thumb = bpy.context.object; thumb.name="thumb"; thumb.scale=(0.95,1.2,1.05)
bpy.ops.object.transform_apply(scale=True)
smooth(thumb); thumb.data.materials.append(leather); parts.append(thumb)

# ---- cuff (wrist) behind the fist, along -Z ----
bpy.ops.mesh.primitive_cylinder_add(radius=0.42, depth=0.5, vertices=48, location=(0,0,-0.62))
cuff = bpy.context.object; cuff.name="cuff"
# bevel the cuff edges
bev = cuff.modifiers.new("b", 'BEVEL'); bev.width=0.04; bev.segments=3
bpy.ops.object.modifier_apply(modifier="b")
smooth(cuff); cuff.data.materials.append(leather); parts.append(cuff)

# ---- gold wrist band ----
bpy.ops.mesh.primitive_torus_add(major_radius=0.43, minor_radius=0.05, location=(0,0,-0.5))
band = bpy.context.object; band.name="band"
smooth(band); band.data.materials.append(gold); parts.append(band)

# ---- gold strap band across the cuff top (flat, hugging the wrist) ----
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0,0.30,-0.58))
strap = bpy.context.object; strap.name="strap"; strap.scale=(0.30,0.10,0.14)
bpy.ops.object.transform_apply(scale=True)
smooth(strap); strap.data.materials.append(gold); parts.append(strap)

# ---- join into one object ----
bpy.ops.object.select_all(action='DESELECT')
for p in parts: p.select_set(True)
bpy.context.view_layer.objects.active = fist
bpy.ops.object.join()
glove = bpy.context.object; glove.name = "Glove"
glove.location = (0,0,0)

# ======== PREVIEW RENDER ========
scene.render.engine = 'BLENDER_EEVEE'
try: scene.view_settings.view_transform = 'Standard'
except Exception: pass
scene.render.resolution_x = 900; scene.render.resolution_y = 900
scene.render.film_transparent = False
world = bpy.data.worlds.new("W"); scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.02,0.02,0.025,1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.6

def area(name, loc, energy, size=6, color=(1,1,1)):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy=energy; ld.size=size; ld.color=color
    o = bpy.data.objects.new(name, ld); o.location=loc; scene.collection.objects.link(o)
    c = o.constraints.new('TRACK_TO');
    return o
key  = area("key",  (2.2, -3.0, 2.6), 900, 5, (1.0,0.96,0.88))
fillL= area("fill", (-3.0,-1.5, 1.0), 220, 6, (0.6,0.66,1.0))
rim  = area("rim",  (-1.5, 2.6, 2.2), 500, 4, (0.85,0.7,0.35))

# aim lights at origin
tgt = bpy.data.objects.new("tgt", None); tgt.location=(0,0,0); scene.collection.objects.link(tgt)
for L in (key,fillL,rim):
    c=L.constraints.new('TRACK_TO'); c.target=tgt; c.track_axis='TRACK_NEGATIVE_Z'; c.up_axis='UP_Y'

cam_d = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_d)
scene.collection.objects.link(cam); scene.camera = cam
cam.location = (1.7, -2.6, 1.2); cam_d.lens = 70
cc = cam.constraints.new('TRACK_TO'); cc.target = tgt; cc.track_axis='TRACK_NEGATIVE_Z'; cc.up_axis='UP_Y'

scene.render.filepath = OUT_PNG
bpy.ops.render.render(write_still=True)
print("PREVIEW:", OUT_PNG)

# ======== EXPORT GLB (glove only) ========
bpy.ops.object.select_all(action='DESELECT')
glove.select_set(True); bpy.context.view_layer.objects.active = glove
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format='GLB',
    use_selection=True, export_apply=True, export_yup=True)
print("GLB:", OUT_GLB)
