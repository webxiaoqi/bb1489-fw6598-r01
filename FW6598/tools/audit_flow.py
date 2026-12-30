"""Evaluate a saved Mantaflow flow study with factory preferences, running no packed code.
blender -b --factory-startup --disable-autoexec --python-exit-code 2 -P tools/audit_flow.py -- ROOT NEW_OUT [--control] [--baseline PATH_TO_CONTROL_CSV]
"""
from pathlib import Path
import bpy,numpy as np,csv,json,sys,hashlib,math,os,time
a=sys.argv[sys.argv.index('--')+1:];root=Path(a[0]).resolve();out=Path(a[1]).resolve()
out.mkdir(exist_ok=True,parents=True);control='--control' in a
f=root/'01_project'/('FLOW_control.blend' if control else 'FW6598_flow.blend')
if '--file' in a:
    fn=a[a.index('--file')+1];assert Path(fn).name==fn and fn.endswith('.blend')
    f=root/'01_project'/fn
def table(name,head,rows):
    with (out/name).open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp);w.writerow(head);w.writerows(rows)
def dump(name,x): (out/name).write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
s=bpy.context.scene;obs=s.objects
assert not bpy.data.libraries and not any(t.use_module for t in bpy.data.texts)
assert not [i.name for i in bpy.data.images if i.source=='FILE' and not i.packed_file and not Path(bpy.path.abspath(i.filepath)).exists()]
assert not [o.name for o in obs if o.type=='FONT']
assert not [p for p in bpy.utils.blend_paths(absolute=True,packed=False) if p and not Path(p).exists()]
assert (s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage,s.render.fps,s.render.fps_base)==(1920,1080,100,24,1)
assert s.render.image_settings.color_depth=='16' and s.render.image_settings.file_format=='PNG'
assert s.camera.animation_data and len([o for o in obs if o.type=='CAMERA'])==1
domains=[];flows=[];eff=[]
for o in obs:
    for m in o.modifiers:
        if m.type!='FLUID':continue
        if m.fluid_type=='DOMAIN':domains.append((o,m))
        if m.fluid_type=='FLOW':flows.append((o,m.flow_settings))
        if m.fluid_type=='EFFECTOR':eff.append((o,m.effector_settings))
assert len(domains)==1 and len(flows)==1 and len(eff)==(0 if control else 1)
domain,md=domains[0];ds=md.domain_settings;src,flow=flows[0]
folder=Path(bpy.path.abspath(ds.cache_directory)).resolve()
assert ds.cache_directory.startswith('//') and folder==(root/'03_cache'/'air').resolve()
assert ds.has_cache_baked_data and ds.cache_type=='MODULAR' and ds.cache_data_format=='OPENVDB' and ds.domain_type=='GAS'
assert flow.flow_type=='SMOKE' and flow.flow_behavior=='INFLOW' and flow.use_initial_velocity
assert flow.velocity_coord.x>0 and not ds.use_noise
assert s.frame_start==ds.cache_frame_start==1 and s.frame_end==ds.cache_frame_end
wind=obs['Longitudinal assist • +X'];assert wind.field.type=='WIND'
N=s.frame_end
vdb=sorted(folder.rglob('*.vdb'));uni=sorted(folder.rglob('*.uni'))
assert len(vdb)==len(uni)==N
for ix,(p,q) in enumerate(zip(vdb,uni),1):
    assert p.name=='fluid_data_%04d.vdb'%ix and q.name=='config_%04d.uni'%ix and p.stat().st_size>4096 and q.stat().st_size>12
params=[]
def add(k,label,val,unit=''):
    if not isinstance(val,(str,bool,int,float)):
        try:val=', '.join(str(v)for v in val)
        except TypeError:val=str(val)
    params.append([k,label,val,unit])
def gather(section,ob,props):
    for name in props.split():add(section,name,getattr(ob,name))
add('scene','Blender',bpy.app.version_string)
add('scene','units','1 BU = 1 m, illustrative passive tracer only')
add('scene','rate',s.render.fps,'fps');add('scene','gravity_enabled',s.use_gravity)
add('scene','frame_range',[s.frame_start,s.frame_end])
add('scene','purpose','Air around a held cabin. No force, liquid, heat, pressure or certification results.')
add('domain','dimensions',list(domain.dimensions),'m');add('domain','center',list(domain.location),'m');add('domain','dx',max(domain.dimensions)/ds.resolution_max,'m')
add('domain','path',ds.cache_directory.replace(chr(92),'/'))
gather('domain',ds,'domain_type resolution_max cache_type cache_frame_start cache_frame_end cache_data_format cache_resumable openvdb_cache_compress_type use_noise use_adaptive_domain use_adaptive_timesteps time_scale timesteps_min timesteps_max cfl_condition alpha beta vorticity use_dissolve_smoke dissolve_speed use_collision_border_left use_collision_border_right use_collision_border_bottom use_collision_border_top use_collision_border_front use_collision_border_back use_guide')
gather('effector_weights',ds.effector_weights,'all gravity wind')
add('inlet','five_slot_heights',[.48,.78,1.08,1.38,1.68],'m');add('inlet','location',src.location,'m')
add('inlet','velocity_coord',flow.velocity_coord,'m/s')
gather('inlet',flow,'flow_type flow_behavior flow_source density temperature surface_distance use_initial_velocity subframes')
gather('wind',wind.field,'type strength flow noise')
for o,e in eff:
    add('obstacle','name',o.name);add('obstacle','location',o.location,'m');add('obstacle','dimensions',o.dimensions,'m')
    gather('obstacle',e,'effector_type surface_distance subframes velocity_factor use_effector')
    assert e.use_effector and e.effector_type=='COLLISION'
