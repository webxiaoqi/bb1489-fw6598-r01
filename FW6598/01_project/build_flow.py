"""Build the independent gas study using the real first cabin of FW6598.
blender -b --factory-startup --disable-autoexec --python-exit-code 2 -P 01_project/build_flow.py -- FW6598.blend NEW_OUTPUT [96] [112] [--control]
Only new output paths are accepted. The supplied cache is never silently overwritten.
"""
import bpy,sys,math,os,json,csv,hashlib,time
from mathutils import Vector as V
from math import pi,sin,cos
from pathlib import Path
args=sys.argv[sys.argv.index('--')+1:]
src=Path(args[0]).resolve();root=Path(args[1]).resolve();N=int(args[2]) if len(args)>2 else 96;res=int(args[3]) if len(args)>3 else 112
control='--control' in args
name='FLOW_control' if control else 'FW6598_flow'
blend=root/'01_project'/(name+'.blend')
cache=root/'03_cache'/'air'
if blend.exists() or (cache.exists() and any(cache.iterdir())):raise FileExistsError('Use a fresh destination folder')
for path in [blend.parent,cache,root/'02_assets',root/'08_preview'/'checks']:path.mkdir(exist_ok=True,parents=True)
def log(*m):print(*m,flush=True)
def write(file,data):(root/file).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
s=bpy.context.scene;s.name='FLOW   /   Crosswind • cabin 01'
s.frame_start=1;s.frame_end=N;s.frame_set(1)
s.render.fps=24;s.render.fps_base=1;s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.resolution_percentage=100
s.render.engine='CYCLES';s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='16'
s.render.image_settings.compression=35;s.render.filepath='//../04_render/FLOW/FW_';s.render.use_file_extension=True
s.render.use_stamp=False;s.render.use_motion_blur=False;s.render.use_persistent_data=True;s.render.threads_mode='AUTO'
s.cycles.device='CPU';c=s.cycles;c.samples=8;c.use_adaptive_sampling=True;c.adaptive_min_samples=4;c.adaptive_threshold=.055;c.max_bounces=2;c.glossy_bounces=1;c.diffuse_bounces=1;c.transmission_bounces=1;c.volume_bounces=0
c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.denoising_input_passes='RGB_ALBEDO_NORMAL';c.denoising_prefilter='ACCURATE';c.denoising_use_gpu=False;c.volume_step_rate=1.25;c.volume_max_steps=136
c.caustics_refractive=False;c.caustics_reflective=False;c.seed=73;c.use_animated_seed=False;c.sample_clamp_indirect=3
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=-.35
s.unit_settings.system='METRIC';s.unit_settings.scale_length=1;s.use_gravity=False
s['id']='BB-1489 / FW6598 / supplemental flow study';s['main_project']=src.name
s['scope']='Instrumentation view outside the 28 s master. Kinematic fixed cabin, passive gas tracing, no structural or pressure predictions.'
s['comparison']='Carrier body collision absent' if control else 'Sealed rounded cabin collision enabled'
s['solver']='Mantaflow GAS / pressure projection / open boundaries / one-way passive density tracer'
s['tracer']='Five slots. Colors separate the upstream and downstream regions only. No measured speed or pressure is encoded.'
s['cache']='//../03_cache/air, modular OpenVDB'
s['base_file_sha256']=hashlib.sha256(src.read_bytes()).hexdigest()
def group(n):
    co=bpy.data.collections.new(n);s.collection.children.link(co);return co
def new(n,d,pos,col):
    ob=bpy.data.objects.new(n,d);col.objects.link(ob);ob.location=pos
    if d is None:ob.empty_display_size=.07
    return ob
fx=group('02   |   Boundary conditions');lab=group('03   |   Test stand');light=group('04   |   Lights and camera')
with bpy.data.libraries.load(str(src),link=False) as (av,into):
    choices=[co for co in av.collections if co.startswith('11   |') and 'Gondola' in co]
    assert len(choices)==1,choices
    into.collections=choices
