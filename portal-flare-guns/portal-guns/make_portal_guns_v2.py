import bpy, math, os
from mathutils import Vector

OUT = os.path.expanduser("~/workspace/proactivity/2026-12-25-portal-guns")
os.makedirs(OUT, exist_ok=True)

# clean
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
for coll in list(bpy.data.collections):
    if coll.name != "Collection":
        bpy.data.collections.remove(coll)

MATS = {}
def mat(name, color, rough=0.45, metal=0.05, emit=None, emit_strength=0.0, alpha=1.0):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Alpha"].default_value = alpha
    if emit:
        try:
            bsdf.inputs["Emission Color"].default_value = (*emit, 1)
            bsdf.inputs["Emission Strength"].default_value = emit_strength
        except Exception:
            pass
    if alpha < 1:
        try: m.surface_render_method = 'DITHERED'
        except Exception: pass
    MATS[name] = m
    return m

WHITE   = mat("body_white", (0.82,0.88,0.86), 0.35, 0.1)
WHITE2  = mat("body_top", (0.92,0.96,0.94), 0.3, 0.05)
GREY    = mat("grey", (0.42,0.48,0.50), 0.5, 0.25)
DGREY   = mat("dark_grey", (0.13,0.16,0.17), 0.55, 0.2)
BLACK   = mat("black", (0.03,0.04,0.04), 0.5, 0.1)
GREEN   = mat("portal_green", (0.01,0.72,0.10), 0.15, 0.0, emit=(0.02,0.95,0.12), emit_strength=1.7, alpha=0.90)
GREEN_D = mat("green_dark", (0.02,0.35,0.08), 0.35, 0.0, emit=(0.0,0.7,0.1), emit_strength=0.8)
CORE    = mat("core", (0.75,1.0,0.45), 0.2, 0.0, emit=(0.6,1.0,0.25), emit_strength=3.5)
RED     = mat("red_display", (0.72,0.08,0.05), 0.3, 0.0, emit=(0.8,0.05,0.02), emit_strength=0.7)
YELLOW  = mat("yellow_body", (0.72,0.55,0.10), 0.4, 0.35)
YEL_GLOW= mat("yellow_glow", (1.0,0.85,0.25), 0.2, 0.0, emit=(1.0,0.8,0.15), emit_strength=2.5, alpha=0.9)
WOOD    = mat("wood", (0.55,0.38,0.20), 0.8, 0.0)
WOOD_D  = mat("wood_dark", (0.35,0.22,0.11), 0.85, 0.0)
BLUE    = mat("blue_lens", (0.05,0.45,0.85), 0.15, 0.0, emit=(0.05,0.5,1.0), emit_strength=1.6)
BRASS   = mat("brass", (0.62,0.45,0.18), 0.35, 0.7)
CREAM   = mat("cream", (0.90,0.85,0.70), 0.5, 0.05)

def collection(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c

def finish(obj, coll, material, bevel=0.0):
    if material: obj.data.materials.append(material)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    coll.objects.link(obj)
    if bevel > 0 and obj.type == 'MESH':
        mod = obj.modifiers.new("bev", 'BEVEL')
        mod.width = bevel; mod.segments = 3
    return obj

def box(coll, name, loc, scale, material, rot=(0,0,0), bevel=0.03):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, coll, material, bevel)