add('render','how_to_read','Thermal tint is an X-position color key. Optical fade over last 0.52 m of the outlet. No field values are edited.')
table('flow_parameters.csv',['section','parameter','value','unit'],params)
rows=[];begin=time.perf_counter();axes=None
for frame in range(1,N+1):
    s.frame_set(frame)
    dg=bpy.context.evaluated_depsgraph_get()
    ed=domain.evaluated_get(dg).modifiers[md.name].domain_settings
    nx,ny,nz=tuple(ed.domain_resolution)
    assert nx==ds.resolution_max and ny>0 and nz>0,(frame,nx,ny,nz)
    dens=np.asarray(ed.density_grid,dtype=np.float32).reshape((nz,ny,nx))
    assert np.isfinite(dens).all()
    if axes is None:
        xx,yy,zz=axes=[((np.arange(n)+.5)/n-.5)*domain.dimensions[i]+domain.location[i] for i,n in enumerate([nx,ny,nz])]
        # Central prism is strictly inside the sealed cabin in the collision study.
        core=(np.abs(xx[None,None,:])<.265)&(np.abs(yy[None,:,None])<.183)&(np.abs(zz[:,None,None]-1.09)<.28)
        rear=(xx[None,None,:]>.47)&(xx[None,None,:]<1.40)&(np.abs(yy[None,:,None])<.25)&(np.abs(zz[:,None,None]-1.09)<.30)
        assert int(core.sum())>40
    avg=lambda ar:float(ar.sum(dtype=np.float64))
    rows.append((frame,float(dens.max()),int((dens>1e-5).sum()),avg(dens),avg(dens[:,:,xx<-.55]),avg(dens[core]),avg(dens[:,:,xx>.55]),avg(dens[rear]),hashlib.sha256(dens.tobytes()).hexdigest(),vdb[frame-1].stat().st_size))
    if frame%24==0:print('GAS READ',frame,nx,ny,nz,rows[-1][2],rows[-1][5],rows[-1][6],flush=True)
assert len(set(row[-2]for row in rows))>N*.85
assert max(r[6] for r in rows)>10
table('flow_fields.csv',['frame','max_density','cells_over_1e-5','density_sum','inlet_sum','inside_cabin_sum','downstream_sum','wake_core_sum','density_f32_sha256','vdb_bytes'],rows)
summary=dict(project_sha256=hashlib.sha256(f.read_bytes()).hexdigest(),main_sha256=s['base_file_sha256'],simulation='Mantaflow GAS, fixed cabin geometry, one-way open flow',range=[1,N],frames_read=len(rows),resolution=[nx,ny,nz],vdb=len(vdb),uni=len(uni),fps=s.render.fps,blender=bpy.app.version_string,domain=ds.domain_type,cache=ds.cache_directory.replace(chr(92),'/'),baked=bool(ds.has_cache_baked_data),obstacles=len(eff),external_libraries=len(bpy.data.libraries),missing_paths=0,camera_animation=True,first_nonzero=next((i[0] for i in rows if i[2]>0),None),first_downstream=next((i[0]for i in rows if i[6]>1),None),peak_density=max(i[1]for i in rows),max_occupied_cells=max(i[2]for i in rows),unique_fields=len(set(i[-2]for i in rows)),peak_core_density_sum=max(i[5]for i in rows),note='Sums are diagnostics in grid units only. The field is not a force measurement. The boundary hull excludes small hanger hardware and the optical bench.')
if '--baseline' in a:
    with Path(a[a.index('--baseline')+1]).open(encoding='utf-8-sig',newline='') as fd:ref=list(csv.DictReader(fd))
    assert len(ref)==len(rows)
    cmp=[]
    for x,y in zip(rows,ref):
        assert int(y['frame'])==x[0]
        cmp.append((x[0],x[5],float(y['inside_cabin_sum']),x[7],float(y['wake_core_sum']),x[8]==y['density_f32_sha256']))
    table('flow_control.csv',['frame','body_inside','open_inside','body_wake','open_wake','identical_density_field'],cmp)
    tail=cmp[N//2:]
    core0=sum(r[2] for r in tail);core1=sum(r[1]for r in tail)
    assert core0>20 and core1<.1*core0 and not any(r[5] for r in tail),(core0,core1)
    summary['control']=dict(changed='Collision modifier omitted, identical settings and inlet',frames=[tail[0][0],tail[-1][0]],reference_inside_sum=core0,collision_inside_sum=core1,distinct_density_frames=sum(not r[5] for r in cmp))
dump('flow_check.json',summary)
print('FLOW PASS',N,'fields',nx,ny,nz,summary['first_downstream'],summary.get('control'),flush=True)