col=into.collections[0];s.collection.children.link(col);col.name='01   |   Production cabin 01'
cab=next(o for o in col.objects if o.name=='Cabin 00')
for ob in list(col.objects):
    ob.animation_data_clear();ob.hide_render=False;ob.hide_viewport=False
    ob.constraints.clear()
cab.parent=None;cab.location=(0,0,1.70);cab.rotation_euler=(0,0,0)
cab['lab']='Fixed at the suspension axis for repeatable crosswind tests'
bpy.data.orphans_purge(do_recursive=True)
print('CABIN',len(col.objects),'library handles',[(li.name,li.users) for li in bpy.data.libraries],flush=True)
for li in list(bpy.data.libraries):
    assert not any(block.library==li for group in (bpy.data.meshes,bpy.data.objects,bpy.data.materials,bpy.data.collections,bpy.data.actions,bpy.data.images) for block in group)
    bpy.data.libraries.remove(li)
assert len(bpy.data.libraries)==0 and len(col.objects)>40
def material(n,cc,metal=0,rough=.38,glow=0):
    m=bpy.data.materials.new(n);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*cc,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
    if glow:
        p.inputs['Emission Color'].default_value=(*cc,1);p.inputs['Emission Strength'].default_value=glow
    m.diffuse_color=(*cc,1)
    return m
patina=material('Bench • petroleum enamel',(.013,.105,.157),.4,.29);dark=material('Test vanes • dark',(.008,.018,.03),.27,.29)
gold=material('Tungsten brass',(.87,.41,.073),.72,.23)
cold=material('Inlet • pale cyan',(.027,.55,.92),.2,.25,2.6)
ice=material('Optical track',(.31,.8,.86),.3,.19,.66);warm=material('Reference ring',(.98,.55,.126),.27,.30,.92)
metal=material('Shaft',(.57,.66,.69),.84,.23);shade=material('Control room',(.004,.018,.038),0,.76)
def me(n,v,f):
    m=bpy.data.meshes.new(n);m.from_pydata(v,[],f);m.update();return m
