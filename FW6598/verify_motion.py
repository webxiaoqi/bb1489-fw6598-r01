"""Deterministic checks for the 6598 miniature. Blender 5.3.1 with scripts disabled.
python verify_motion.py 6598  (Blender 5.3.1 on PATH, BLENDER_EXE, or bpy 5.3.1)
or blender -b --factory-startup --disable-autoexec --python-exit-code 2 -P verify_motion.py -- 6598
The default output is a sibling folder named FW6598_motion_check. Use --out NEW_DIR to keep an existing audit.
"""
from pathlib import Path
import sys,math,hashlib,os,csv,json,shutil,tempfile,itertools
try:
    import bpy
except ImportError:
    # Prefer a local Blender executable. No pip packages or network access required.
    import subprocess
    supplied=os.environ.get('BLENDER_EXE')
    target=supplied or shutil.which('blender')
    if not target and os.name=='nt':
        cand=sorted((Path(os.environ.get('ProgramFiles',''))/'Blender Foundation').glob('Blender 5.3*/blender.exe'))
        target=cand[-1] if cand else None
    if not target:raise SystemExit('Set BLENDER_EXE to Blender 5.3.1, or use the Blender command in README.md')
    raise SystemExit(subprocess.call([str(target),'-b','--factory-startup','--disable-autoexec','--python-exit-code','2','-P',str(Path(__file__).resolve()),'--',*sys.argv[1:]]))
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parent
dest=Path(sys.argv[sys.argv.index('--out')+1]).resolve() if '--out' in sys.argv else root.parent/(root.name+'_motion_check')
dest.mkdir(parents=True,exist_ok=True)
def j(n,p): (dest/n).write_text(json.dumps(p,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
def tab(n,h,rows):
    with (dest/n).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(h);w.writerows(rows)
def check(x,msg):
    if not x: raise ValueError(msg)
def radii(o):
    w=[math.hypot(q.co.x,q.co.y) for q in o.data.vertices]
    return (min(w),max(w))
def half(o):return max(abs(q.co.z) for q in o.data.vertices)
def loc(k):return obs[k].matrix_world.translation
def up(k):return (obs[k].matrix_world.to_3x3()@V((0,0,1))).normalized()
def geom(g):return [o for o in [g]+list(g.children_recursive) if o.type=='MESH']
def corners(o):return [o.matrix_world@V(x) for x in o.bound_box]
src=root/'01_project/FW6598.blend'
check('6598' in sys.argv,'Pass order number 6598')
digest=hashlib.sha256(src.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory()as td:
    f=Path(td)/'isolated_assembly.blend';shutil.copyfile(src,f)
    bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    s=bpy.context.scene;obs=s.objects
    miss=[p for p in bpy.utils.blend_paths(absolute=True,packed=False) if p and not Path(p).exists()]
    check(not miss and not len(bpy.data.libraries),'missing links or library dependencies')
    check(not any(t.use_module for t in bpy.data.texts),'automatic script')
    check(not any(o.type=='FONT' for o in obs),'font objects')
    check((s.render.fps,s.render.fps_base,s.frame_start,s.frame_end,s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage)==(24,1,1,672,1920,1080,100),'timeline/output')
    check(s.render.image_settings.color_depth=='16' and s.render.image_settings.file_format=='PNG','image format')
    check(len([o for o in obs if o.type=='CAMERA'])==1 and s.camera.animation_data,'camera count')
    check(s.rigidbody_world and s.rigidbody_world.point_cache.is_baked,'missing Bullet cache')
    check(s.rigidbody_world.point_cache.frame_start==1 and s.rigidbody_world.point_cache.frame_end==672,'short cache')
    pairs=[('Axle','Hub front',205),('Axle','Hub back',205)]+[('Hanger %02d'%i,'Suspension %02d'%i,540)for i in range(12)]
    journals=[]
    for a,b,f in pairs:
        rs=radii(obs[a])[1];rb=radii(obs[b])[0];check(abs(rs-rb)<1e-5,(a,b,'bore/shaft mismatch'))
        if f==540:check(abs(rs-.044)<1e-5,(a,'hanger specification'))
        journals.append((a,b,f,half(obs[a]),half(obs[b]),rs,rb))
    members=[geom(obs['Cabin %02d'%i]) for i in range(12)]
    toe=[next(x for x in g if x.name.startswith('Toe guard')) for g in members]
    podium=max(max(k.z for k in corners(o)) for o in bpy.data.collections['01   |   Boarding platform'].objects if 'Deck' in o.name or 'Tread' in o.name or o.name.startswith('Gate'))
    xyz0=V((0,0,1));campos=[];contact=[];cabcheck=[];seats=[];first=[];arriving=[o for o in obs if 'arrival_frame' in o];vis=[];enc=[]
    cameras=set();problems=[];minbase=10;nearest=10;vertices=0
    for f in range(1,673):
        s.frame_set(f);cameras.add(s.camera.name)
        cp=s.camera.matrix_world.translation
        campos.append([f,*cp,*loc('Gaze • SH01'),math.degrees(obs['Wheel'].matrix_world.to_euler().y)])
        if f>1 and (cp-V(campos[-2][1:4])).length>1.31:problems.append(['camera jump',f])
        check(abs((loc('Wheel')-loc('Axle')).cross(up('Axle')).length)<.00001,(f,'drive axis'))
        for o in arriving:
            if f==o['arrival_frame']:
                err=((o.matrix_world.translation if o.rigid_body else o.location)-V(o['seat'])).length
                seats.append([o.name,f,err])
                check(err<.00001,(f,o.name,'placement'))
            if f==o['start_frame'] and f!=1:
                pts=[world_to_camera_view(s,s.camera,k)for item in geom(o) for k in corners(item)]
                if pts:
                    a,b=min(k.x for k in pts),max(k.x for k in pts);c,d=min(k.y for k in pts),max(k.y for k in pts)
                    if a<1 and b>0 and c<1 and d>0:
                        first.append([f,o.name,round(a,3),round(b,3),round(c,3),round(d,3)])
        for a,b,start,ha,hb,rs,rb in journals:
            if f<start:continue
            axis=up(a);offset=loc(b)-loc(a);x=offset.dot(axis)
            radial=offset.cross(axis).length;alignment=axis.cross(up(b)).length;overlap=min(ha,x+hb)-max(-ha,x-hb)
            check(radial<1e-5 and alignment<1e-5 and overlap>0,(f,a,b,radial,alignment,overlap))
            contact.append([f,a,b,radial,alignment,rs,rb,rb-rs,overlap])
        act=[]
        for i in range(12):
            cn='Cabin %02d'%i
            if f<obs[cn]['start_frame']:continue
            cen=loc(cn);act.append((i,cen))
            ue=(up(cn)-xyz0).length;check(ue<1e-5,(i,f,ue))
            if f>=540:
                rr=(cen-loc('Wheel')).length
                check(abs(rr-3.06)<1e-5,(i,f,rr))
                clearance=min(k.z for k in corners(toe[i]))-podium
                check(clearance>0,(i,f,'deck overlap'))
                minbase=min(minbase,min(k.z for k in corners(toe[i]))-.300)
                cabcheck.append([f,i,rr,ue,clearance])
        for (i,a),(j2,b)in itertools.combinations(act,2):
            h=abs(a.z-b.z);w=abs(a.x-b.x)
            if h<1.12 and w<.833:enc.append([f,i,j2,round(h,4),round(w,4)])
            if f>=540:nearest=min(nearest,(a-b).length)
        if f>=540:
            pts=[world_to_camera_view(s,s.camera,p) for p in [V((x,y,z))for x in (-2.97,2.97)for y in (-1.52,1.52) for z in (0,.30)]+[V((3.21*math.sin(j*math.pi/24),y,4.561+3.21*math.cos(j*math.pi/24)))for y in (-.6,.6) for j in range(48)]]
            vis.append([f,min(k.x for k in pts),1-max(k.x for k in pts),min(k.y for k in pts),1-max(k.y for k in pts)])
    check(len(contact)==2532 and len(cabcheck)==1596 and len(seats)==len(arriving),'audit length')
    check(len(cameras)==1 and abs(campos[-1][-1]-60)<.001 and abs(campos[553][-1])<.001,'rotation range')
    tab('contact.csv',['frame','shaft','housing','radial_offset','axis_cross_norm','outer_radius','inner_radius','radial_gap','axial_overlap'],contact)
    tab('clearance.csv',['frame','cabin','pivot_radius','upright_error','min_z_above_deck_trim'],cabcheck)
    tab('camera.csv',['frame','camera_x','camera_y','camera_z','aim_x','aim_y','aim_z','rotation_deg'],campos)
    tab('seated.csv',['item','seated','error'],seats)
    tab('framing.csv',['frame','left','right','bottom','top'],vis)
    j('arrivals_in_view.json',first);j('envelope_alerts.json',enc)
    summary=dict(blender=bpy.app.version_string,main_sha256=digest,frames=len(campos),animated_arrivals=len(arriving),checked_placements=len(seats),camera_count=len(cameras),rotation_deg=campos[-1][-1],mesh_count=len([o for o in obs if o.type=='MESH']),shaft_contact_checks=len(contact),max_offset=max(c[3]for c in contact),max_axis_misalignment=max(c[4]for c in contact),max_gap=max(abs(c[7])for c in contact),min_overlap=min(c[-1]for c in contact),cabin_checks=len(cabcheck),level_error=max(c[3]for c in cabcheck),deck_trim_z=podium,minimum_above_base=minbase,minimum_above_trim=min(c[-1]for c in cabcheck),closest_pivots=nearest,assembly_envelope_candidates=len(enc),arrivals_visible_at_first_key=len(first),camera_jump_alerts=problems,full_view_min_margins=[min(q[k]for q in vis)for k in range(1,5)],isolated_copy=True,missing_paths=len(miss),scope='Integer frame cylindrical mating surfaces, landing heights, upright and camera bounds. Envelope flags are candidates only. Not a general engineering certification.')
    j('motion.json',summary)
    check(not enc and not first and not problems,'Review camera, arrival and approach flags')
    check(summary['max_gap']<1.e-5 and min(summary['full_view_min_margins'])>0,'contact or framing checks')
    print('MOTION',json.dumps(summary,ensure_ascii=False),flush=True)
