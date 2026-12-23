"""Adegan 3D uji (tanpa data pribadi): pola kotak mirip QR yang berputar. Cycles CPU."""
import bpy, math, os, random

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def material(name, rgb):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*rgb, 1)
    return m

def box(x, y, z, sx, sy, sz, mat, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z))
    o = bpy.context.object
    o.scale = (sx, sy, sz)
    o.data.materials.append(mat)
    o.parent = parent
    return o

white, black, red = material('w', (.8, .8, .78)), material('k', (.01, .01, .012)), material('r', (.55, .01, .02))
root = bpy.data.objects.new('root', None)
sc.collection.objects.link(root)
box(0, 0, -.2, 11, 11, .4, white, root)
rnd = random.Random(7)
corners = [(0, 0), (6, 0), (0, 6)]
for gx in range(9):
    for gy in range(9):
        corner = any(cx <= gx < cx + 3 and cy <= gy < cy + 3 for cx, cy in corners)
        if corner or rnd.random() < .45:
            box(gx - 4, gy - 4, .2, .92, .92, .4, red if corner else black, root)
for f, ang in ((1, 0), (48, 90)):
    root.rotation_euler.z = math.radians(ang)
    root.keyframe_insert('rotation_euler', frame=f)

cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
cam.location = (0, -17, 15)
cam.rotation_euler = (math.radians(49), 0, 0)
cam.data.lens = 55
sc.collection.objects.link(cam)
sc.camera = cam
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
sun.data.energy = 3
sun.rotation_euler = (math.radians(40), math.radians(25), 0)
sc.collection.objects.link(sun)
sc.world = bpy.data.worlds.new('w')
sc.world.use_nodes = True
bg = sc.world.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (.35, .37, .4, 1)

sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = 16
sc.cycles.use_denoising = False
sc.render.resolution_x, sc.render.resolution_y = 854, 480
sc.render.image_settings.file_format = 'PNG'
sc.frame_start, sc.frame_end = 1, 48
sc.render.filepath = os.path.abspath('frames') + '/'
bpy.ops.render.render(animation=True)