def cubes(points):
    v=[];f=[]
    for center,dims in points:
        first=len(v)
        for abc in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]:
            v.append(tuple(center[i]+abc[i]*dims[i]/2 for i in range(3)))
        f.extend(tuple(first+i for i in face) for face in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    return v,f
def finish(o,mat=None,bevel=0):
    if mat:o.data.materials.append(mat)
    if bevel:
        b=o.modifiers.new('Milled edge','BEVEL');b.width=bevel;b.segments=3
        o.modifiers.new('Machined normals','WEIGHTED_NORMAL')
    return o
def box(n,pos,dims,mat=None,b=0,col=lab):
    return finish(new(n,me(n,*cubes([((0,0,0),dims)])),pos,col),mat,b)
def cyl(n,pos,r,h,mat):
    v=[];f=[];ng=64
    for d in (-1,1):
        for i in range(ng):
            a=2*pi*i/ng;v.append((r*cos(a),r*sin(a),d*h*.5))
    f.extend([(i,(i+1)%ng,(i+1)%ng+ng,i+ng) for i in range(ng)])
    f+=[tuple(reversed(range(ng))),tuple(range(ng,2*ng))]
    ob=new(n,me(n,v,f),pos,lab);ob.rotation_euler.x=pi/2
    return finish(ob,mat,.003)
def activate(o):
    bpy.ops.object.select_all(action='DESELECT');bpy.context.view_layer.objects.active=o;o.select_set(True)
def md(ob,kind):
    activate(ob);m=ob.modifiers.new('Mantaflow / '+kind,'FLUID');m.fluid_type=kind;bpy.context.view_layer.update();return m
def wireob(o):
    o.display_type='WIRE';o.hide_render=True;return o
# The closed test section intentionally ignores door seams, stanchions and the thin support.
def hull():
    vs=[];fs=[];n=7
    for h,w,l,r in [(.664,.644,.519,.142),(.70,.784,.626,.17),(.94,.79,.632,.179),(1.00,.746,.595,.165),(1.337,.746,.595,.165),(1.365,.833,.663,.194),(1.49,.833,.663,.194),(1.516,.484,.393,.082)]:
        for k,(a,b) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            for i in range(n):
                q=pi*.5*(k+i/(n-1))
                vs.append((a*(w/2-r)+r*cos(q),b*(l/2-r)+r*sin(q),h-1.09))
    m=n*4
    for j in range(7):
        for i in range(m):
            u=j*m+i;v=j*m+(i+1)%m;fs.append((u,v,v+m,u+m))
    fs+=[tuple(reversed(range(m))),tuple(range(7*m,8*m))]
    o=wireob(new('Cabin • watertight collision hull',me('Closed cabin proxy',vs,fs),(0,0,1.09),fx))
    if not control:
        ef=md(o,'EFFECTOR').effector_settings
        ef.effector_type='COLLISION';ef.surface_distance=.25;ef.subframes=0;ef.velocity_factor=1
    return o
obstacle=hull()
# Five emitting slots, visible outer manifold on the left.
slots=[.48,.78,1.08,1.38,1.68]
inlet=wireob(new('Rake • five parallel tracers',me('Five slots',*cubes([((0,0,z-1.08),(.118,.30,.056))for z in slots])),(-1.799,0,1.08),fx))
flow=md(inlet,'FLOW').flow_settings
flow.flow_type='SMOKE';flow.flow_behavior='INFLOW';flow.use_initial_velocity=True;flow.velocity_coord=(2.4,0,0)
flow.density=.82;flow.temperature=0;flow.surface_distance=.42
bpy.ops.object.effector_add(type='WIND',location=(-1.96,0,1.08),rotation=(0,pi/2,0))
wind=bpy.context.object
for co in list(wind.users_collection):co.objects.unlink(wind)
fx.objects.link(wind);wind.name='Longitudinal assist • +X';wind.field.strength=.85;wind.field.noise=0;wind.field.flow=0;wind.empty_display_size=.10
domain=box('Solved gas • open section',(0,0,1.08),(4.0,1.70,2.0),None,0,fx)
ds=md(domain,'DOMAIN').domain_settings;ds.domain_type='GAS';ds.resolution_max=res
ds.cache_type='MODULAR';ds.cache_directory='//../03_cache/air';ds.cache_frame_start=1;ds.cache_frame_end=N
ds.cache_data_format='OPENVDB';ds.cache_resumable=False;ds.use_noise=False;ds.use_adaptive_domain=False
ds.timesteps_min=1;ds.timesteps_max=5;ds.use_adaptive_timesteps=True
ds.alpha=0;ds.beta=0;ds.vorticity=.085;ds.time_scale=1;ds.display_thickness=3.65;ds.effector_weights.gravity=0
for side in ['front','back','right','left','top','bottom']:setattr(ds,'use_collision_border_'+side,False)
# Only the computed density contributes to emission. No manually drawn streamlines.
tr=bpy.data.materials.new('Optical density • longitude tint');tr.use_nodes=True
nt=tr.node_tree;nt.nodes.clear()
def node(k,x,y):
    n=nt.nodes.new('ShaderNode'+k);n.location=(x,y);return n
def con(a,u,b,v):nt.links.new(a.outputs[u],b.inputs[v])
data=node('VolumeInfo',-850,360);gamma=node('Math',-635,360);gamma.operation='POWER';gamma.inputs[1].default_value=1.04;con(data,'Density',gamma,0)
gain=node('Math',-392,360);gain.operation='MULTIPLY';gain.inputs[1].default_value=5.10;con(gamma,0,gain,0)
xyz=node('NewGeometry',-1050,-60);ax=node('SeparateXYZ',-812,-80);con(xyz,'Position',ax,0)
mapping=node('MapRange',-584,-50);mapping.inputs[1].default_value=-.61;mapping.inputs[2].default_value=.61;mapping.interpolation_type='SMOOTHSTEP';con(ax,'X',mapping,0)
ramp=node('ValToRGB',-347,-34);ramp.color_ramp.elements[0].color=(.021,.57,1,1);ramp.color_ramp.elements[1].color=(1,.50,.081,1);ramp.color_ramp.elements.new(.48).color=(.79,.97,1,1);con(mapping,0,ramp,0)
vol=node('VolumePrincipled',22,396);vol.inputs['Color'].default_value=(.035,.067,.13,1);vol.inputs['Density'].default_value=1.85;vol.inputs['Density Attribute'].default_value='density'
# An optical edge taper keeps the end of the open test section from looking like a wall.
fade=node('MapRange',-556,744);fade.inputs[1].default_value=1.46;fade.inputs[2].default_value=1.977;fade.inputs[3].default_value=1;fade.inputs[4].default_value=0;fade.interpolation_type='SMOOTHERSTEP';fade.clamp=True;con(ax,'X',fade,0)
fade.label='Optical roll-off only • last 0.52 m'
fadegain=node('Math',-182,666);fadegain.operation='MULTIPLY';con(gain,0,fadegain,0);con(fade,0,fadegain,1)
fadeopacity=node('Math',-175,877);fadeopacity.operation='MULTIPLY';fadeopacity.inputs[1].default_value=1.4;con(fade,0,fadeopacity,0);con(fadeopacity,0,vol,'Density')
con(fadegain,0,vol,'Emission Strength');con(ramp,'Color',vol,'Emission Color')
out=node('OutputMaterial',322,382);con(vol,'Volume',out,'Volume');domain.data.materials.append(tr)
# Optical scale and supports sit outside the interpreted flow region.
box('Bench',(0,0,-.04),(4.61,1.53,.18),patina,.065)
box('Bench • inlay',(0,0,.047),(4.52,1.46,.015),gold,.006)
box('Bench • graphite bed',(0,0,.059),(4.47,1.40,.020),dark,.006)
for sign in (-1,1):
    box('Bench • luminous rail',(0,sign*.694,.071),(4.381,.009,.009),ice,.003)
    for i in range(41):
        x=(i-20)*.1
        box('Index • tenth',(x,sign*.59,.072),(.009,.121 if i%5==0 else .052,.004),ice if x<0 else warm,.001)
box('Manifold • upright',(-2.087,0,.932),(.171,.482,1.724),patina,.047)
box('Manifold • inset',(-2.082,-.24,.933),(.082,.019,1.586),metal,.007)
for i,z in enumerate(slots):
    box('Channel %d • bezel'%(i+1),(-1.955,0,z),(.19,.391,.137),gold,.013)
    box('Channel %d • nozzle'%(i+1),(-1.884,0,z),(.098,.357,.096),dark,.008)
    box('Channel %d • lip'%(i+1),(-1.849,0,z),(.04,.309,.067),cold,.004)
    box('Channel %d • index'%(i+1),(-2.079,-.25,z),(.038,.011,.021),cold,.002)
box('Rear gantry',(0,.64,.89),(.116,.091,1.638),patina,.02)
box('Rear gantry • foot',(0,.64,.125),(.274,.166,.12),gold,.019)
cyl('Dynamometer • shaft',(0,.178,1.7),.044,.989,metal)
for side in (-1,1):
    cyl('Suspension • clamp',(0,side*.213,1.7),.079,.095,patina)
    cyl('Suspension • lock',(0,side*.265,1.7),.065,.014,gold)
cyl('Axis • marker',(0,-.283,1.7),.035,.033,ice)
box('Floor',(0,0,-.246),(200,200,.2),shade)
box('Background',(0,3.2,6),(50,.1,16),shade)
s.world=bpy.data.worlds.new('Dark lab');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.028,.051,.085,1)
s.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.34
def soft(n,loc,target,color,power,size):
    d=bpy.data.lights.new(n,'AREA');d.energy=power;d.color=color;d.shape='RECTANGLE';d.size=size[0];d.size_y=size[1]
    o=new(n,d,loc,light);o.rotation_euler=(V(target)-V(loc)).to_track_quat('-Z','Y').to_euler()
