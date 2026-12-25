import bpy, math, os, random
from mathutils import Vector

OUT = os.path.expanduser("~/workspace/proactivity/2026-12-25-dimensional-flare-gun")
os.makedirs(OUT, exist_ok=True)
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 32
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.01
scene.cycles.device = 'CPU'
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 8
scene.cycles.transmission_bounces = 4
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Punchy'
scene.view_settings.exposure = -0.05
scene.render.film_transparent = True

# soft studio world gradient
world = bpy.data.worlds.new("World"); scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes; wl = world.node_tree.links
bg = wn["Background"]; bg.inputs[1].default_value = 0.55
tc = wn.new("ShaderNodeTexCoord"); grad = wn.new("ShaderNodeTexGradient")
ramp = wn.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].color = (0.72,0.78,0.85,1)
ramp.color_ramp.elements[1].color = (0.97,0.98,1.0,1)
wl.new(tc.outputs["Generated"], grad.inputs["Vector"])
wl.new(grad.outputs["Color"], ramp.inputs["Fac"])
wl.new(ramp.outputs["Color"], bg.inputs["Color"])

def mat(name,color,metallic=0.0,rough=0.45,emission=None,estr=0.0,alpha=1.0,
        clearcoat=0.0,transmission=0.0,noise_bump=0.0,noise_scale=18.0):
    m=bpy.data.materials.new(name); m.use_nodes=True
    nt=m.node_tree; b=nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value=(*color,1)
    b.inputs["Metallic"].default_value=metallic
    b.inputs["Roughness"].default_value=rough
    b.inputs["Alpha"].default_value=alpha
    if "Coat Weight" in b.inputs: b.inputs["Coat Weight"].default_value=clearcoat
    if "Coat Roughness" in b.inputs: b.inputs["Coat Roughness"].default_value=0.22
    if "Transmission Weight" in b.inputs: b.inputs["Transmission Weight"].default_value=transmission
    if emission:
        b.inputs["Emission Color"].default_value=(*emission,1)
        b.inputs["Emission Strength"].default_value=estr
    if alpha<1: m.surface_render_method='DITHERED'
    if noise_bump>0:
        tc=nt.nodes.new("ShaderNodeTexCoord")
        nz=nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value=noise_scale
        nz.inputs["Detail"].default_value=5.0
        nz.inputs["Roughness"].default_value=0.75
        bump=nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value=noise_bump
        bump.inputs["Distance"].default_value=0.012
        nt.links.new(tc.outputs["Object"],nz.inputs["Vector"])
        nt.links.new(nz.outputs["Fac"],bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"],b.inputs["Normal"])
        # subtle roughness variation
        mr=nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value=0.25; mr.inputs["From Max"].default_value=0.85
        mr.inputs["To Min"].default_value=max(0.05,rough-0.14)
        mr.inputs["To Max"].default_value=min(0.95,rough+0.18)
        nt.links.new(nz.outputs["Fac"],mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"],b.inputs["Roughness"])
    return m

# richer, less toy-like palette (linear-ish values for AgX)
ORANGE   = mat("orange painted metal",(0.60,0.10,0.004),0.35,0.34,clearcoat=0.55,noise_bump=0.18,noise_scale=26)
ORANGE_D = mat("orange dark",(0.30,0.05,0.005),0.35,0.42,clearcoat=0.3,noise_bump=0.2,noise_scale=26)
WHITE    = mat("ivory receiver",(0.62,0.61,0.55),0.55,0.30,clearcoat=0.35,noise_bump=0.10,noise_scale=34)
CREAM    = mat("grip panel resin",(0.68,0.63,0.52),0.0,0.52,noise_bump=0.35,noise_scale=55)
STEEL    = mat("brushed steel",(0.36,0.39,0.42),0.95,0.28,noise_bump=0.08,noise_scale=70)
STEEL_D  = mat("dark steel",(0.10,0.11,0.12),0.9,0.36,noise_bump=0.1,noise_scale=60)
DARK     = mat("black polymer",(0.025,0.028,0.032),0.1,0.48,noise_bump=0.3,noise_scale=65)
BRASS    = mat("brass",(0.55,0.34,0.07),1.0,0.26,noise_bump=0.06,noise_scale=50)
GLASS    = mat("tank glass",(0.55,0.85,0.62),0.0,0.05,alpha=0.16,clearcoat=1.0)
FLUID    = mat("portal fluid",(0.0,0.42,0.015),0,0.15,emission=(0.0,0.80,0.04),estr=1.05,alpha=0.98)
GREEN_S  = mat("green glow",(0.0,0.40,0.02),0,0.3,emission=(0.0,0.85,0.05),estr=1.7)
SCREEN   = mat("screen",(0.002,0.035,0.025),0.2,0.16,emission=(0.0,0.20,0.05),estr=0.7,clearcoat=0.8)
RED      = mat("red wire",(0.45,0.025,0.015),0,0.5,noise_bump=0.15)
YELLOW   = mat("yellow wire",(0.72,0.42,0.02),0,0.5,noise_bump=0.15)
BLUE     = mat("blue wire",(0.02,0.14,0.45),0,0.5,noise_bump=0.15)
COPPER   = mat("copper",(0.50,0.20,0.06),1.0,0.3)

def fin(o,m,bevel=0.0,smooth=False):
    if m: o.data.materials.append(m)
    if bevel>0:
        mod=o.modifiers.new("bev",'BEVEL'); mod.width=bevel; mod.segments=4
        mod.limit_method='ANGLE'
    if smooth:
        for p in o.data.polygons: p.use_smooth=True
    return o

def box(name,loc,size,m,rot=(0,0,0),bevel=0.02):
    bpy.ops.mesh.primitive_cube_add(location=loc,rotation=rot)
    o=bpy.context.object; o.name=name; o.dimensions=size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return fin(o,m,bevel)

def cyl(name,loc,r,depth,m,rot=(0,math.radians(90),0),verts=64):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=depth,location=loc,rotation=rot)
    o=bpy.context.object; o.name=name
    return fin(o,m,smooth=True)

def torus(name,loc,major,minor,m,rot=(0,math.radians(90),0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major,minor_radius=minor,
        major_segments=64,minor_segments=20,location=loc,rotation=rot)
    o=bpy.context.object; o.name=name
    return fin(o,m,smooth=True)

def sphere(name,loc,r,m,scale=(1,1,1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=32,radius=r,location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return fin(o,m,smooth=True)

def tube(name,points,r,m):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'
    cu.bevel_depth=r; cu.bevel_resolution=5; cu.resolution_u=24
    sp=cu.splines.new('BEZIER'); sp.bezier_points.add(len(points)-1)
    for bp,p in zip(sp.bezier_points,points):
        bp.co=p; bp.handle_left_type='AUTO'; bp.handle_right_type='AUTO'
    o=bpy.data.objects.new(name,cu); scene.collection.objects.link(o)
    cu.materials.append(m)
    return o

def lathe_x(name,profile,m,center_z=0.15,segments=72):
    """profile: list of (x, radius), revolved around X axis at z=center_z."""
    verts=[]; faces=[]
    for x,r in profile:
        for i in range(segments):
            a=2*math.pi*i/segments
            verts.append((x, r*math.cos(a), center_z + r*math.sin(a)))
    n=len(profile)
    for j in range(n-1):
        for i in range(segments):
            a=j*segments+i; b=j*segments+(i+1)%segments
            c=(j+1)*segments+(i+1)%segments; d=(j+1)*segments+i
            faces.append((a,b,c,d))
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
    o=bpy.data.objects.new(name,me); scene.collection.objects.link(o)
    return fin(o,m,smooth=True)

def extrude_xz(name,points,thickness,m,bevel=0.045,y=0.0):
    """points: (x,z) outline; extruded along Y."""
    n=len(points); h=thickness/2
    verts=[(x,y-h,z) for x,z in points]+[(x,y+h,z) for x,z in points]
    faces=[tuple(range(n-1,-1,-1)), tuple(range(n,2*n))]
    for i in range(n):
        j=(i+1)%n
        faces.append((i,j,n+j,n+i))
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
    o=bpy.data.objects.new(name,me); scene.collection.objects.link(o)
    return fin(o,m,bevel=bevel)

# ============ BARREL: smooth flared profile ============
profile=[
 (-1.97,0.415),(-1.96,0.465),(-1.90,0.472),(-1.80,0.452),(-1.68,0.415),
 (-1.55,0.372),(-1.42,0.338),(-1.30,0.318),(-1.16,0.306),(-1.00,0.300),
 (-0.86,0.300),(-0.78,0.312),(-0.74,0.330),(-0.70,0.330),(-0.66,0.305),
 (-0.60,0.300),
]
lathe_x("barrel flared",profile,ORANGE)
# muzzle inner bore + glowing rings, recessed
lathe_x("muzzle bore",[(-1.965,0.405),(-1.90,0.36),(-1.84,0.30),(-1.82,0.29)],STEEL_D)
cyl("bore back",(-1.815,0,0.15),0.29,0.02,DARK)
torus("muzzle ring outer",(-1.90,0,0.15),0.255,0.038,GREEN_S)
torus("muzzle ring inner",(-1.87,0,0.15),0.145,0.028,GREEN_S)
sphere("muzzle core",(-1.86,0,0.15),0.065,GREEN_S,scale=(0.6,1,1))
# barrel ribs + hinge
for i,x in enumerate([-1.24,-1.13]):
    torus(f"barrel rib{i}",(x,0,0.15),0.307,0.016,ORANGE_D)
cyl("hinge ring",(-0.565,0,0.15),0.335,0.13,STEEL)
torus("hinge groove",(-0.565,0,0.15),0.335,0.014,STEEL_D)
for s in (-1,1):  # hinge pin caps
    cyl("hinge pin",(-0.565,s*0.335,0.15),0.075,0.05,BRASS,rot=(math.radians(90),0,0))
# small front sight nub + barrel vents
box("front sight",(-1.55,0,0.55),(0.16,0.05,0.09),STEEL_D,bevel=0.02)
for i in range(4):
    box(f"barrel vent{i}",(-0.98+i*0.09,-0.295,0.28),(0.045,0.02,0.10),STEEL_D,bevel=0.008)

# ============ RECEIVER ============
box("receiver",(0.05,0,0.10),(1.28,0.46,0.62),WHITE,bevel=0.085)
box("receiver lower rail",(0.02,0,-0.245),(1.05,0.36,0.10),STEEL,bevel=0.035)
box("receiver top rail",(-0.02,0,0.455),(1.12,0.32,0.13),STEEL,bevel=0.04)
box("breech",(0.74,0,0.20),(0.36,0.44,0.58),ORANGE,rot=(0,math.radians(-7),0),bevel=0.07)
box("breech cap",(0.90,0,0.30),(0.10,0.38,0.44),ORANGE_D,rot=(0,math.radians(-7),0),bevel=0.04)
for s in (-1,1):
    box(f"side plate{s}",(0.0,s*0.238,0.07),(0.98,0.035,0.44),CREAM,bevel=0.03)
    # panel seam lines
    box(f"seam top{s}",(0.0,s*0.262,0.285),(0.92,0.012,0.014),STEEL_D,bevel=0.004)
    box(f"seam bot{s}",(0.0,s*0.262,-0.145),(0.92,0.012,0.014),STEEL_D,bevel=0.004)
# side display with UI bars of varying length
box("side display frame",(-0.08,-0.265,0.17),(0.46,0.05,0.22),DARK,bevel=0.025)
box("side display",(-0.08,-0.295,0.17),(0.40,0.02,0.17),SCREEN,bevel=0.008)
for i,(w,z) in enumerate([(0.30,0.225),(0.22,0.185),(0.34,0.145),(0.16,0.105)]):
    box(f"display ui{i}",(-0.08-(0.36-w)/2,-0.308,z),(w,0.01,0.022),GREEN_S,bevel=0.003)
# screws with slots
def screw(x,y,z,r=0.034):
    cyl("screw",(x,y,z),r,0.035,STEEL,rot=(math.radians(90),0,0),verts=32)
    box("screw slot",(x,y-0.02 if y<0 else y+0.02,z),(r*1.5,0.012,r*0.32),STEEL_D,
        rot=(0,0,random.uniform(0,3)),bevel=0.003)
for x in (-0.44,0.44):
    for z in (-0.07,0.27):
        screw(x,-0.27,z)
# copper contact dots + tiny labels plate
for i in range(3):
    cyl(f"contact{i}",(0.30+i*0.09,-0.27,-0.06),0.022,0.03,COPPER,rot=(math.radians(90),0,0),verts=24)

# ============ TOP FLUID TANK (glass + fluid + bubbles) ============
cyl("fluid inner",(0.02,0,0.73),0.145,0.74,FLUID)
cyl("tank glass",(0.02,0,0.73),0.175,0.80,GLASS)
# swirl inside: two tilted glowing tori
torus("fluid swirl1",(-0.10,0,0.73),0.085,0.026,GREEN_S,rot=(0,math.radians(65),0))
torus("fluid swirl2",(0.16,0,0.73),0.07,0.022,GREEN_S,rot=(0,math.radians(115),0))
for i in range(16):
    sphere(f"bubble{i}",(random.uniform(-0.32,0.36),random.uniform(-0.09,0.09),
           0.73+random.uniform(-0.09,0.09)),random.uniform(0.014,0.034),GREEN_S)
for x in (-0.42,0.46):
    cyl("tank cap",(x,0,0.73),0.195,0.11,STEEL)
    torus("tank cap ring",(x,0,0.73),0.195,0.024,STEEL_D)
    cyl("tank cap bolt",(x,0,0.73),0.07,0.14,BRASS)
tube("pipe front",[(-0.48,0,0.73),(-0.64,0,0.64),(-0.64,0,0.38)],0.042,STEEL)
tube("pipe rear",[(0.52,0,0.73),(0.65,0,0.62),(0.65,0,0.44)],0.038,STEEL)
for x in (-0.30,0.34):
    box("tank saddle",(x,0,0.53),(0.12,0.24,0.18),STEEL_D,bevel=0.03)
    torus("tank strap",(x,0,0.73),0.185,0.018,STEEL_D)

# ============ DIALS (knurled) ============
for i,x in enumerate([-0.20,0.20]):
    cyl(f"mode dial{i}",(x,0.17,0.565),0.105,0.10,STEEL_D,rot=(0,0,0),verts=48)
    cyl(f"dial top{i}",(x,0.17,0.62),0.085,0.025,STEEL,rot=(0,0,0),verts=48)
    for k in range(18):
        a=2*math.pi*k/18
        box(f"knurl{i}_{k}",(x+0.108*math.cos(a),0.17+0.108*math.sin(a),0.565),
            (0.022,0.022,0.085),DARK,rot=(0,0,a),bevel=0.004)
    box(f"dial pointer{i}",(x+0.045,0.17,0.64),(0.09,0.03,0.018),GREEN_S,bevel=0.004)
# tick marks around dials
for x in (-0.20,0.20):
    for k in range(7):
        a=math.radians(-120+k*40)
        box("dial tick",(x+0.155*math.cos(a),0.17+0.155*math.sin(a),0.525),
            (0.035,0.012,0.012),STEEL_D,rot=(0,0,a),bevel=0.002)

# ============ SCREEN ============
scr_rot=(math.radians(-14),math.radians(12),math.radians(-9))
box("screen frame",(0.64,-0.44,0.58),(0.50,0.075,0.42),DARK,rot=scr_rot,bevel=0.045)
box("screen bezel",(0.64,-0.475,0.58),(0.44,0.03,0.36),STEEL_D,rot=scr_rot,bevel=0.02)
box("screen glass",(0.64,-0.49,0.58),(0.40,0.02,0.32),SCREEN,rot=scr_rot,bevel=0.01)
# UI: header bar + text lines + side gauge (approx positions on tilted face)
for i,(w,dz) in enumerate([(0.30,0.12),(0.24,0.07),(0.32,0.02),(0.20,-0.03),(0.27,-0.08)]):
    box(f"screen ui{i}",(0.60-(0.34-w)/2,-0.505,0.58+dz),(w,0.01,0.026),GREEN_S,rot=scr_rot,bevel=0.003)
for i in range(5):
    box(f"screen gauge{i}",(0.80,-0.505,0.48+i*0.05),(0.045,0.01,0.032),
        GREEN_S if i<4 else STEEL_D,rot=scr_rot,bevel=0.003)
tube("screen arm",[(0.42,-0.18,0.42),(0.52,-0.34,0.48),(0.58,-0.42,0.52)],0.034,STEEL)
sphere("screen joint",(0.42,-0.18,0.42),0.055,BRASS)

# ============ ANTENNA ============
cyl("antenna base",(0.80,0.15,0.60),0.065,0.12,STEEL,rot=(0,0,0),verts=32)
cyl("antenna",(0.80,0.15,1.00),0.014,0.72,STEEL_D,rot=(0,0,0),verts=20)
sphere("antenna tip",(0.80,0.15,1.39),0.042,GREEN_S)
torus("antenna ring",(0.80,0.15,1.18),0.035,0.01,BRASS,rot=(0,0,0))

# ============ WIRING (with cable clips) ============
tube("wire red",[(0.56,-0.27,0.38),(0.34,-0.36,0.04),(0.52,-0.33,-0.20),(0.76,-0.26,-0.30)],0.023,RED)
tube("wire yellow",[(0.48,-0.27,0.32),(0.26,-0.38,-0.04),(0.46,-0.35,-0.27)],0.021,YELLOW)
tube("wire blue",[(0.64,-0.27,0.30),(0.44,-0.37,-0.10),(0.68,-0.30,-0.34)],0.021,BLUE)
for x,z in [(0.34,0.04),(0.52,-0.20)]:
    torus("cable clip",(x,-0.345,z),0.055,0.014,STEEL_D,rot=(math.radians(90),0,0))

# ============ GRIP: shaped profile ============
grip_pts=[(0.58,0.04),(0.78,0.12),(0.97,0.04),(1.05,-0.24),(1.12,-0.54),
          (1.15,-0.82),(1.06,-0.95),(0.86,-0.93),(0.75,-0.64),(0.65,-0.34),(0.58,-0.12)]
extrude_xz("grip frame",grip_pts,0.34,ORANGE,bevel=0.055)
panel_pts=[(0.69,-0.04),(0.89,0.0),(0.98,-0.26),(1.04,-0.54),(1.06,-0.79),
           (0.94,-0.86),(0.83,-0.60),(0.74,-0.32),(0.69,-0.14)]
for s in (-1,1):
    extrude_xz(f"grip panel{s}",panel_pts,0.045,CREAM,bevel=0.03,y=s*0.185)
    screw(0.84,s*0.22,-0.18,0.032)
    screw(0.96,s*0.22,-0.74,0.032)
    # grip texture grooves on panel
    for i in range(5):
        box(f"grip groove{s}_{i}",(0.86+i*0.035,s*0.212,-0.38-i*0.09),
            (0.20,0.012,0.018),STEEL_D,rot=(0,math.radians(-18),0),bevel=0.004)
box("grip butt",(1.00,0,-0.97),(0.44,0.37,0.13),ORANGE_D,rot=(0,math.radians(10),0),bevel=0.05)
torus("lanyard ring",(1.13,0,-1.11),0.085,0.018,STEEL,rot=(0,0,0))
cyl("lanyard post",(1.08,0,-1.03),0.03,0.10,STEEL_D,rot=(0,math.radians(30),0),verts=24)

# ============ TRIGGER ============
tube("trigger guard",[(0.06,0,-0.20),(0.08,0,-0.46),(0.28,0,-0.60),(0.52,0,-0.58),(0.66,0,-0.42),(0.66,0,-0.18)],0.042,ORANGE)
tube("trigger",[(0.50,0,-0.16),(0.45,0,-0.36),(0.52,0,-0.50)],0.034,STEEL_D)
box("hammer",(0.90,0,0.50),(0.15,0.13,0.32),STEEL_D,rot=(0,math.radians(28),0),bevel=0.035)
for i in range(3):
    box(f"hammer groove{i}",(0.96-i*0.03,0,0.60-i*0.05),(0.10,0.15,0.02),DARK,
        rot=(0,math.radians(28),0),bevel=0.005)
box("latch",(0.68,0,0.54),(0.30,0.20,0.10),STEEL,bevel=0.025)
cyl("latch pin",(0.68,-0.12,0.54),0.04,0.06,BRASS,rot=(math.radians(90),0,0),verts=28)

# ============ CARTRIDGE ============
cart=( -0.52,-0.88,-1.02); cart_rot=(0,math.radians(118),0)
cyl("cartridge fluid",cart,0.115,0.52,FLUID,rot=cart_rot)
cyl("cartridge glass",cart,0.135,0.56,GLASS,rot=cart_rot)
torus("cartridge swirl",cart,0.07,0.022,GREEN_S,rot=(0,math.radians(95),0))
for i in range(7):
    sphere(f"cart bubble{i}",(cart[0]+random.uniform(-0.16,0.16),cart[1]+random.uniform(-0.06,0.06),
           cart[2]+random.uniform(-0.10,0.10)),random.uniform(0.015,0.03),GREEN_S)
cyl("cartridge base",(-0.24,-0.88,-1.18),0.145,0.15,BRASS,rot=cart_rot)
cyl("cartridge rim",(-0.155,-0.88,-1.225),0.16,0.055,BRASS,rot=cart_rot)
torus("cartridge groove",(-0.30,-0.88,-1.145),0.14,0.016,STEEL_D,rot=cart_rot)

# ============ STUDIO: backdrop + shadow floor ============
# cyclorama: big curved backdrop via lathe-like strip
verts=[]; faces=[]; SEG=28
for i in range(SEG+1):
    t=i/SEG
    # from floor front, curving up at back (+Y)
    y=-6+11*t
    z=-1.5 + (max(0.0,(t-0.62)/0.38)**2)*7.0
    verts.append((-9,y,z)); verts.append((9,y,z))
for i in range(SEG):
    a=2*i; faces.append((a,a+1,a+3,a+2))
me=bpy.data.meshes.new("backdrop"); me.from_pydata(verts,[],faces); me.update()
bd=bpy.data.objects.new("backdrop",me); scene.collection.objects.link(bd)
fin(bd,mat("backdrop",(0.80,0.84,0.89),0,0.95),smooth=True)

def light(name,loc,energy,size=5,color=(1,1,1)):
    ld=bpy.data.lights.new(name,'AREA'); ld.energy=energy; ld.shape='DISK'
    ld.size=size; ld.color=color
    o=bpy.data.objects.new(name,ld); o.location=loc; scene.collection.objects.link(o)
    o.rotation_euler=(Vector((-0.2,0,-0.1))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return o
light("key softbox",(-3.5,-5.5,5.5),900,6,(1.0,0.97,0.92))
light("fill softbox",(4.5,-4,1.5),320,7,(0.92,0.96,1.0))
light("rim",(2.5,5.5,4.5),800,5,(0.9,1.0,0.95))
light("top strip",(0,-1,7),350,8)
# green practical glow from tank
pl=bpy.data.lights.new("tank glow",'POINT'); pl.energy=6; pl.color=(0.2,1.0,0.3)
po=bpy.data.objects.new("tank glow",pl); po.location=(0.02,-0.55,0.85)
scene.collection.objects.link(po)

cam_data=bpy.data.cameras.new("cam"); cam=bpy.data.objects.new("cam",cam_data)
scene.collection.objects.link(cam); scene.camera=cam
def look(loc,target=(-0.15,0,-0.15)):
    cam.location=loc
    cam.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
def render(name,loc,ortho=None,target=(-0.15,0,-0.15),res=(1600,1200),transparent=False):
    scene.render.resolution_x,scene.render.resolution_y=res
    scene.render.film_transparent=transparent
    bd.hide_render=transparent
    if ortho:
        cam_data.type='ORTHO'; cam_data.ortho_scale=ortho
    else:
        cam_data.type='PERSP'; cam_data.lens=50
    look(loc,target)
    scene.render.filepath=os.path.join(OUT,name)
    bpy.ops.render.render(write_still=True)
    print("rendered",name)

# three-view parts (transparent, composited later)
render("v2_view_side.png",(-0.15,-10,-0.15),ortho=4.9,res=(1800,1350),transparent=True)
render("v2_view_front.png",(-10,0,-0.15),ortho=3.6,res=(1350,1350),transparent=True)
cam_data.type='ORTHO'; cam_data.ortho_scale=4.9
scene.render.film_transparent=True; bd.hide_render=True
scene.render.resolution_x,scene.render.resolution_y=1800,1000
cam.location=(-0.15,0,10); cam.rotation_euler=(0,0,math.radians(90))
scene.render.filepath=os.path.join(OUT,"v2_view_top.png")
bpy.ops.render.render(write_still=True)
print("rendered v2_view_top.png")
# diagonal hero shot
render("dimensional-flare-gun-v2-diagonal.png",(-4.4,-5.6,2.7),
       target=(-0.2,0,-0.2),res=(2000,1500),transparent=False)

# export (no backdrop)
bd.hide_render=True
for o in bpy.context.scene.objects: o.select_set(o.name!="backdrop")
bpy.context.view_layer.objects.active=bpy.data.objects["receiver"]
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT,"dimensional-flare-gun-v2.fbx"),
                         use_selection=True,apply_unit_scale=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,"dimensional-flare-gun-v2.blend"))
print("done v2")
