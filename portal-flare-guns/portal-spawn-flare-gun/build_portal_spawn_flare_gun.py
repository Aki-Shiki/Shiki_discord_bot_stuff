import bpy, math, os, random
from mathutils import Vector

OUT = os.path.expanduser("~/workspace/proactivity/2026-12-25-portal-spawn-flare-gun")
os.makedirs(OUT, exist_ok=True)
random.seed(7)

# clean
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
for coll in (bpy.data.meshes, bpy.data.curves, bpy.data.cameras, bpy.data.lights):
    pass

scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 24
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.04
scene.cycles.max_bounces = 4
scene.cycles.diffuse_bounces = 2
scene.cycles.glossy_bounces = 2
scene.cycles.transparent_max_bounces = 4
scene.cycles.caustics_reflective = False
scene.cycles.caustics_refractive = False
scene.cycles.use_denoising = True
scene.cycles.device = 'CPU'
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'None'
scene.view_settings.exposure = 0.0
scene.view_settings.gamma = 1.0
world = bpy.data.worlds.new("World") if not bpy.data.worlds else bpy.data.worlds[0]
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.92, 0.93, 0.94, 1)
bg.inputs[1].default_value = 1.0

def mat(name, color, rough=0.45, metal=0.0, emission=None, estr=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Alpha"].default_value = alpha
    if emission:
        # Blender 4/5 naming
        for key in ("Emission Color", "Emission"):
            if key in bsdf.inputs:
                bsdf.inputs[key].default_value = (*emission, 1)
                break
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = estr
    if alpha < 1:
        try:
            m.surface_render_method = 'DITHERED'
        except Exception:
            pass
    return m

ORANGE   = mat("Orange painted metal", (0.80, 0.20, 0.008), 0.38, 0.25)
ORANGE2  = mat("Orange dark panel",    (0.62, 0.14, 0.005), 0.45, 0.2)
ORANGE3  = mat("Orange light panel",   (0.92, 0.32, 0.02),  0.4, 0.2)
BLACK    = mat("Black rubber",         (0.018,0.018,0.02),  0.85, 0.0)
DARKMET  = mat("Dark metal",           (0.05,0.055,0.06),   0.35, 0.85)
STEEL    = mat("Steel",                (0.55,0.58,0.62),    0.28, 0.95)
GLASS    = mat("Green glass",          (0.05,0.55,0.10),    0.06, 0.0, emission=(0.0,0.30,0.03), estr=0.15, alpha=0.14)
LIQUID   = mat("Portal liquid",        (0.0,0.22,0.015),    0.15, 0.0, emission=(0.0,0.55,0.035), estr=0.85, alpha=0.90)
LIQ_LT   = mat("Liquid bubbles",       (0.30,0.95,0.30),    0.2,  0.0, emission=(0.15,0.95,0.18), estr=2.0)
GLOW     = mat("Glow green",           (0.0,0.55,0.06),     0.3,  0.0, emission=(0.0,0.72,0.07), estr=1.5)
YELLOW   = mat("Warning yellow",       (1.00,0.72,0.05),    0.5,  0.1, emission=(0.6,0.35,0.0), estr=0.25)
WHITE    = mat("Studio floor",         (0.93,0.94,0.95),    0.9,  0.0)

def finish(obj, material=None, bevel=0.0, smooth=False):
    if material:
        obj.data.materials.append(material)
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    if bevel > 0:
        mod = obj.modifiers.new("Bevel", 'BEVEL')
        mod.width = bevel
        mod.segments = 4
        mod.limit_method = 'ANGLE'
    return obj

def box(name, loc, dims, material, rot=(0,0,0), bevel=0.02):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name
    o.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, material, bevel=min(bevel, min(dims)*0.45))

