"""Run via Blender 5.3.1. Read the stored 672-frame Bullet cache, then optionally test
a no-gravity control and a fresh bake entirely in memory. Never saves the original scene.
Usage: blender -b --factory-startup --disable-autoexec --python-exit-code 2 -P tools/audit_rigid.py -- . NEW_OUTPUT [--no-control]
"""
import bpy,sys,json,csv,math,hashlib,os
from pathlib import Path
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:];root=Path(argv[0]).resolve();dest=Path(argv[1]).resolve()
dest.mkdir(parents=True,exist_ok=True)
src=root/'01_project/FW6598.blend';sha=lambda:hashlib.sha256(src.read_bytes()).hexdigest()
if '--file' in argv:
    fn=argv[argv.index('--file')+1];assert Path(fn).name==fn and fn.endswith('.blend')
    src=root/'01_project'/fn
before=sha()
bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
s=bpy.context.scene;O=s.objects
rw=s.rigidbody_world;pc=rw.point_cache
assert pc.is_baked and not pc.use_disk_cache and [pc.frame_start,pc.frame_end]==[1,672]
assert s.use_gravity and abs(s.gravity.z+9.81)<.0001
active=sorted([o for o in O if o.rigid_body and o.rigid_body.type=='ACTIVE'],key=lambda o:o['release_frame'])
passive=[o for o in O if o.rigid_body and o.rigid_body.type=='PASSIVE']
guides=[o for o in O if o.rigid_body_constraint]
assert len(active)==4 and len(guides)==4 and len(passive)==1 and passive[0].name=='Boarding platform'
assert [o['release_frame'] for o in active]==[2,8,14,20]
def csvout(name,header,rows):
    with (dest/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(header);w.writerows(rows)
def put(name,o):(dest/name).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def dims(o):return [float(i) for i in o.dimensions]
params=[]
for o in active+passive:
    r=o.rigid_body
    params.append([o.name,r.type,r.collision_shape,r.mesh_source,r.mass if r.type=='ACTIVE' else 'N/A',r.friction,r.restitution,r.linear_damping if r.type=='ACTIVE' else 'N/A',r.angular_damping if r.type=='ACTIVE' else 'N/A',r.use_margin,r.collision_margin,*dims(o),o.get('release_frame',''),o.get('arrival_frame',''),o.get('drop_height_m','')])
    assert r.collision_shape=='BOX'
csvout('rigid_parameters.csv',['part','type','collision_shape','mesh_source','mass_kg','friction','restitution','linear_damping','angular_damping','custom_margin','margin_m','width_m','depth_m','height_m','release_frame','seating_by_frame','nominal_drop_m'],params)
gs=[]
for o in guides:
    c=o.rigid_body_constraint
    axis=o.matrix_world.to_3x3()@Vector((1,0,0))
    assert c.type=='SLIDER' and c.object1==passive[0] and c.object2 in active and not c.disable_collisions and abs(abs(axis.z)-1)<1.e-5
    assert c.enabled and not c.use_limit_lin_x and not c.use_breaking
    gs.append([o.name,c.type,c.object1.name,c.object2.name,*axis,c.use_limit_lin_x,c.enabled,c.disable_collisions,c.use_breaking,c.use_override_solver_iterations,c.solver_iterations])
csvout('guide_parameters.csv',['guide','type','body_1','body_2','axis_x','axis_y','axis_z','limit_travel','enabled','disable_contact','breaking','override_solver','solver_iterations'],gs)
cfg=dict(version=bpy.app.version_string,scene=s.name,sha256=before,units='1 BU = 1 m',fps=s.render.fps,gravity=list(s.gravity),world_substeps_per_frame=rw.substeps_per_frame,world_solver_iterations=rw.solver_iterations,time_scale=rw.time_scale,split_impulse=rw.use_split_impulse,embedded=not pc.use_disk_cache,baked=bool(pc.is_baked),cache=[pc.frame_start,pc.frame_end],cached_bodies=len(active),static_bodies=len(passive),sliders=len(guides),scope='Guided, gravity-driven seating on the platform. Box hulls use the visible bearing planes. No threads, torque, fastener strength or passenger safety predictions.')
def bottom(o):return min((o.matrix_world @ Vector(v)).z for v in o.bound_box)
s.frame_set(1);plate=max((passive[0].matrix_world @ Vector(v)).z for v in passive[0].bound_box)
assert abs(plate-.300)<1e-6
results=[];peaks=[0]*4;starts={};settles={};err=[];roll=[]
for f in range(1,673):
    s.frame_set(f)
    for k,o in enumerate(active):
        xyz=o.matrix_world.translation;loc=o['seat'];fr=o['release_frame']
        tilt=(o.matrix_world.to_3x3() @ Vector((0,0,1))-Vector((0,0,1))).length
        dr=math.hypot(xyz.x-loc[0],xyz.y-loc[1])
        gap=bottom(o)-plate
        animated=o.rigid_body.kinematic
        assert animated==(f<fr),(o.name,f,animated)
        results.append((f,o.name,animated,xyz.x,xyz.y,xyz.z,dr,tilt,gap))
        if 0<fr-f:assert abs(gap-o['drop_height_m'])<2e-5
        if f==fr:starts[o.name]=xyz.z
        if f>=o['arrival_frame']:err.append(abs(gap))
        if abs(gap)>1.e-5:settles[o.name]=f+1
        if f>=fr:peaks[k]=min(gap,peaks[k])
        roll.append(tilt)
csvout('rigid_motion.csv',['frame','part','animated_hold','origin_x_m','origin_y_m','origin_z_m','radial_drift_m','vertical_unit_error','bottom_gap_m'],results)
assert len(results)==2688 and max(err)<1.e-5 and max(roll)<1.e-4,(max(err),max(roll))
assert max(row[6] for row in results)<1e-5
cfg.update(rows=len(results),seated_within_10um_from=settles,plane_z=plate,max_abs_final_gap_m=max(err),minimum_sampled_contact_gap_by_shoe_m=peaks,maximum_lateral_drift_m=max(q[6] for q in results),maximum_vertical_error=max(roll))
print('CACHED RIGID OK',settles,max(err),peaks,flush=True)
if '--no-control' not in argv:
    def clear():
        s.frame_set(1)
        if pc.is_baked:
            with bpy.context.temp_override(point_cache=pc):assert 'FINISHED' in bpy.ops.ptcache.free_bake()
        assert not pc.is_baked
        s.frame_set(1)
    def bake(end):
        pc.frame_end=end;s.frame_set(1)
        with bpy.context.temp_override(point_cache=pc):assert 'FINISHED' in bpy.ops.ptcache.bake(bake=True)
        assert pc.is_baked
    clear();s.use_gravity=False;bake(50)
    ng=[]
    for f in range(1,51):
        s.frame_set(f)
        for k,o in enumerate(active):
            z=o.matrix_world.translation.z
            ng.append((f,o.name,results[4*(f-1)+k][5],z,z-results[4*(f-1)+k][5]))
    assert min(x[4] for x in ng if x[0]>=42)>2.33
    csvout('gravity_control.csv',['frame','part','cached_z_m','gravity_off_z_m','difference_m'],ng)
    clear();s.use_gravity=True;bake(672)
    errors=[]
    for f in range(1,673):
        s.frame_set(f)
        for k,o in enumerate(active):
            q=results[4*(f-1)+k];xyz=o.matrix_world.translation
            errors.append([f,o.name,*(abs(xyz[i]-q[3+i]) for i in range(3))])
    maxdiff=max(max(row[2:])for row in errors)
    csvout('rigid_rebake.csv',['frame','part','abs_x_error_m','abs_y_error_m','abs_z_error_m'],errors)
    assert maxdiff<.0001,maxdiff
    cfg['control']=dict(intervention='gravity off, identical parts and slides',frames=[1,50],readings=len(ng),min_final_delta_m=min(x[4]for x in ng if x[0]>=42),rebake_readings=len(errors),rebake_peak_coordinate_error_m=maxdiff)
    print('RIGID CONTROL OK',cfg['control'],flush=True)
assert sha()==before
put('rigid_check.json',cfg)
print('BULLET PASS',len(results),flush=True)
