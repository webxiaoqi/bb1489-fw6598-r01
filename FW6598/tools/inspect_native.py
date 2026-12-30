"""Read every scene with factory preferences. Extract native constraints and inventory.
blender -b --factory-startup --disable-autoexec --python-exit-code 2 -P tools/inspect_native.py -- ROOT NEW_OUTPUT
Use --main or --flow to inspect one scene. Does not write to the .blend files.
"""
from pathlib import Path
import bpy,sys,hashlib,json,csv,collections,math,os
from mathutils import Vector as V
a=sys.argv[sys.argv.index('--')+1:];root=Path(a[0]).resolve();out=Path(a[1]).resolve()
out.mkdir(exist_ok=True,parents=True)
def save(name,data): (out/name).write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
def rows(name,header,rr):
    with (out/name).open('w',newline='',encoding='utf-8-sig') as fp:
        w=csv.writer(fp);w.writerow(header);w.writerows(rr)
def curves(o):
    if o.animation_data and o.animation_data.action:
        for layer in o.animation_data.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:yield from bag.fcurves
def keydata(o):
    return [(fc.data_path,fc.array_index,len(fc.keyframe_points)) for fc in curves(o)]
def axes(o):return tuple((o.matrix_world.to_3x3() @ V(v)).normalized()[:] for v in ((1,0,0),(0,1,0),(0,0,1)))
def inventory(tag):
    flow=tag=='FLOW'
    path='01_project/'+('FW6598_flow.blend' if flow else 'FW6598.blend')
    p=root/path;digest=hashlib.sha256(p.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    d=bpy.data;s=bpy.context.scene;O=s.objects;s.frame_set(73 if flow else 554)
    frames=96 if flow else 672
    assert (s.frame_start,s.frame_end,s.render.fps,float(s.render.fps_base))==(1,frames,24,1)
    assert s.unit_settings.system=='METRIC' and s.unit_settings.scale_length==1
    assert (s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage)==(1920,1080,100)
    assert s.render.image_settings.color_depth=='16' and s.render.image_settings.file_format=='PNG' and s.render.image_settings.color_mode=='RGB'
    assert s.render.filepath.replace(chr(92),'/')=='//../04_render/'+tag+'/FW_',s.render.filepath
    assert s.camera and s.camera.animation_data and len(d.cameras)==1
    assert not any(i.use_module for i in d.texts)
    paths=[q for q in bpy.utils.blend_paths(absolute=False,packed=False) if q]
    for q in paths:
        assert q.startswith('//') and Path(bpy.path.abspath(q)).exists(),q
    assert not d.libraries
    orphans={x:len([q for q in getattr(d,x) if q.users==0]) for x in ('meshes','materials','actions','armatures','objects','cameras','lights','curves','collections','node_groups','texts')}
    assert sum(orphans.values())==0,orphans
    assert all(o.type!='FONT' for o in O)
    ext_fonts=[font.name for font in d.fonts if not font.is_builtin and not font.packed_file]
    assert not ext_fonts
    assert not [i.name for i in d.images if i.source=='FILE' and not i.packed_file]
    assert not [o.name for o in O if o.animation_data and any(not drv.is_valid for drv in o.animation_data.drivers)]
    badmesh=[];invalid=[];info=[];ctrl=[];materials=[];numkeys=0;numcons=0
    for me in d.meshes:
        if me.validate(verbose=False,clean_customdata=False):badmesh.append(me.name)
    for o in sorted(O,key=lambda x:x.name):
        if o.type=='MESH':assert len(o.data.vertices)>0 and len(o.data.polygons)>0,o.name
        if o.type=='MESH' and not o.hide_render and not o.material_slots:invalid.append(o.name)
        kk=keydata(o);numkeys+=sum(x[-1] for x in kk);numcons+=len(o.constraints)
        for c in o.constraints:
            assert c.is_valid and not c.mute,(o.name,c.name)
            ctrl.append([o.name,c.name,c.type,getattr(c.target,'name',''),getattr(c,'subtarget',''),getattr(c,'owner_space',''),getattr(c,'target_space',''),getattr(c,'use_y',''),getattr(c,'invert_y','')])
        info.append([o.name,o.type,getattr(o.parent,'name',''),' | '.join(co.name for co in o.users_collection),getattr(o.data,'name',''),' | '.join(m.material.name for m in o.material_slots if m.material),o.get('generated_mesh',''),o.get('start_frame',''),o.get('arrival_frame',''),len(kk),sum(t[2] for t in kk),getattr(o.rigid_body,'type',''),len(o.constraints),','.join(m.type for m in o.modifiers)])
    assert not badmesh,badmesh[:12]
    assert not invalid,invalid[:20]
    for m in d.materials:
        if m.name in ('Dots Stroke','Material.001') and not m.use_nodes:continue
        nodes=list(m.node_tree.nodes) if m.node_tree else []
        materials.append([m.name,m.users,len(nodes),','.join(sorted(set(n.type for n in nodes))),sum(n.type=='TEX_IMAGE' for n in nodes)])
    rows(tag+'_objects.csv',['object','type','parent','collection','data','materials','generated_asset','start','seated_by','animation_channels','keyframes','body','constraints','modifiers'],info)
    rows(tag+'_materials.csv',['material','users','nodes','node_types','image_nodes'],materials)
    rows(tag+'_constraints.csv',['part','constraint','type','target','bone','owner_space','target_space','Y','invert_Y'],ctrl)
    conf=dict(tag=tag,source=path,sha256=digest,version=bpy.app.version_string,scene=s.name,frames=[1,frames],seconds=frames/24,frame_rate=s.render.fps,unit=s.unit_settings.system,unit_scale=s.unit_settings.scale_length,camera=s.camera.name,camera_keys=keydata(s.camera),resolution=[s.render.resolution_x,s.render.resolution_y],size_percent=s.render.resolution_percentage,engine=s.render.engine,device=s.cycles.device,samples=s.cycles.samples,max_bounces=s.cycles.max_bounces,adaptive_threshold=s.cycles.adaptive_threshold,minimum_samples=s.cycles.adaptive_min_samples,denoiser=s.cycles.denoiser,prefilter=s.cycles.denoising_prefilter,render_path=s.render.filepath.replace(chr(92),'/'),format=s.render.image_settings.file_format,channels=s.render.image_settings.color_mode,depth=int(s.render.image_settings.color_depth),display=s.display_settings.display_device,view=s.view_settings.view_transform,look=s.view_settings.look,exposure=s.view_settings.exposure,gamma=s.view_settings.gamma,object_count=len(O),mesh_instances=sum(o.type=='MESH' for o in O),geometry_blocks=len(d.meshes),armature_count=len(d.armatures),keyframes=numkeys,constraints=numcons,materials=len(materials),stored_paths=paths,libraries=len(d.libraries),external_fonts=ext_fonts,orphan_counts=orphans,mesh_validation_repairs=badmesh,missing_materials=invalid,required_addons=[],auto_execution_required=False)
    if not flow:
        assert s.rigidbody_world and s.rigidbody_world.point_cache.is_baked and len(d.armatures)==1
        assert len([c for c in ctrl if c[2]=='COPY_ROTATION'])==13
        assert len([o for o in O if o.get('generated_mesh')])==32
        for o in O:
            rel=o.get('generated_mesh')
            if rel:assert (root/rel).is_file()
        conf['sculta_instances_by_asset']=dict(collections.Counter(o.get('generated_mesh')for o in O if o.get('generated_mesh')))
        conf['rigid_cache']=[1,672]
        conf['pilot']='RIG • Turntable / DRIVE / rotation_euler[1]'
        # Probe a controlled 11-degree offset after the assembled pose. Never save it.
        s.frame_set(610);arm=O['RIG • Turntable'];bone=arm.pose.bones['DRIVE']
        before=[O['Cabin %02d'%i].matrix_world.copy()for i in range(12)]
        drive=bone.rotation_euler.y;w0=O['Wheel'].matrix_world.to_euler().y
        for fc in curves(arm):
            if fc.data_path.endswith('rotation_euler') and fc.array_index==1:fc.mute=True
        bone.rotation_euler.y=drive+math.radians(11);bpy.context.view_layer.update()
        w1=O['Wheel'].matrix_world.to_euler().y
        assert abs((w1-w0)-math.radians(11))<1e-5,(w1,w0)
        probe=[]
        for i,mat in enumerate(before):
            o=O['Cabin %02d'%i];p0=mat.translation-O['Wheel'].matrix_world.translation;p1=o.matrix_world.translation-O['Wheel'].matrix_world.translation
            y=(o.matrix_world.to_3x3()@V((0,0,1))-V((0,0,1))).length
            inc=math.degrees(p0.angle(p1))
            assert y<1e-5 and abs(inc-11)<.001,(i,y,inc)
            probe.append([o.name,610,math.degrees(drive),math.degrees(w1-w0),inc,y])
        rows('drive_probe.csv',['cabin','frame','original_deg','wheel_delta_deg','pivot_delta_deg','world_up_error'],probe)
        conf['probe']={'requested_deg':11,'wheel_delta_deg':math.degrees(w1-w0),'cabins':len(probe),'max_pivot_error_deg':max(abs(row[-2]-11) for row in probe),'world_up_error':max(row[-1] for row in probe)}
    else:
        dm=next(m for o in O for m in o.modifiers if m.type=='FLUID' and m.fluid_type=='DOMAIN')
        assert dm.domain_settings.has_cache_baked_data
        assert s['base_file_sha256']==hashlib.sha256((root/'01_project/FW6598.blend').read_bytes()).hexdigest()
        conf['cache']=dm.domain_settings.cache_directory.replace(chr(92),'/');conf['base_main']=s['base_file_sha256']
    assert hashlib.sha256(p.read_bytes()).hexdigest()==digest
    print('NATIVE OK',tag,len(O),numkeys,'keys',len(paths),'relative dependencies',flush=True)
    save('native_'+tag+'.json',conf)
    return conf
if '--flow' not in a:inventory('SH01')
if '--main' not in a:inventory('FLOW')
