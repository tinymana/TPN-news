"""Turns the anchor puppet into a light, jointed web model: one mesh per joint and material. Joints keep their own pivots.
   python tools/export_anchor.py TPN_On_Air.blend work_dir"""
import bpy, sys, os
from mathutils import Matrix
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src), use_scripts=False)
S = bpy.context.scene; C = bpy.data.collections['TPN • Anchor']
base = lambda n: n.split('.')[0].strip()
JOINT = {'ANCHOR': 'Root', 'Spine': 'Spine', 'Head • swivel': 'Head', 'Jaw • X 0 to 34 degrees': 'Jaw', 'Shoulder': 'Shoulder', 'Elbow': 'Elbow', 'Wrist': 'Wrist', 'Eye socket': 'Socket'}
def select(obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
names = {}                                        # L and R are screen left and right
for o in C.all_objects:
    if o.type == 'EMPTY':
        n = JOINT[base(o.name)]; names[o.name] = n if n in ('Root', 'Spine', 'Head', 'Jaw') else n + ('_L' if o.matrix_world.translation.x < 0 else '_R')
extra = {}                                        # things in the eye that move by themselves: the pupil, and the lash band that does a brow's job
for o in list(C.all_objects):
    if o.type == 'EMPTY' and names[o.name].startswith('Socket'):
        for k in ('Pupil', 'Lash', 'Lid'):
            e = bpy.data.objects.new(k + names[o.name][6:], None); S.collection.objects.link(e); e.parent = o; extra[(o.name, k)] = e; names[e.name] = k + names[o.name][6:]
bpy.context.view_layer.update()
geo = [o for o in C.all_objects if o.type in ('MESH', 'CURVE') and not o.hide_render]
for o in geo:
    if o.data.users > 1: o.data = o.data.copy()
    if o.type == 'CURVE' and base(o.name) == 'Tousled tuft': o.data.bevel_resolution = 1; o.data.resolution_u = 5
select(geo); bpy.ops.object.convert(target='MESH'); geo = list(bpy.context.selected_objects); groups = {}
for o in geo:
    p, b, m = o.parent, base(o.name), o.data.materials[0].name
    if b in ('Pupil', 'Glint'): p = extra[(p.name, 'Pupil')]
    elif b == 'Lash band': p = extra[(p.name, 'Lash')]
    elif b == 'Upper lid': p = extra[(p.name, 'Lid')]
    o.data.transform(p.matrix_world.inverted() @ o.matrix_world); o.parent = p; o.matrix_parent_inverse = Matrix(); o.matrix_basis = Matrix()
    kind = 'hair' if b == 'Tousled tuft' else 'nap' if b == 'Fleece nap' else 'body'
    if names[p.name] == 'Root': kind = 'legs'
    groups.setdefault((p.name, m, kind), []).append(o)
final = []
for (p, m, kind), obs in groups.items():
    for o in obs:
        for u in list(o.data.uv_layers): o.data.uv_layers.remove(u)
    select(obs)
    if len(obs) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = o.data.name = f"{kind}~{m.replace(' ', '_')}~{names[p]}"; final.append(o)
for n, v in list(names.items()): bpy.data.objects[n].name = 'J_' + v
js = [o for o in bpy.data.objects if o.name.startswith('J_')]
bpy.context.view_layer.update(); select(js + final)
bpy.ops.export_scene.gltf(filepath=os.path.join(out, 'anchor_raw.glb'), export_format='GLB', use_selection=True, export_animations=False, export_yup=True, export_texcoords=False, export_materials='EXPORT', export_image_format='NONE')
for o in sorted(final, key=lambda o: -len(o.data.polygons)): print(o.name, len(o.data.polygons))