def cyl(coll, name, loc, radius, depth, material, rot=(0,0,0), verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name
    return finish(o, coll, material, 0.0)

def sphere(coll, name, loc, scale, material, rot=(0,0,0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.shade_smooth()
    return finish(o, coll, material, 0.0)

def torus(coll, name, loc, major, minor, material, rot=(0,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
        major_segments=40, minor_segments=10, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name
    bpy.ops.object.shade_smooth()
    return finish(o, coll, material, 0.0)

def cone(coll, name, loc, r1, r2, depth, material, rot=(0,0,0)):
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name
    return finish(o, coll, material, 0.0)

def dome(coll, prefix, x, y, zbase, r=0.34, h=0.72, material=GREEN, core=True, tilt=0.0):
    """Liquid chamber: cylinder + hemispherical top + glowing swirl core. zbase = bottom."""
    g = []
    # group tilt approximated by shifting top parts
    dx = math.sin(tilt) * h * 0.5
    g.append(cyl(coll, prefix+"_chamber", (x+dx*0.5, y, zbase+h/2), r, h, material, rot=(0, tilt, 0)))
    g.append(sphere(coll, prefix+"_cap", (x+dx, y, zbase+h), (r, r, r*0.95), material, rot=(0, tilt, 0)))
    if core:
        cx, cz = x+dx*0.55, zbase+h*0.52
        g.append(sphere(coll, prefix+"_core", (cx, y, cz), (r*0.42, r*0.42, r*0.42), CORE))
        g.append(torus(coll, prefix+"_swirl1", (cx, y, cz), r*0.55, r*0.10, CORE, rot=(math.radians(90), 0, math.radians(25))))
        g.append(torus(coll, prefix+"_swirl2", (cx, y, cz+r*0.45), r*0.38, r*0.08, CORE, rot=(math.radians(90), 0, math.radians(-35))))
    return g

def lamp(coll, name, loc, r, material=GREEN, rot=(0, math.radians(90), 0)):
    cyl(coll, name+"_rim", loc, r*1.25, 0.05, DGREY, rot=rot)
    p = Vector(loc)
    # offset slightly outward along -x for front lamps (rot default)
    cyl(coll, name, (p.x-0.02, p.y, p.z), r, 0.06, material, rot=rot)

def paddle_grip(coll, prefix, x, y, z, material=WHITE, length=0.85, tilt=0.5):
    # flattened oval paddle hanging down-back, as in wall rack images
    sphere(coll, prefix+"_grip", (x+math.sin(tilt)*length*0.4, y, z-length*0.42),
           (0.13, 0.055, length*0.55), material, rot=(0, tilt, 0))
    cyl(coll, prefix+"_grip_neck", (x, y, z-0.08), 0.07, 0.3, GREY, rot=(0, tilt, 0))

# ---------------------------------------------------------------- models
models = {}   # key -> (collection, offset Vector)

def build_classic(off):
    c = collection("01_classic"); ox, oy, oz = off
    # flat thin rectangular body, front = -X
    box(c, "body", (ox, oy, oz), (2.3, 1.15, 0.34), WHITE, bevel=0.05)
    box(c, "top_plate", (ox, oy, oz+0.185), (2.24, 1.09, 0.05), WHITE2, bevel=0.02)
    box(c, "bottom_trim", (ox, oy, oz-0.185), (2.2, 1.05, 0.05), GREY, bevel=0.02)
    # dome slightly front of centre, white ring base
    cyl(c, "dome_ring", (ox-0.22, oy, oz+0.26), 0.44, 0.13, WHITE2)
    cyl(c, "dome_ring_shadow", (ox-0.22, oy, oz+0.205), 0.46, 0.04, GREY)
    dome(c, "dome", ox-0.22, oy, oz+0.30, r=0.36, h=0.78)
    # red rectangular display on top rear
    box(c, "red_display_frame", (ox+0.68, oy, oz+0.215), (0.62, 0.42, 0.03), DGREY, bevel=0.01)
    box(c, "red_display", (ox+0.68, oy, oz+0.235), (0.54, 0.34, 0.03), RED, bevel=0.01)
    # three green lamps on front face
    for i, yy in enumerate((-0.36, 0.0, 0.36)):
        lamp(c, f"front_lamp{i}", (ox-1.16, oy+yy, oz), 0.115)
    # small side dial + button near rear top edge
    cyl(c, "side_dial", (ox+0.95, oy-0.58, oz+0.02), 0.10, 0.07, DGREY, rot=(math.radians(90),0,0))
    cyl(c, "side_button", (ox+0.62, oy-0.58, oz+0.02), 0.055, 0.07, RED, rot=(math.radians(90),0,0))
    # rear grip angled down
    box(c, "grip", (ox+1.28, oy, oz-0.38), (0.34, 0.30, 0.85), GREY, rot=(0, math.radians(-22), 0), bevel=0.07)
    box(c, "grip_cap", (ox+1.44, oy, oz-0.76), (0.36, 0.32, 0.12), DGREY, rot=(0, math.radians(-22), 0), bevel=0.04)
    return c

def build_rifle(off):
    c = collection("02_rifle_type"); ox, oy, oz = off
    box(c, "body", (ox, oy, oz), (2.0, 0.62, 0.5), WHITE, bevel=0.06)
    # barrel + muzzle disc at front (-X)
    cyl(c, "barrel", (ox-1.18, oy, oz+0.05), 0.17, 0.45, GREY, rot=(0, math.radians(90), 0))
    cyl(c, "muzzle", (ox-1.44, oy, oz+0.05), 0.27, 0.16, CREAM, rot=(0, math.radians(90), 0))
    cyl(c, "muzzle_hole", (ox-1.53, oy, oz+0.05), 0.15, 0.05, DGREY, rot=(0, math.radians(90), 0))
    # tilted dome on top rear
    cyl(c, "dome_base", (ox+0.45, oy, oz+0.30), 0.24, 0.14, DGREY, rot=(0, math.radians(28), 0))
    dome(c, "dome", ox+0.52, oy, oz+0.34, r=0.21, h=0.5, tilt=math.radians(28))
    # side lamps row
    for i in range(3):
        cyl(c, f"side_lamp{i}", (ox-0.45+i*0.34, oy-0.32, oz), 0.085, 0.05, GREEN, rot=(math.radians(90),0,0))
    cyl(c, "knob", (ox+0.78, oy-0.33, oz-0.05), 0.09, 0.08, BRASS, rot=(math.radians(90),0,0))
    paddle_grip(c, "paddle", ox+0.72, oy, oz-0.25, length=0.8, tilt=0.45)
    box(c, "trigger_grip", (ox-0.15, oy, oz-0.5), (0.22, 0.2, 0.55), GREY, rot=(0, math.radians(15), 0), bevel=0.05)
    return c

def build_box9(off):
    c = collection("03_box_9lamp"); ox, oy, oz = off
    box(c, "body", (ox, oy, oz), (1.15, 0.95, 0.95), WHITE, bevel=0.05)
    box(c, "front_plate", (ox-0.59, oy, oz), (0.06, 0.85, 0.85), DGREY, bevel=0.02)
    for r in range(3):
        for col in range(3):
            cyl(c, f"lamp{r}{col}", (ox-0.64, oy-0.26+col*0.26, oz-0.26+r*0.26),
                0.085, 0.05, GREEN, rot=(0, math.radians(90), 0))
    cyl(c, "dome_ring", (ox+0.18, oy, oz+0.52), 0.30, 0.10, GREY)
    dome(c, "dome", ox+0.18, oy, oz+0.55, r=0.25, h=0.45)
    # side handle loop
    torus(c, "handle", (ox+0.62, oy, oz), 0.30, 0.055, GREY, rot=(0, math.radians(90), 0))
    cyl(c, "side_dial", (ox+0.1, oy-0.49, oz+0.15), 0.11, 0.06, DGREY, rot=(math.radians(90),0,0))
    return c

def build_twin_dome(off):
    c = collection("04_twin_dome"); ox, oy, oz = off
    box(c, "body", (ox, oy, oz), (1.7, 0.8, 0.62), WHITE, rot=(0, math.radians(-6), 0), bevel=0.07)
    box(c, "front_plate", (ox-0.82, oy, oz-0.05), (0.18, 0.7, 0.72), DGREY, rot=(0, math.radians(-6), 0), bevel=0.03)
    dome(c, "dome_a", ox+0.28, oy-0.2, oz+0.30, r=0.17, h=0.38)
    dome(c, "dome_b", ox+0.28, oy+0.22, oz+0.30, r=0.17, h=0.38)
    sphere(c, "side_ball", (ox-0.95, oy-0.55, oz), (0.16,0.16,0.16), GREEN)
    cyl(c, "ball_stem", (ox-0.8, oy-0.42, oz), 0.04, 0.3, GREY, rot=(math.radians(55),0,0))
    paddle_grip(c, "paddle", ox+0.55, oy, oz-0.3, length=0.75, tilt=0.4)
    return c

def build_wood_twin(off):
    c = collection("05_wood_twin_tank"); ox, oy, oz = off
    box(c, "body", (ox, oy, oz), (1.9, 0.62, 0.55), WOOD, bevel=0.04)
    for i, xx in enumerate((-0.35, 0.25)):
        cyl(c, f"tank{i}", (ox+xx, oy, oz+0.55), 0.20, 0.55, GREEN)
        cyl(c, f"tank{i}_lid", (ox+xx, oy, oz+0.86), 0.22, 0.09, CREAM)
        cyl(c, f"tank{i}_base", (ox+xx, oy, oz+0.29), 0.22, 0.07, WOOD_D)
    # rear fin / propeller plate
    box(c, "rear_fin", (ox+1.05, oy, oz+0.1), (0.1, 0.08, 0.95), WOOD_D, rot=(0, math.radians(18), 0), bevel=0.02)
    cyl(c, "rear_hub", (ox+0.98, oy, oz), 0.16, 0.22, BRASS, rot=(0, math.radians(90), 0))
    cyl(c, "front_nozzle", (ox-1.05, oy, oz), 0.13, 0.3, BRASS, rot=(0, math.radians(90), 0))
    paddle_grip(c, "paddle", ox+0.45, oy, oz-0.28, material=CREAM, length=0.8, tilt=0.35)
    box(c, "lever", (ox-0.15, oy-0.35, oz-0.25), (0.08, 0.08, 0.5), DGREY, rot=(0, math.radians(25), 0), bevel=0.02)
    return c

def build_yellow(off):
    c = collection("06_yellow_large"); ox, oy, oz = off
    # long tray body, front square plate at -X
    box(c, "tray", (ox+0.25, oy, oz), (2.1, 0.75, 0.42), YELLOW, bevel=0.04)
    box(c, "tray_lip", (ox+0.25, oy-0.4, oz+0.18), (2.1, 0.07, 0.3), YELLOW, bevel=0.02)
    box(c, "front_plate", (ox-0.95, oy, oz+0.05), (0.35, 1.15, 1.15), YELLOW, bevel=0.05)
    cyl(c, "lens_ring", (ox-1.14, oy, oz+0.05), 0.34, 0.08, DGREY, rot=(0, math.radians(90), 0))
    cyl(c, "lens", (ox-1.19, oy, oz+0.05), 0.16, 0.06, BLUE, rot=(0, math.radians(90), 0))
    sphere(c, "side_bulb", (ox-0.95, oy-0.68, oz+0.05), (0.26,0.26,0.26), YEL_GLOW)
    # yellow jar chamber on tray
    cyl(c, "jar", (ox+0.55, oy+0.05, oz+0.62), 0.27, 0.85, YEL_GLOW)
    sphere(c, "jar_cap", (ox+0.55, oy+0.05, oz+1.05), (0.27,0.27,0.16), CREAM)
    sphere(c, "jar_core", (ox+0.55, oy+0.05, oz+0.62), (0.13,0.13,0.13), CORE)
    torus(c, "jar_swirl", (ox+0.55, oy+0.05, oz+0.62), 0.16, 0.035, CORE, rot=(math.radians(90),0,0.4))
    # rear canister + blocks
    cyl(c, "canister", (ox+1.15, oy-0.1, oz+0.5), 0.17, 0.6, WOOD_D)
    box(c, "block_a", (ox+0.05, oy+0.1, oz+0.42), (0.5, 0.45, 0.45), GREY, bevel=0.08)
    box(c, "block_b", (ox-0.42, oy, oz+0.35), (0.35, 0.5, 0.32), DGREY, bevel=0.06)
    # grip + trigger
    box(c, "grip", (ox+0.75, oy, oz-0.55), (0.34, 0.3, 0.85), YELLOW, rot=(0, math.radians(-18), 0), bevel=0.06)
    box(c, "trigger", (ox+0.28, oy, oz-0.45), (0.1, 0.12, 0.45), BLACK, rot=(0, math.radians(20), 0), bevel=0.03)
    return c

def build_antenna_box(off):
    c = collection("07_antenna_box"); ox, oy, oz = off
    box(c, "body", (ox, oy, oz), (1.25, 0.8, 0.85), WHITE, bevel=0.06)
    box(c, "display", (ox-0.35, oy-0.41, oz+0.18), (0.42, 0.04, 0.26), GREEN, bevel=0.01)
    for i, (dx, dz) in enumerate([(0.25,0.2),(0.5,0.2),(0.25,-0.15),(0.5,-0.15)]):
        cyl(c, f"lamp{i}", (ox+dx, oy-0.41, oz+dz), 0.085, 0.05, GREEN_D, rot=(math.radians(90),0,0))
    cyl(c, "antenna", (ox-0.45, oy+0.2, oz+0.85), 0.035, 0.9, DGREY)
    sphere(c, "antenna_tip", (ox-0.45, oy+0.2, oz+1.34), (0.09,0.09,0.09), GREEN)
    cyl(c, "antenna_base", (ox-0.45, oy+0.2, oz+0.45), 0.11, 0.16, BLACK)
    torus(c, "handle", (ox+0.1, oy, oz-0.62), 0.34, 0.06, GREY, rot=(0,0,0))
    cyl(c, "stand", (ox+0.45, oy, oz-0.75), 0.06, 0.6, DGREY)
    cyl(c, "stand_foot", (ox+0.45, oy, oz-1.05), 0.16, 0.07, BLACK)
    return c

def build_oval_dome(off):
    c = collection("08_oval_dome_flat"); ox, oy, oz = off
    box(c, "body", (ox, oy, oz), (2.0, 1.0, 0.34), WHITE, bevel=0.05)
    sphere(c, "oval_dome", (ox-0.25, oy, oz+0.28), (0.62, 0.42, 0.34), GREEN)
    sphere(c, "oval_core", (ox-0.25, oy, oz+0.3), (0.2,0.2,0.16), CORE)
    for i, yy in enumerate((-0.3, 0.0, 0.3)):
        lamp(c, f"front_lamp{i}", (ox-1.01, oy+yy, oz), 0.10)
    box(c, "rear_panel", (ox+0.72, oy, oz+0.19), (0.45, 0.55, 0.04), WOOD, bevel=0.01)
    paddle_grip(c, "paddle", ox+0.7, oy, oz-0.17, length=0.8, tilt=0.45)
    return c

BUILDERS = [
    ("portal-gun-v2", "01 Classic", build_classic),
    ("portal-gun-rifle", "02 Rifle", build_rifle),
    ("portal-gun-box9", "03 Box 9-lamp", build_box9),
    ("portal-gun-twin-dome", "04 Twin dome", build_twin_dome),
    ("portal-gun-wood-twin", "05 Wood twin-tank", build_wood_twin),
    ("portal-gun-yellow", "06 Yellow large", build_yellow),
    ("portal-gun-antenna", "07 Antenna box", build_antenna_box),
    ("portal-gun-oval", "08 Oval dome", build_oval_dome),
]

# lineup grid 4 x 2
offsets = []
for i in range(8):
    col, row = i % 4, i // 4
    offsets.append(Vector(((col - 1.5) * 3.6, (0.5 - row) * 3.4, 0.9)))

built = []
for (key, label, fn), off in zip(BUILDERS, offsets):
    coll = fn(off)
    built.append((key, label, coll, off))

# labels (not exported)
label_coll = collection("labels")
for (key, label, coll, off) in built:
    bpy.ops.object.text_add(location=(off.x, off.y - 1.25, 0.02), rotation=(math.radians(90), 0, 0))
    t = bpy.context.object
    t.data.body = label; t.data.size = 0.30; t.data.align_x = 'CENTER'
    finish(t, label_coll, DGREY, 0.0)

# ground
scene_coll = bpy.context.scene.collection
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -0.55))
ground = bpy.context.object; ground.name = "ground"
ground.data.materials.append(mat("ground_mat", (0.16,0.19,0.20), 0.9, 0.0))

# ---- export FBX per model (temporarily move to origin)
for key, label, coll, off in built:
    objs = list(coll.objects)
    for o in objs: o.location -= off
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, key + ".fbx"),
        use_selection=True, apply_unit_scale=True, bake_space_transform=False,
        object_types={'MESH'}, mesh_smooth_type='FACE')
    for o in objs: o.location += off

# ---- render setup
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 24
scene.cycles.device = 'CPU'
scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
world = bpy.data.worlds.new("W"); scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.10, 0.13, 0.14, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.9

def add_light(name, loc, energy, size=6):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy; ld.shape = 'DISK'; ld.size = size
    lo = bpy.data.objects.new(name, ld); scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0,0,0.8)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return lo