def cyl(name, loc, radius, depth, material, axis='Z', rot_extra=(0,0,0), verts=48, bevel=0.008):
    rot = {'Z':(0,0,0), 'X':(0,math.radians(90),0), 'Y':(math.radians(90),0,0)}[axis]
    rot = tuple(a+b for a,b in zip(rot, rot_extra))
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name
    return finish(o, material, bevel=bevel, smooth=True)

def sphere(name, loc, radius, material, scale=(1,1,1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=radius, location=loc)
    o = bpy.context.active_object; o.name = name; o.scale = scale
    return finish(o, material, smooth=True)

def torus(name, loc, major, minor, material, rot=(0,0,0), scale=(1,1,1)):
    bpy.ops.mesh.primitive_torus_add(major_segments=64, minor_segments=20,
        major_radius=major, minor_radius=minor, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.scale = scale
    return finish(o, material, smooth=True)

D = math.radians

# ---------- main body (X: muzzle -1.18 .. rear +1.18, Z up, dial side = -Y) ----------
# barrel housing (front, boxy-orange) + round barrel
box("Barrel housing", (-0.78, 0, 0.20), (0.78, 0.46, 0.56), ORANGE, bevel=0.07)
box("Barrel housing lower", (-0.80, 0, -0.06), (0.72, 0.42, 0.22), ORANGE2, bevel=0.05)
cyl("Barrel tube", (-0.72, 0, 0.28), 0.235, 0.85, ORANGE3, axis='X')
# muzzle cap stack
cyl("Muzzle black ring", (-1.13, 0, 0.28), 0.265, 0.13, DARKMET, axis='X')
cyl("Muzzle orange cap", (-1.20, 0, 0.28), 0.24, 0.07, ORANGE, axis='X')
cyl("Muzzle bore 26mm", (-1.245, 0, 0.28), 0.13, 0.03, BLACK, axis='X')
torus("Muzzle rim", (-1.25, 0, 0.28), 0.13, 0.018, STEEL, rot=(0, D(90), 0))
for i in range(8):  # knurl blocks on muzzle ring
    a = i * math.pi/4
    box(f"Muzzle knurl {i}", (-1.13, 0.265*math.cos(a), 0.28+0.265*math.sin(a)),
        (0.11, 0.045, 0.045), BLACK, rot=(a,0,0), bevel=0.012)

# receiver (middle/rear)
box("Receiver", (0.42, 0, 0.20), (1.42, 0.50, 0.58), ORANGE, bevel=0.08)
box("Receiver top slope", (0.80, 0, 0.45), (0.68, 0.46, 0.16), ORANGE, rot=(0, D(-10), 0), bevel=0.05)
box("Rear cap", (1.14, 0, 0.16), (0.16, 0.44, 0.52), ORANGE2, rot=(0, D(-8), 0), bevel=0.05)
box("Lower frame", (-0.05, 0, -0.13), (1.15, 0.40, 0.20), ORANGE2, bevel=0.05)
box("Underbarrel rail", (-0.62, 0, -0.20), (0.70, 0.30, 0.10), DARKMET, bevel=0.03)
# side panels (dial side -Y, and mirrored plain side +Y)
for s, sname in ((-1, "near"), (1, "far")):
    y = s*0.255
    box(f"Side panel {sname}", (0.55, y, 0.22), (1.05, 0.02, 0.42), ORANGE3, bevel=0.008)
    box(f"Front side panel {sname}", (-0.80, s*0.24, 0.16), (0.62, 0.02, 0.38), ORANGE3, bevel=0.008)
    # panel split lines
    for x in (-0.48, 0.02, 0.95):
        box(f"Panel line {sname} {x}", (x, s*0.268, 0.20), (0.018, 0.012, 0.44), BLACK, bevel=0.004)
    box(f"Panel line h {sname}", (0.25, s*0.268, -0.02), (1.55, 0.012, 0.018), BLACK, bevel=0.004)
    # vents on barrel housing
    for i in range(3):
        box(f"Vent {sname} {i}", (-1.02+i*0.13, s*0.245, 0.02), (0.07, 0.015, 0.028), BLACK, bevel=0.006)
    # rivets
    for (x, z) in [(-1.08,0.42),(-0.52,0.42),(-1.08,-0.02),(0.98,0.42),(0.98,0.0),(-0.28,0.42)]:
        cyl(f"Rivet {sname} {x} {z}", (x, s*0.27, z), 0.022, 0.02, DARKMET, axis='Y', verts=20)
    # glowing green line along the side, with a diagonal jog
    box(f"Glow line {sname}", (-0.38, s*0.272, 0.10), (0.78, 0.014, 0.035), GLOW, bevel=0.006)
    box(f"Glow jog {sname}", (0.10, s*0.272, 0.16), (0.30, 0.014, 0.035), GLOW, rot=(0, D(-32), 0), bevel=0.006)

# warning triangle (no text) on near side
def triangle(name, cx, cy, cz, size, material):
    verts = [(cx, cy, cz+size), (cx-size*0.9, cy, cz-size*0.7), (cx+size*0.9, cy, cz-size*0.7)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], [(0,1,2)]); mesh.update()
    o = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(o)
    sol = o.modifiers.new("Solidify", 'SOLIDIFY'); sol.thickness = 0.012
    o.data.materials.append(material)
    return o
triangle("Warning triangle", -0.18, -0.275, 0.34, 0.075, YELLOW)
triangle("Warning triangle inner", -0.18, -0.283, 0.335, 0.045, ORANGE2)

# ---------- portal fluid tank on top ----------
tank_c = (-0.18, 0, 0.52)
cyl("Tank glass", tank_c, 0.22, 1.18, GLASS, axis='X', bevel=0.0)
cyl("Tank liquid", tank_c, 0.185, 1.08, LIQUID, axis='X', bevel=0.0)
sphere("Tank liquid front dome", (-0.72, 0, 0.52), 0.185, LIQUID, scale=(0.55,1,1))
sphere("Tank liquid rear dome", (0.36, 0, 0.52), 0.185, LIQUID, scale=(0.55,1,1))
# bubbles + swirl inside
for i in range(46):
    x = random.uniform(-0.68, 0.32)
    a = random.uniform(0, 2*math.pi); rr = random.uniform(0, 0.125)
    sphere(f"Bubble {i}", (x, rr*math.cos(a), 0.52+rr*math.sin(a)),
           random.uniform(0.012, 0.038), LIQ_LT)
for i, x in enumerate((-0.5, -0.18, 0.14)):
    torus(f"Liquid swirl {i}", (x, 0, 0.52), 0.11, 0.02, LIQ_LT, rot=(D(18), D(90), D(25)))
# black end caps + rings + bolts
for x, nm in ((-0.80, "front"), (0.44, "rear")):
    cyl(f"Tank cap {nm}", (x, 0, 0.52), 0.245, 0.16, DARKMET, axis='X')
    cyl(f"Tank cap face {nm}", (x + (-0.09 if nm=="front" else 0.09), 0, 0.52), 0.19, 0.04, BLACK, axis='X')
    torus(f"Tank cap ring {nm}", (x + (0.07 if nm=="front" else -0.07), 0, 0.52), 0.235, 0.022, STEEL, rot=(0, D(90), 0))
    for i in range(6):
        a = i*math.pi/3
        cyl(f"Tank bolt {nm} {i}", (x + (-0.115 if nm=="front" else 0.115), 0.145*math.cos(a), 0.52+0.145*math.sin(a)),
            0.02, 0.025, STEEL, axis='X', verts=6)
# tank supports down to body
for x in (-0.62, 0.28):
    box(f"Tank support {x}", (x, 0, 0.36), (0.14, 0.34, 0.22), DARKMET, bevel=0.03)
    torus(f"Tank strap {x}", (x, 0, 0.52), 0.228, 0.018, BLACK, rot=(0, D(90), 0))
# small filler knob on rear cap top
cyl("Tank filler", (0.44, 0, 0.79), 0.055, 0.07, BLACK, axis='Z', verts=24)

# rear sight nub
box("Rear sight", (0.88, 0, 0.53), (0.14, 0.09, 0.07), DARKMET, bevel=0.02)

# ---------- spawn dial (near side) ----------
dial_c = (0.52, -0.27, 0.24)
cyl("Dial base", dial_c, 0.285, 0.07, DARKMET, axis='Y')
cyl("Dial wheel", (0.52, -0.315, 0.24), 0.255, 0.07, BLACK, axis='Y')
torus("Dial rim", (0.52, -0.35, 0.24), 0.245, 0.02, STEEL, rot=(D(90),0,0))
for i in range(24):  # knurl / tick marks
    a = i*2*math.pi/24
    big = (i % 6 == 0)
    box(f"Dial tick {i}", (0.52+0.262*math.cos(a), -0.345, 0.24+0.262*math.sin(a)),
        (0.055 if big else 0.032, 0.02, 0.016), GLOW if big else STEEL, rot=(0, -a, 0), bevel=0.004)
cyl("Dial face", (0.52, -0.352, 0.24), 0.175, 0.015, DARKMET, axis='Y')
# green wireframe cube icon
bpy.ops.mesh.primitive_cube_add(location=(0.52, -0.375, 0.24), rotation=(D(28), D(-32), D(12)))
cube_icon = bpy.context.active_object; cube_icon.name = "Spawn cube icon"
cube_icon.dimensions = (0.15, 0.15, 0.15)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
wf = cube_icon.modifiers.new("Wireframe", 'WIREFRAME'); wf.thickness = 0.014
cube_icon.data.materials.append(GLOW)
sphere("Dial pointer dot", (0.52, -0.36, 0.24+0.215), 0.024, GLOW)
# small dial on far side (plain)
cyl("Dial far", (0.52, 0.28, 0.24), 0.20, 0.05, BLACK, axis='Y')

# mode switch lever below dial
box("Mode lever slot", (0.78, -0.27, -0.06), (0.34, 0.02, 0.07), BLACK, rot=(0, D(-18), 0), bevel=0.008)
box("Mode lever arm", (0.82, -0.32, -0.05), (0.19, 0.045, 0.055), DARKMET, rot=(0, D(30), 0), bevel=0.015)
sphere("Mode lever knob", (0.90, -0.34, -0.105), 0.052, BLACK)
sphere("Mode lever knob glow", (0.90, -0.385, -0.105), 0.02, GLOW)
for i, dx in enumerate((-0.12, 0.0, 0.12)):
    sphere(f"Mode dot {i}", (0.78+dx, -0.285, 0.015 - dx*0.32), 0.016, GLOW if i==1 else STEEL)

# ---------- grip, trigger, guard ----------
grip_rot = (0, D(-17), 0)
box("Grip core", (0.68, 0, -0.42), (0.30, 0.36, 0.78), ORANGE, rot=grip_rot, bevel=0.07)
box("Grip rubber back", (0.80, 0, -0.44), (0.16, 0.38, 0.72), BLACK, rot=grip_rot, bevel=0.06)
box("Grip rubber side near", (0.68, -0.185, -0.42), (0.24, 0.025, 0.62), BLACK, rot=grip_rot, bevel=0.01)
box("Grip rubber side far", (0.68, 0.185, -0.42), (0.24, 0.025, 0.62), BLACK, rot=grip_rot, bevel=0.01)
box("Grip baseplate", (0.79, 0, -0.79), (0.30, 0.38, 0.07), DARKMET, rot=grip_rot, bevel=0.025)
# anti-slip grooves across the front of the grip
for i in range(4):
    t = i/3.0
    x = 0.545 + 0.135*t + 0.0
    z = -0.22 - 0.42*t
    box(f"Grip groove {i}", (x+0.10, -0.205, z), (0.17, 0.016, 0.032), DARKMET, rot=grip_rot, bevel=0.008)
    box(f"Grip groove far {i}", (x+0.10, 0.205, z), (0.17, 0.016, 0.032), DARKMET, rot=grip_rot, bevel=0.008)
# trigger guard: flattened loop
torus("Trigger guard", (0.13, 0, -0.285), 0.215, 0.040, DARKMET, rot=(D(90),0,0), scale=(1.55, 0.74, 1.0))
box("Trigger", (0.28, 0, -0.28), (0.055, 0.07, 0.26), BLACK, rot=(0, D(22), 0), bevel=0.02)
box("Trigger shoe", (0.235, 0, -0.38), (0.05, 0.075, 0.12), STEEL, rot=(0, D(22), 0), bevel=0.015)

# hammer / rear detail + lanyard loop
box("Hammer", (1.08, 0, 0.48), (0.14, 0.12, 0.12), DARKMET, rot=(0, D(-25), 0), bevel=0.03)


# ---------- studio: floor + 3-point lights ----------
bpy.ops.mesh.primitive_plane_add(size=30, location=(0,0,-0.92))
floor = bpy.context.active_object; floor.name = "Studio floor"
floor.data.materials.append(WHITE)

def area_light(name, loc, energy, size, color=(1,1,1)):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy; ld.shape = 'DISK'; ld.size = size
    ld.color = color
    o = bpy.data.objects.new(name, ld); bpy.context.collection.objects.link(o)
    o.location = loc
    direction = Vector((0,0,0.05)) - Vector(loc)
    o.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    return o
area_light("Key light",  (-3.2, -4.2, 4.2), 260, 3.0, (1.0, 0.97, 0.92))
area_light("Fill light", (3.6, -3.4, 1.2), 90, 3.5, (0.92, 0.96, 1.0))
area_light("Rim light",  (2.8, 3.8, 3.6), 220, 2.5, (0.85, 1.0, 0.9))

def make_cam(name, loc, target=(0,0,0.02), ortho=None, lens=55):
    cd = bpy.data.cameras.new(name)
    if ortho:
        cd.type = 'ORTHO'; cd.ortho_scale = ortho
    else:
        cd.lens = lens
    o = bpy.data.objects.new(name, cd); bpy.context.collection.objects.link(o)
    o.location = loc
    direction = Vector(target) - Vector(loc)
    o.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    return o

cam_side  = make_cam("Cam side",  (0, -7, 0.02), ortho=2.95)
cam_top   = make_cam("Cam top",   (0, -0.001, 7), ortho=2.95)
cam_front = make_cam("Cam front", (-7, 0, 0.02), ortho=2.05)
cam_diag  = make_cam("Cam diagonal", (-3.1, -3.9, 1.75), target=(0,0,-0.02), lens=52)

# save blend + export fbx (meshes only)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "portal-spawn-flare-gun.blend"))
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.context.scene.objects:
    if o.type == 'MESH' and o.name != "Studio floor":
        o.select_set(True)
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "portal-spawn-flare-gun.fbx"),
                         use_selection=True, use_mesh_modifiers=True,
                         object_types={'MESH'}, bake_space_transform=True)

def render(cam, path, res_x, res_y, hide_floor):
    scene.camera = cam
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    floor.hide_render = hide_floor
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("RENDERED", path)

import sys
if os.environ.get("PREVIEW"):
    scene.cycles.samples = 8
    render(cam_side, os.path.join(OUT, "_preview.png"), 800, 545, True)
    render(cam_diag, os.path.join(OUT, "_preview_diag.png"), 800, 600, False)
    sys.exit(0)
render(cam_side,  os.path.join(OUT, "_side.png"),  1200, 815, True)
render(cam_top,   os.path.join(OUT, "_top.png"),   1200, 530, True)
render(cam_front, os.path.join(OUT, "_front.png"), 650, 815, True)
render(cam_diag,  os.path.join(OUT, "portal-spawn-flare-gun-diagonal.png"), 1200, 900, False)
print("ALL DONE")
