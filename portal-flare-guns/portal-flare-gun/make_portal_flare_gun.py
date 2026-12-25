import bpy, math, os
from mathutils import Vector

OUT = os.path.expanduser("~/workspace/proactivity/2026-12-25-portal-flare-gun")
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 24
scene.cycles.device = 'CPU'
scene.cycles.use_denoising = True
scene.render.resolution_x = 1000
scene.render.resolution_y = 750
scene.render.film_transparent = False
scene.view_settings.view_transform = 'Standard'
world = bpy.data.worlds.new("World"); scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.92,0.94,0.96,1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.45

def mat(name, color, metallic=0.0, rough=0.45, emission=None, estr=0.0, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color,1)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Alpha"].default_value = alpha
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*emission,1)
        bsdf.inputs["Emission Strength"].default_value = estr
    if alpha < 1:
        m.surface_render_method = 'DITHERED'
    return m

WHITE = mat("white",(0.88,0.90,0.90),0.15,0.35)
ORANGE = mat("flare orange",(0.85,0.22,0.02),0.05,0.4)
DARK = mat("dark metal",(0.08,0.09,0.10),0.6,0.35)
GRIP = mat("grip",(0.05,0.05,0.06),0.0,0.8)
STEEL = mat("steel",(0.55,0.58,0.60),0.85,0.3)
BRASS = mat("brass",(0.75,0.52,0.15),0.9,0.3)
RED = mat("flare red",(0.75,0.03,0.02),0.0,0.4,emission=(1,0.1,0.05),estr=0.6)
GREEN = mat("portal green",(0.02,0.75,0.15),0.0,0.15,emission=(0.05,0.95,0.2),estr=1.6,alpha=0.92)
GREEN_SOLID = mat("green lamp",(0.05,0.9,0.25),0,0.3,emission=(0.1,1,0.3),estr=1.8)
CYAN = mat("tool cyan",(0.05,0.75,0.95),0,0.25,emission=(0.1,0.8,1),estr=1.6)
SCREEN = mat("screen",(0.02,0.18,0.25),0.2,0.2,emission=(0.05,0.5,0.7),estr=0.9)
YELLOW = mat("yellow",(0.95,0.75,0.1),0,0.4)

def finish(o, material, bevel=0.0):
    if material: o.data.materials.append(material)
    if bevel:
        mod = o.modifiers.new("bev","BEVEL"); mod.width = bevel; mod.segments = 2
    return o

def box(name, loc, scale, material, rot=(0,0,0), bevel=0.02):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, material, bevel)

def cyl(name, loc, radius, depth, material, rot=(0,0,0), verts=40):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    o=bpy.context.object; o.name=name
    return finish(o, material)