add_light("key", (-6, -8, 10), 900)
add_light("fill", (8, -4, 6), 350)
add_light("rim", (2, 8, 8), 500)

cam_data = bpy.data.cameras.new("cam"); cam_data.lens = 42
cam = bpy.data.objects.new("cam", cam_data); scene.collection.objects.link(cam)
scene.camera = cam

def render(path, cam_loc, target, res=(1280, 960)):
    cam.location = cam_loc
    cam.rotation_euler = (Vector(target) - Vector(cam_loc)).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)

# classic close-up: hide others
for key, label, coll, off in built:
    hide = (key != "portal-gun-v2")
    for o in coll.objects: o.hide_render = hide
for o in label_coll.objects: o.hide_render = True
o0 = offsets[0]
render(os.path.join(OUT, "portal-gun-v2.png"),
       (o0.x - 3.4, o0.y - 4.6, o0.z + 2.6), (o0.x + 0.1, o0.y, o0.z + 0.35), (1280, 960))

# lineup
for key, label, coll, off in built:
    for o in coll.objects: o.hide_render = False
for o in label_coll.objects: o.hide_render = False
render(os.path.join(OUT, "portal-guns-lineup.png"),
       (0, -20.5, 11.5), (0, 0.1, 0.3), (1600, 1100))

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "portal-guns-all.blend"))
# also classic-only blend: hide others is not removal; save copy note via separate file
for key, label, coll, off in built:
    hide = (key != "portal-gun-v2")
    for o in coll.objects: o.hide_render = hide; o.hide_viewport = hide
for o in label_coll.objects: o.hide_render = True; o.hide_viewport = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "portal-gun-v2.blend"))
print("DONE", [k for k,_,_,_ in built])