soft('Porcelain key',(-1.8,-2.8,4.8),(0,0,1),(.82,.95,1),335,(3.1,2.7))
soft('Kicker',(2,1.9,3.67),(0,0,1),(1,.61,.32),262,(2.5,1.7))
soft('Window highlight',(2.25,-2.2,2.23),(0,0,1),(.61,.87,1),97,(.72,2.5))
camera=bpy.data.cameras.new('Optical bench • 54 mm');camera.lens=54;camera.sensor_width=36;camera.clip_start=.01
cam=new('FLOW • travelling camera',camera,(-1,-8,1.68),light);s.camera=cam
target=new('FLOW • aim',None,(-.09,0,1.02),light);cons=cam.constraints.new('TRACK_TO');cons.target=target;cons.track_axis='TRACK_NEGATIVE_Z';cons.up_axis='UP_Y'
for f,pos in [(1,(-1.28,-7.59,2.30)),(round(.52*N),(-.095,-7.06,1.68)),(N,(1.595,-7.45,2.18))]:
    cam.location=pos;cam.keyframe_insert(data_path='location',frame=f)
for scr in bpy.data.screens:
    for a in scr.areas:
        if a.type=='VIEW_3D':
            sp=a.spaces.active;sp.overlay.show_overlays=False;sp.shading.color_type='MATERIAL';sp.region_3d.view_perspective='CAMERA';sp.region_3d.view_camera_zoom=8;sp.camera=cam
        for sp in a.spaces:
            if sp.type=='FILE_BROWSER':
                for field in ('params','asset_params'):
                    ref=getattr(sp,field,None)
                    if ref and hasattr(ref,'directory'):
                        try:ref.directory=b'//'
                        except:pass