def sphere(name, loc, scale, material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.shade_smooth()
    return finish(o, material)

def torus(name, loc, major, minor, material, rot=(0,0,0), scale=(1,1,1)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=48, minor_segments=14, location=loc, rotation=rot)
    o=bpy.context.object; o.name=name; o.scale=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.shade_smooth()
    return finish(o, material)

RX = math.radians(90)
# --- Flare-gun body: thick short barrel along +X ---
cyl("barrel", (0.48,0,0.55), 0.29, 1.35, ORANGE, rot=(0,RX,0))
cyl("barrel_shroud_white", (0.18,0,0.55), 0.315, 0.55, WHITE, rot=(0,RX,0))
cyl("muzzle_ring", (1.16,0,0.55), 0.33, 0.14, DARK, rot=(0,RX,0))
cyl("muzzle_bore", (1.235,0,0.55), 0.21, 0.02, GRIP, rot=(0,RX,0))
torus("muzzle_red_ring", (1.24,0,0.55), 0.24, 0.025, RED, rot=(0,RX,0))
# top rib + front sight
box("top_rib",(0.55,0,0.87),(1.05,0.10,0.07),DARK)
box("front_sight",(1.05,0,0.96),(0.08,0.05,0.12),DARK)
# breech / receiver (break-action block)
box("receiver",(-0.38,0,0.50),(0.62,0.52,0.72),WHITE,bevel=0.05)
box("frame_under",(-0.05,0,0.13),(0.95,0.40,0.28),WHITE,bevel=0.04)
cyl("hinge_pin",(-0.08,0,0.28),0.09,0.58,STEEL,rot=(RX,0,0))
box("break_latch",(-0.62,0,0.92),(0.34,0.16,0.09),DARK,rot=(0,math.radians(-12),0))
# hammer
box("hammer",(-0.78,0,0.72),(0.14,0.14,0.34),DARK,rot=(0,math.radians(28),0))
# visible red flare cartridge in side loading window (both sides)
for s in (-1,1):
    box(f"load_window_{s}",(-0.38,s*0.27,0.55),(0.42,0.03,0.34),DARK)
    cyl(f"flare_cart_{s}",(-0.38,s*0.29,0.55),0.11,0.36,RED,rot=(0,RX,0))
    cyl(f"flare_brass_{s}",(-0.58,s*0.29,0.55),0.115,0.07,BRASS,rot=(0,RX,0))
# grip, angled back, with side panels + grooves
grip_rot=(0,math.radians(18),0)
box("grip",(-0.72,0,-0.28),(0.38,0.34,1.05),GRIP,rot=grip_rot,bevel=0.06)
for s in (-1,1):
    box(f"grip_panel_{s}",(-0.72,s*0.18,-0.28),(0.30,0.03,0.88),DARK,rot=grip_rot,bevel=0.03)
torus("lanyard_ring",(-0.95,0,-0.88),0.11,0.022,STEEL,rot=(RX,0,0))
# big trigger guard + trigger
torus("trigger_guard",(-0.18,0,-0.08),0.24,0.035,DARK,rot=(RX,0,0),scale=(1.25,1,0.85))
box("trigger",(-0.28,0,-0.02),(0.07,0.07,0.30),STEEL,rot=(0,math.radians(18),0))

# --- Portal dome on top ---
cyl("dome_base",(-0.28,0,0.92),0.30,0.12,WHITE)
cyl("dome_liquid",(-0.28,0,1.22),0.24,0.48,GREEN)
sphere("dome_top",(-0.28,0,1.46),(0.24,0.24,0.24),GREEN)
torus("portal_swirl",(-0.28,0,1.24),0.12,0.035,GREEN_SOLID,rot=(RX,0,0))
torus("portal_swirl2",(-0.28,0,1.24),0.07,0.028,GREEN_SOLID,rot=(RX,0,math.radians(40)))
sphere("portal_core",(-0.28,0,1.24),(0.055,0.055,0.055),GREEN_SOLID)
# three green lamps on front of shroud sides
for s in (-1,1):
    for i in range(3):
        cyl(f"lamp_{s}_{i}",(0.02+i*0.17,s*0.30,0.55),0.055,0.04,GREEN_SOLID,rot=(RX,0,0))

# --- Tool-Gun side screen + dial + buttons (both sides) ---
for s in (-1,1):
    box(f"screen_bezel_{s}",(0.28,s*0.22,0.10),(0.62,0.05,0.34),DARK)
    box(f"screen_{s}",(0.28,s*0.255,0.10),(0.52,0.02,0.25),SCREEN)
    for i,w in enumerate((0.34,0.24,0.40)):
        box(f"ui_bar_{s}_{i}",(0.28-(0.40-w)/2,s*0.27,0.17-i*0.07),(w,0.012,0.035),CYAN,bevel=0)
    cyl(f"mode_dial_{s}",(-0.28,s*0.24,0.08),0.13,0.08,DARK,rot=(RX,0,0))
    box(f"dial_pointer_{s}",(-0.28,s*0.29,0.16),(0.035,0.02,0.10),YELLOW,bevel=0)
    for i,m in enumerate((RED,GREEN_SOLID,CYAN)):
        cyl(f"mode_btn_{s}_{i}",(0.62,s*0.23,0.20-i*0.11),0.04,0.05,m,rot=(RX,0,0))

# --- Spawn emitter under barrel ---
box("emitter_mount",(0.55,0,0.18),(0.55,0.30,0.18),DARK,bevel=0.03)
cyl("emitter_cone",(0.88,0,0.10),0.13,0.30,STEEL,rot=(0,RX,0))
# cone tip: use cone primitive
bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.16, radius2=0.05, depth=0.28, location=(1.08,0,0.10), rotation=(0,RX,0))
cone=bpy.context.object; cone.name="emitter_tip"; finish(cone,CYAN)
torus("emitter_ring",(1.20,0,0.10),0.09,0.022,CYAN,rot=(0,RX,0))
sphere("spawn_orb",(1.34,0,0.10),(0.06,0.06,0.06),CYAN)
for s in (-1,1):
    box(f"emitter_prong_{s}",(1.16,s*0.14,0.10),(0.30,0.035,0.035),STEEL,rot=(0,0,s*math.radians(10)))

# lights
def light(name, loc, energy, rot):
    ld=bpy.data.lights.new(name,'SUN'); ld.energy=energy
    o=bpy.data.objects.new(name,ld); scene.collection.objects.link(o)
    o.location=loc; o.rotation_euler=rot
light("sun",(3,-4,6),3.2,(math.radians(50),0,math.radians(35)))
light("fill",(-4,4,3),1.2,(math.radians(60),0,math.radians(-120)))

# ground shadow catcher plane (not exported: hide from render? keep subtle)
bpy.ops.mesh.primitive_plane_add(size=12, location=(0,0,-1.02))
ground=bpy.context.object; ground.name="ground"
ground.data.materials.append(mat("ground",(0.86,0.88,0.90),0,0.9))

cam_data=bpy.data.cameras.new("cam"); cam=bpy.data.objects.new("cam",cam_data)
scene.collection.objects.link(cam); scene.camera=cam
TARGET=Vector((0.12,0,0.32))
def set_cam(loc, ortho=None, up_hint='Y'):
    cam.location=loc
    direction=TARGET-Vector(loc)
    cam.rotation_euler=direction.to_track_quat('-Z',up_hint).to_euler()
    if ortho:
        cam_data.type='ORTHO'; cam_data.ortho_scale=ortho
    else:
        cam_data.type='PERSP'; cam_data.lens=42

def render(name, loc, ortho=None, up='Y', res=(1000,750)):
    scene.render.resolution_x, scene.render.resolution_y = res
    set_cam(loc, ortho, up)
    scene.render.filepath=os.path.join(OUT,name)
    bpy.ops.render.render(write_still=True)
    print("rendered",name)

render("view_side.png",(0.12,-7,0.32),ortho=3.5,res=(900,900))
render("view_front.png",(7,0,0.32),ortho=3.2,res=(900,900))
render("view_top.png",(0.12,0,7),ortho=3.5,up='X',res=(900,900))
render("portal-flare-gun-diagonal.png",(3.6,-4.2,2.2),ortho=None,res=(1200,900))

# export without ground/camera/lights
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects:
    if o.type=='MESH' and o.name!='ground':
        o.select_set(True)
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT,"portal-flare-gun.fbx"), use_selection=True, apply_unit_scale=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,"portal-flare-gun.blend"))
print("DONE")
