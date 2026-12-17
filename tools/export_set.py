"""Turns a TPN studio into a web set: one mesh with Cycles light baked in, the glowing strips, the LED world map and the screens.
   pip install bpy    then:   python tools/export_set.py TPN_On_Air.blend work_dir [texture size] [samples]
   Works for both studios: the news desk and Dash's traffic desk."""
import bpy, sys, os, time, math
import numpy as np
src, out = sys.argv[1], sys.argv[2]
SIZE = int(sys.argv[3]) if len(sys.argv) > 3 else 3072
SPP = int(sys.argv[4]) if len(sys.argv) > 4 else 64
os.makedirs(out, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src), use_scripts=False)
S = bpy.context.scene
cast = {o for c in bpy.data.collections if c.name in ('TPN • Anchor', 'TPN Traffic | Dash') for o in c.all_objects}
GLOW = {'Ice', 'Live', 'Polar', 'Lightbox', 'Signal', 'Go', 'Stop', 'Traffic green'}
picture = lambda o: bool(o.data.materials and o.data.materials[0] and o.data.materials[0].node_tree and any(n.type == 'TEX_IMAGE' for n in o.data.materials[0].node_tree.nodes))
NAMES = {'MAP • replace image': 'SCREEN_MAP', 'HWY 01': 'SCREEN_1', 'HWY 02': 'SCREEN_2', 'HWY 03': 'SCREEN_3', 'TPN Traffic • desk': 'PLATE'}
def select(obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
def merge(obs, name):
    for o in obs:
        if o.data.users > 1: o.data = o.data.copy()
    select(obs); bpy.ops.object.convert(target='MESH'); obs = list(bpy.context.selected_objects)
    select(obs); bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
    select(obs); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    select(obs)
    if len(obs) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = o.data.name = name; return o
# --- what the shiny things reflect: one photo of the room, taken from the desk
S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'
cam = bpy.data.objects.new('ENV', bpy.data.cameras.new('ENV')); S.collection.objects.link(cam)
cam.location = (0, -3.6, 3.3); cam.rotation_euler = (math.pi / 2, 0, 0); cam.data.type = 'PANO'; cam.data.panorama_type = 'EQUIRECTANGULAR'
for o in cast: o.hide_render = True
old = S.camera; S.camera = cam; S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = 512, 256, 100
S.cycles.samples = 128; S.cycles.use_denoising = True; S.render.image_settings.file_format = 'HDR'; S.render.filepath = os.path.join(out, 'env.hdr')
bpy.ops.render.render(write_still=True); S.camera = old
for o in cast: o.hide_render = False                    # he stays for the bake, so his soft shadow is on the desk and the chair
mat = lambda o: o.data.materials[0].name if o.data.materials and o.data.materials[0] else ''
geo = [o for o in S.objects if o.type in ('MESH', 'CURVE', 'FONT') and o not in cast and not o.hide_render and not (o.parent and o.parent.name.startswith('HWY') and o.name.startswith(('DEMO', 'ID', 'Pilot')))]   # the camera labels are drawn live
pics = [o for o in geo if picture(o)]; geo = [o for o in geo if o not in pics]
world = [o for o in geo if mat(o) == 'Pixels']; glow = [o for o in geo if mat(o) in GLOW]; solid = [o for o in geo if o not in world and o not in glow]
print('solid', len(solid), 'glow', len(glow), 'map', len(world), flush=True)
SET, GLO = merge(solid, 'SET'), merge(glow, 'GLOW'); rest = [GLO] + ([merge(world, 'WORLD')] if world else [])
SCR = [merge([o], NAMES.get(o.name, o.name)) for o in pics]
for o in rest:
    for l in list(o.data.uv_layers): o.data.uv_layers.remove(l)
for l in list(SET.data.uv_layers): SET.data.uv_layers.remove(l)
uv = SET.data.uv_layers.new(name='LM'); SET.data.uv_layers.active = uv; uv.active_render = True
select([SET]); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.0008, area_weight=0., scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
print('unwrapped', len(SET.data.polygons), flush=True)
img = bpy.data.images.new('BAKE', SIZE, SIZE, float_buffer=True, alpha=False); img.colorspace_settings.name = 'Non-Color'; mine = []
for m in SET.data.materials:
    n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = img; mine.append((m, n))
    for x in m.node_tree.nodes: x.select = False
    n.select = True; m.node_tree.nodes.active = n
S.cycles.samples = SPP; S.cycles.use_adaptive_sampling = False; S.cycles.max_bounces = 5; S.cycles.diffuse_bounces = 3; S.cycles.sample_clamp_indirect = 3
S.render.bake.margin = 8; S.render.bake.use_pass_direct = S.render.bake.use_pass_indirect = S.render.bake.use_pass_color = True
select([SET]); t = time.time(); bpy.ops.object.bake(type='DIFFUSE'); print('bake', round(time.time() - t), 's', flush=True)
a = np.empty(SIZE * SIZE * 4, np.float32); img.pixels.foreach_get(a); a = a.reshape(SIZE, SIZE, 4)[..., :3]; np.save(os.path.join(out, 'bake.npy'), a[::-1].astype(np.float16))
for m, n in mine: m.node_tree.nodes.remove(n)
select([SET, *rest, *SCR])
bpy.ops.export_scene.gltf(filepath=os.path.join(out, 'set_raw.glb'), export_format='GLB', use_selection=True, export_animations=False, export_yup=True, export_apply=False, export_normals=True, export_texcoords=True, export_materials='EXPORT', export_image_format='NONE')
print('done', flush=True)