note=bpy.data.texts.new('FLOW • read me');note.use_fake_user=True
note.write('''BB-1489 / CABIN 01
Five density slots enter along +X. Geometry is reused from the production cabin.
This supplementary study is separate from the 28 second hero animation.
Use F12 to inspect the tracer. Color is assigned by position, not measured flow speed.
The last 0.52 m is dimmed optically to avoid a hard volume edge. The field is unaltered.
The collision proxy covers the sealed car body, not the small hardware or optical bench.
OpenVDB cache is relative to the project. Use a fresh folder to reproduce the experiment.
''')
bpy.data.orphans_purge(do_recursive=True);activate(domain)
s.frame_set(1)
def save():bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True,relative_remap=False)
save()
assert Path(bpy.path.abspath(ds.cache_directory)).resolve()==cache
log('START',N,res,control,len(col.objects),ds.cache_directory)
t=time.perf_counter();st=bpy.ops.fluid.bake_data();elapsed=time.perf_counter()-t
vdb=sorted(cache.rglob('*.vdb'));uni=sorted(cache.rglob('*.uni'))
log('GAS STATUS',st,ds.has_cache_baked_data,len(vdb),len(uni),elapsed)
assert 'FINISHED' in st and len(vdb)==N and ds.has_cache_baked_data
s.frame_set(round(.795*N));activate(domain)
# Eliminate append history. No drive letter or path to the original project is required by the study.
def localize_imports():
    count=0
    for name in ('materials','meshes','collections'):
        blocks=getattr(bpy.data,name)
        for old in list(blocks):
            if not old.library_weak_reference:continue
            title=old.name
            new=old.copy()
            assert not new.library_weak_reference,(name,title,new.library_weak_reference)
            old.user_remap(new)
            blocks.remove(old)
            new.name=title
            count+=1
    print('LOCAL COPIES',count,flush=True)
localize_imports()

col=bpy.data.collections['01   |   Production cabin 01']
assert not any(j for j in bpy.utils.blend_paths(absolute=False,packed=False) if not j.startswith('//'))
save()
write('08_preview/checks/flow_bake.json',dict(version=bpy.app.version_string,frame_range=[1,N],fps=24,active_collision=not control,cabin_components=len(col.objects),cached=bool(ds.has_cache_baked_data),resolution=res,vdb_count=len(vdb),uni_count=len(uni),vdb_bytes=sum(f.stat().st_size for f in vdb),elapsed_s=elapsed,source_sha256=s['base_file_sha256'],output_sha256=hashlib.sha256(blend.read_bytes()).hexdigest()))
