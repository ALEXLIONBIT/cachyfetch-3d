# Logo CachyOS 3D che ruota, per cachyfetch. Lo usa make.sh.
# Uso: blender -b --factory-startup -P spin3d.py -- <cartella_frame> <texture.png> [svg] [frame] [engine]
#   texture.png: il logo ritagliato sul suo contenuto, con i bordi allargati (lo prepara make.sh)
import bpy, bmesh, math, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if len(argv) < 2:
    sys.exit("uso: blender -b --factory-startup -P spin3d.py -- <cartella_frame> <texture.png> [svg] [frame] [engine]")
OUT = argv[0]
TEX = argv[1]
SVG = argv[2] if len(argv) > 2 else "/usr/share/icons/cachyos.svg"
NFRAMES = int(argv[3]) if len(argv) > 3 else 72
ENGINE = argv[4] if len(argv) > 4 else "EEVEE"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_curve.svg(filepath=SVG)
curves = [o for o in bpy.context.scene.objects if o.type == "CURVE"]


def bbox(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    xs = [p.x for p in pts]; ys = [p.y for p in pts]
    return min(xs), max(xs), min(ys), max(ys)


boxes = {o.name: bbox(o) for o in curves}
gx0 = min(b[0] for b in boxes.values()); gx1 = max(b[1] for b in boxes.values())
gy0 = min(b[2] for b in boxes.values()); gy1 = max(b[3] for b in boxes.values())
W, H = gx1 - gx0, gy1 - gy0
S = 2.4 / max(W, H)           # logo largo 2,4 unità
cx, cy = (gx0 + gx1) / 2, (gy0 + gy1) / 2
DEPTH = 0.32                  # spessore del rilievo

# cerchi (i tre pallini) -> sfere; il resto -> solido estruso
spheres = []
facets = []
for o in curves:
    x0, x1, y0, y1 = boxes[o.name]
    w, h = x1 - x0, y1 - y0
    if abs(w - h) < 0.12 * max(w, h) and w < 0.3 * W:
        c = ((x0 + x1) / 2, (y0 + y1) / 2, w / 2)
        if not any(abs(c[0] - s[0]) < 1e-4 and abs(c[1] - s[1]) < 1e-4 for s in spheres):
            spheres.append(c)
        bpy.data.objects.remove(o)
    else:
        facets.append(o)
print("FACETS", len(facets), "SPHERES", len(spheres))

for o in facets:
    o.data.dimensions = "2D"
    o.data.fill_mode = "BOTH"
    o.data.extrude = DEPTH / 2 / S
    o.data.bevel_depth = 0.0
bpy.ops.object.select_all(action="DESELECT")
for o in facets:
    o.select_set(True)
bpy.context.view_layer.objects.active = facets[0]
bpy.ops.object.convert(target="MESH")
bpy.ops.object.join()
logo = bpy.context.view_layer.objects.active
logo.name = "Logo"

# porta in coordinate normalizzate (centro 0, larghezza 2,4) applicando tutto
mw = logo.matrix_world.copy()
me = logo.data
for v in me.vertices:
    p = mw @ v.co
    v.co = Vector(((p.x - cx) * S, (p.y - cy) * S, p.z * S))
logo.matrix_world.identity()

bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(me); bm.free()

for (x, y, r) in spheres:
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=r * S,
                                         location=((x - cx) * S, (y - cy) * S, 0))
    bpy.ops.object.shade_smooth()

# UV planari: XY normalizzati sul riquadro del logo = immagine ritagliata
hx, hy = W * S / 2, H * S / 2
parts = [o for o in bpy.context.scene.objects if o.type == "MESH"]
for o in parts:
    me = o.data
    uv = me.uv_layers.new(name="proj")
    for poly in me.polygons:
        for li in poly.loop_indices:
            p = o.matrix_world @ me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = ((p.x + hx) / (2 * hx), (p.y + hy) / (2 * hy))

