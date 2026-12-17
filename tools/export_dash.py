"""Turns Dash the sock puppet into a light, jointed web model: one mesh per joint and material.
   python tools/export_dash.py TPN_Traffic_On_Air.blend work_dir"""
import bpy, sys, os
from mathutils import Matrix
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src), use_scripts=False)
S = bpy.context.scene; C = bpy.data.collections['TPN Traffic | Dash']; base = lambda n: n.split('.')[0].strip()
def select(obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
names = {}
for o in C.all_objects:
    if o.type == 'EMPTY': names[o.name] = 'Root' if o.name.startswith('DASH') else 'Head' if o.name.startswith('Head') else 'Jaw' if o.name.startswith('Jaw') else 'Socket_L' if o.name == 'Gaze -1' else 'Socket_R'
root = next(o for o in C.all_objects if names.get(o.name) == 'Root'); head = next(o for o in C.all_objects if names.get(o.name) == 'Head')
jaw = next(o for o in C.all_objects if names.get(o.name) == 'Jaw'); extra = {}
def empty(n, parent, loc=(0, 0, 0)):
    e = bpy.data.objects.new(n, None); S.collection.objects.link(e); e.parent = parent; e.location = loc; names[e.name] = n; return e
for o in list(C.all_objects):
    if names.get(o.name, '').startswith('Socket'): extra[o.name] = empty('Pupil' + names[o.name][6:], o)
brow = {}
bpy.context.view_layer.update()
geo = [o for o in C.all_objects if o.type in ('MESH', 'CURVE') and not o.hide_render]
for o in geo:
    if o.data.users > 1: o.data = o.data.copy()
    if o.type == 'CURVE' and base(o.name) == 'Yarn crest': o.data.bevel_resolution = 1; o.data.resolution_u = 5
select(geo); bpy.ops.object.convert(target='MESH'); geo = list(bpy.context.selected_objects); groups = {}
for o in geo:
    p, b = o.parent, base(o.name); m = o.data.materials[0].name
    if b in ('Iris', 'Pupil', 'Catchlight', 'Spark'): p = extra[p.name]
    elif b == 'Expressive brow':
        co = [o.matrix_world @ v.co for v in o.data.vertices]; c = sum(co, co[0] * 0) / len(co); side = 'L' if (head.matrix_world.inverted() @ c).x < 0 else 'R'
        p = empty('Brow_' + side, head, head.matrix_world.inverted() @ c); bpy.context.view_layer.update()
    o.data.transform(p.matrix_world.inverted() @ o.matrix_world); o.parent = p; o.matrix_parent_inverse = Matrix(); o.matrix_basis = Matrix()
    kind = {'Yarn crest': 'hair', 'Fleece nap': 'nap', 'Sock | ankle': 'ankle', 'Sport stripe': 'ankle', 'Toe • smile': 'sock', 'Heel • jaw': 'sock', 'Dash • new patch': 'patch'}.get(b, 'body')
    groups.setdefault((p.name, m, kind), []).append(o)
final = []
for (p, m, kind), obs in groups.items():
    if kind != 'patch':
        for o in obs:
            for u in list(o.data.uv_layers): o.data.uv_layers.remove(u)
    select(obs)
    if len(obs) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = o.data.name = f"{kind}~{m.replace(' ', '_').replace('•', '').replace('__', '_')}~{names[p]}"; final.append(o)
root.matrix_world = Matrix(); bpy.context.view_layer.update()
for n, v in list(names.items()): bpy.data.objects[n].name = 'J_' + v
js = [o for o in bpy.data.objects if o.name.startswith('J_')]; select(js + final)
bpy.ops.export_scene.gltf(filepath=os.path.join(out, 'dash_raw.glb'), export_format='GLB', use_selection=True, export_animations=False, export_yup=True, export_texcoords=True, export_materials='EXPORT', export_image_format='NONE')
for o in sorted(final, key=lambda o: -len(o.data.polygons)): print(o.name, len(o.data.polygons))
