"""Inspect the production hanger and shaft as assembled. Does not alter the main blend.
Blender 5.3.1 -b --factory-startup --disable-autoexec -P tools/joint_detail.py -- ROOT OUTDIR [--draft]
"""
import bpy,sys,math,json,hashlib,os,csv
from pathlib import Path
from mathutils import Vector as V
args=sys.argv[sys.argv.index('--')+1:]
root=Path(args[0]).resolve();out=Path(args[1]).resolve();out.mkdir(exist_ok=True,parents=True)
file=root/'01_project'/'FW6598.blend'
bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
s=bpy.context.scene;O=s.objects
s.frame_set(540);bpy.context.view_layer.update()
root0=O['Cabin 00'];shaft=O['Hanger 00'];pivot=shaft.matrix_world.translation.copy()
def descendants(o):return [o]+list(o.children_recursive)
def geom(oo):return [o for o in oo if o.type=='MESH']
def profile(o):
    # Vertices measured in the shared Y axis and the radius orthogonal to it.
    vs=[o.matrix_world@v.co-pivot for v in o.data.vertices]
    r=[math.hypot(v.x,v.z) for v in vs];y=[v.y for v in vs]
    return dict(name=o.name,axis_min_m=min(y),axis_max_m=max(y),radius_min_m=min(r),radius_max_m=max(r),origin_xyz_m=list(o.matrix_world.translation))
bosses=[o for o in O if o.name.startswith('Pin frame 00')]
rings=[o for o in root0.children if o.name.startswith('Sleeve ferrule')]
locks=[O['Lock 00 -1'],O['Lock 00 1']]
lockparts=[o for o in geom(descendants(locks[0])+descendants(locks[1]))]
pins=[shaft,O['Suspension 00'],*rings,*bosses,*lockparts]
keep=set(geom(descendants(root0))+pins)
assert len(bosses)==len(rings)==2
assert abs(profile(shaft)['radius_max_m']-.044)<.000001
for o in [O['Suspension 00']]+rings+bosses:
    assert abs(profile(o)['radius_min_m']-.044)<.000002,(o.name,profile(o)['radius_min_m'])
def edit(o):
    o.animation_data_clear();o.hide_render=True
for o in O:
    if o.type in {'MESH','CURVE'} and o.name!='Infinity cove' and o not in keep:edit(o)
# Remove surface reflections from distant geometry only. All retained joint meshes are untouched.
cam=s.camera;cam.animation_data_clear();cam.constraints.clear()
cam.data.type='ORTHO';cam.data.ortho_scale=1.61
cam.location=pivot+V((3.4,-1.37,1.46))
target=pivot+V((0,0,-.086));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
s.cycles.samples=4 if '--draft' in args else 16
s.render.resolution_percentage=40 if '--draft' in args else 100
s.render.image_settings.color_depth='8' if '--draft' in args else '16'
s.render.image_settings.file_format='PNG'
s.render.filepath=str(out/'hanger_F0540.png')
info=dict(frame=540,main_sha256=hashlib.sha256(file.read_bytes()).hexdigest(),pivot_xyz=list(pivot),optics='Orthographic camera offset only. Nearby trusses and adjacent cars hidden to reveal seated joint. No scale or position changes to retained geometry.',shown=sorted(o.name for o in keep),measured_profiles=[profile(o) for o in pins])
(out/'joint_detail.json').write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
bpy.ops.render.render(write_still=True)
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
from verify_png import inspect
inspect(out/'hanger_F0540.png',(768,432) if '--draft' in args else (1920,1080),8 if '--draft' in args else 16,True)
print('JOINT DETAIL OK',len(keep),len(pins),flush=True)