# materiale del logo: davanti/dietro i colori originali (texture con la UV "proj"),
# sui fianchi un verde-acqua scuro che fa vedere lo spessore
mat = bpy.data.materials.new("CachyLogo")
mat.use_nodes = True
nt = mat.node_tree
bsdf = nt.nodes["Principled BSDF"]
uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "proj"
img = nt.nodes.new("ShaderNodeTexImage")
img.image = bpy.data.images.load(TEX)
img.extension = "EXTEND"
nt.links.new(uvn.outputs["UV"], img.inputs["Vector"])
tc = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(tc.outputs["Normal"], sep.inputs["Vector"])
absz = nt.nodes.new("ShaderNodeMath"); absz.operation = "ABSOLUTE"
nt.links.new(sep.outputs["Z"], absz.inputs[0])
front = nt.nodes.new("ShaderNodeMath"); front.operation = "GREATER_THAN"
front.inputs[1].default_value = 0.5
nt.links.new(absz.outputs[0], front.inputs[0])
mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
mix.inputs["A"].default_value = (0.0, 0.30, 0.30, 1)      # fianchi
nt.links.new(front.outputs[0], mix.inputs["Factor"])
nt.links.new(img.outputs["Color"], mix.inputs["B"])
nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
nt.links.new(mix.outputs["Result"], bsdf.inputs["Emission Color"])
bsdf.inputs["Emission Strength"].default_value = 0.55
bsdf.inputs["Roughness"].default_value = 0.3
bsdf.inputs["Metallic"].default_value = 0.0
bsdf.inputs["Coat Weight"].default_value = 0.5
bsdf.inputs["Coat Roughness"].default_value = 0.06

# sfere: ciano-menta lucido
smat = bpy.data.materials.new("CachyDots")
smat.use_nodes = True
sb = smat.node_tree.nodes["Principled BSDF"]
sb.inputs["Base Color"].default_value = (0.0, 0.85, 0.75, 1)
sb.inputs["Emission Color"].default_value = (0.0, 0.85, 0.80, 1)
sb.inputs["Emission Strength"].default_value = 0.6
sb.inputs["Roughness"].default_value = 0.2
sb.inputs["Coat Weight"].default_value = 0.8
sb.inputs["Coat Roughness"].default_value = 0.03
for o in parts:
    o.data.materials.clear()
    o.data.materials.append(mat if o.name.startswith("Logo") else smat)

# perno: in piedi davanti alla camera, gira sull'asse verticale
pivot = bpy.data.objects.new("Pivot", None)
bpy.context.scene.collection.objects.link(pivot)
for o in parts:
    o.parent = pivot
pivot.rotation_euler = (math.radians(90), 0, 0)
spin = bpy.data.objects.new("Spin", None)
bpy.context.scene.collection.objects.link(spin)
pivot.parent = spin
sc = bpy.context.scene
sc.frame_start, sc.frame_end = 1, NFRAMES
spin.rotation_euler = (0, 0, 0)
spin.keyframe_insert("rotation_euler", index=2, frame=1)
spin.rotation_euler = (0, 0, 2 * math.pi)
spin.keyframe_insert("rotation_euler", index=2, frame=NFRAMES + 1)
try:
    fcs = spin.animation_data.action.fcurves
except AttributeError:  # azioni a strati (Blender 4.4+)
    act = spin.animation_data.action
    fcs = [fc for layer in act.layers for strip in layer.strips
           for cb in strip.channelbags for fc in cb.fcurves]
for fc in fcs:
    for k in fc.keyframe_points:
        k.interpolation = "LINEAR"

# camera leggermente dall'alto, prospettiva
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
sc.collection.objects.link(cam)
cam.location = (0, -7.2, 1.6)
cam.data.lens = 82
d = Vector((0, 0, 0.05)) - cam.location
cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
sc.camera = cam


def light(name, kind, loc, energy, color=(1, 1, 1), size=3.0):
    l = bpy.data.objects.new(name, bpy.data.lights.new(name, kind))
    l.data.energy = energy
    l.data.color = color
    if kind == "AREA":
        l.data.size = size
    l.location = loc
    l.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(l)


light("Key", "AREA", (-3.5, -4.5, 4.0), 900)
light("Fill", "AREA", (4.0, -3.0, 0.5), 250, (0.7, 0.9, 1.0))
light("Rim", "AREA", (2.0, 4.5, 3.0), 900, (0.6, 1.0, 0.9))

world = bpy.data.worlds.new("W"); sc.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.02, 0.03, 0.04, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6

r = sc.render
r.resolution_x = r.resolution_y = 400
r.film_transparent = True
r.image_settings.file_format = "PNG"
r.image_settings.color_mode = "RGBA"
r.filepath = os.path.join(OUT, "f_")
if ENGINE == "CYCLES":
    r.engine = "CYCLES"
    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        for dv in prefs.devices:
            dv.use = True
        sc.cycles.device = "GPU"
    except Exception as e:
        print("GPU non disponibile:", e)
else:
    r.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 32
sc.view_settings.view_transform = "Standard"
os.makedirs(OUT, exist_ok=True)
bpy.ops.render.render(animation=True)
print("FATTO", NFRAMES)
