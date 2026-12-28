"""python mascot3d.py <sahna.blend> <dir> <worker> <workers> [frame,frame]   renders the Blender mascot alone, see-through, into <dir>/m3d (needs: pip install bpy==5.2.6)"""
import bpy, sys, os, json, math, time
from mathutils import Vector
B, D, w, n = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); S = json.load(open(f'{D}/stage.json')); os.makedirs(f'{D}/m3d', exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=B, load_ui=False, use_scripts=False); sc = bpy.context.scene; O = bpy.data.objects
for o in list(O):
    o.animation_data_clear()
    if o.name in ('fon', 'adam'): O.remove(o)
def mat(name, c, r):
    m = bpy.data.materials.new(name); m.use_nodes = True; p = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); p.inputs['Base Color'].default_value = (*c, 1); p.inputs['Roughness'].default_value = r; return m
def ell(m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24); o = bpy.context.object; o.data.materials.append(m); o.parent = root
    for q in o.data.polygons: q.use_smooth = True
    return o
root, star, cam, sh, smile = O['keiipker'], O['juldyz'], O['cam'], O['Plane'], O['kulki']; eyes = [O['Sphere.003'], O['Sphere.005']]; R = Vector(root.location); Z = 37.6 / 40
mouth, tongue = ell(mat('auz', (.10, .008, .02), .5)), ell(mat('til', (.75, .10, .13), .4))
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 10; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4; sc.render.threads_mode = 'FIXED'; sc.render.threads = max(1, 4 // n); sc.render.use_persistent_data = True
sc.render.film_transparent = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.compression = 30; sc.render.use_border = True; sc.render.use_crop_to_border = False
F = [int(x) for x in sys.argv[5].split(',')] if len(sys.argv) > 5 else range(len(S)); t0 = time.time(); k = 0
for f in list(F)[w::n]:
    if os.path.exists(f'{D}/m3d/{f:04}.png'): continue
    a = S[f]; c = a['cam']; cam.location = c[:3]; cam.rotation_euler = (Vector(c[3:6]) - Vector(c[:3])).to_track_quat('-Z', 'Y').to_euler()
    q = a['q']; root.location = R + Vector((0, 0, a['z'] * Z)); root.scale = (Z / math.sqrt(q), Z / math.sqrt(q), Z * q); root.rotation_euler = (a['rx'], a['ry'], a['rz']); star.rotation_euler = (math.pi / 2, .12 * math.sin(f / 30 * 3.9), 2 * math.pi * a['spin'])
    for e in eyes: e.scale = (.145, .06, .29 * a['eye'])
    h = 1 - .35 * min(a['z'] / .55, 1.6); sh.scale = (1.35 * h, .2 * h, 1); o = a['o']; smile.hide_render = o > .1; mouth.hide_render = tongue.hide_render = o <= .1
    y = -1.12 * math.sqrt(1 - ((1.17 - 1.38) / 1.2) ** 2); mouth.location = (0, y + .012, 1.17 - .05 * o); mouth.scale = (.25 * a['rd'], .05, .045 + .17 * o); mouth.rotation_euler = tongue.rotation_euler = (.17, 0, 0); tongue.location = (0, y - .012, 1.17 - .05 * o - (.045 + .17 * o) * .5); tongue.scale = (.14 * a['rd'], .045, (.045 + .17 * o) * .36)
    x, v, g = a['at']; r = 2.15 * g * Z; big = g > 180; sc.render.resolution_percentage = 75 if big else 100
    b = sc.render; b.border_min_x, b.border_max_x = [min(max(q_ / 1080, 0), 1) for q_ in (x - r, x + r)]; b.border_min_y, b.border_max_y = [min(max(1 - q_ / 1920, 0), 1) for q_ in (v + .45 * g * Z + 30, v - 4.1 * g * Z)]
    if b.border_max_x - b.border_min_x < .01: continue
    b.filepath = f'{D}/m3d/{f:04}.png'; bpy.ops.render.render(write_still=True); k += 1
print('WORKER', w, k, 'frames', round((time.time() - t0) / max(k, 1), 2), 's each')
