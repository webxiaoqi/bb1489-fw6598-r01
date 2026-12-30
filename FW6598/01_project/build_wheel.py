"""BB-1489 / TWELVE. Blender 5.3.1. Run only in a new copy of the project.
blender -b --factory-startup --python-exit-code 2 -P 01_project/build_wheel.py -- [--replace]
Models and keys are generated locally. No add-ons, web access, fonts or texture files.
"""
import bpy,sys,os,csv,json,math,time
from pathlib import Path
from math import pi,tau,sin,cos,sqrt,radians,atan2
from mathutils import Vector as V,Matrix,Euler
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'01_project'/'FW6598.blend'
if OUT.exists() and '--replace' not in sys.argv:raise FileExistsError('Use a clean copy or pass --replace')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
s=bpy.context.scene;s.name='01  |  TWELVE     Assembly • 28 s'
s.render.engine='CYCLES';s.cycles.device='CPU'
s.render.fps=24;s.render.fps_base=1;s.frame_start=1;s.frame_end=672;s.frame_set(1)
s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.image_settings.color_depth='16';s.render.image_settings.color_mode='RGB'
s.render.image_settings.compression=35;s.render.filepath='//../04_render/SH01/FW_'
s.render.use_file_extension=True;s.render.use_stamp=False;s.render.use_motion_blur=False
s.render.threads_mode='FIXED';s.render.threads=12
s.render.use_persistent_data=True
c=s.cycles;c.samples=8;c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.denoising_input_passes='RGB_ALBEDO_NORMAL'
c.denoising_prefilter='ACCURATE';c.denoising_use_gpu=False;c.use_adaptive_sampling=True
c.adaptive_min_samples=4;c.adaptive_threshold=.055;c.max_bounces=3;c.diffuse_bounces=1;c.glossy_bounces=2
c.transmission_bounces=1;c.volume_bounces=0;c.sample_clamp_indirect=3;c.caustics_reflective=False;c.caustics_refractive=False
c.seed=71;c.use_animated_seed=False;c.filter_width=1.34
s.view_settings.view_transform='AgX'
try:s.view_settings.look='AgX - Medium High Contrast'
except:pass
s.view_settings.exposure=-.32;s.unit_settings.system='METRIC';s.unit_settings.scale_length=1.0
s['order']='6598 / BB-1489';s['timeline']='672 frames @ 24 fps, one animated camera. 1 Blender unit = 1 m in this mechanism study.'
s['method']='Prescribed, joint-controlled assembly. Supplementary dynamic tests are separate and do not extend the film.'
s['artwork']='TWELVE / 林记 • original procedural models • AI assisted scripting'
R=3.06;H=4.561;S=.5;BY=.9;TOP=.321;AX=.15;PIN=.044
O=bpy.data.objects;M={};groups={};arrival=[];meshes={}
def group(n):
    col=bpy.data.collections.new(n);s.collection.children.link(col);groups[n]=col
    return col
st=group('00   |   Studio • light & camera')
base=group('01   |   Boarding platform')
towers=group('02   |   Bearing trestles')
hubs=group('03   |   Axle • rotor journal')
rim1=group('04   |   Front rail • lace')
rim2=group('05   |   Rear rail • lace')
rigs=group('06   |   Motion controls')
pins=group('07   |   Suspension pins')
cabins=[group('%02d   |   Gondola  %02d'%(11+i,i+1)) for i in range(12)]
def rgb(h):
    a=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(x/12.92 if x<.04045 else ((x+.055)/1.055)**2.4 for x in a)
def mat(n,col,metal=0,rough=.3,coat=.1,glow=0):
    m=bpy.data.materials.new(n);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF');cc=rgb(col)
    p.inputs['Base Color'].default_value=(*cc,1)
    p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
    p.inputs['Coat Weight'].default_value=coat;p.inputs['Coat Roughness'].default_value=.18
    if glow:
        p.inputs['Emission Color'].default_value=(*cc,1);p.inputs['Emission Strength'].default_value=glow
        if hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
    m.diffuse_color=(*cc,1);m.metallic=metal;m.roughness=rough;M[n]=m
    return m
iv=mat('01 • Warm porcelain','f4eee0',.18,.265,.28)
ink=mat('02 • Petrol enamel','10364b',.42,.245,.32)
dk=mat('03 • Midnight powder coat','112533',.32,.34,.15)
teal=mat('04 • Lagoon enamel','008c93',.29,.25,.36)
gold=mat('05 • Brushed champagne','e5a14b',.78,.25,.2)
brass=mat('06 • Satin copper','b75b2d',.72,.26,.16)
steel=mat('07 • Machined steel','b3c5cd',.87,.245,.12)
gasket=mat('08 • Rubber','0b1a26',0,.41,.04)
glass=mat('09 • Smoked curved glazing','184157',.49,.14,.59)
warm=mat('10 • Warm marker','ffe4aa',.09,.25,.22,1.75)
amber=mat('11 • Pilot light','ff9632',.11,.24,.22,1.06)
red=mat('12 • Vermilion','e74926',.37,.285,.33)
sea=mat('13 • Mint porcelain','a7d9cd',.12,.29,.24)
tread=mat('14 • Deck','bccec9',.14,.41)
floorM=mat('15 • Seamless plinth','a3c6ce',.08,.54)
colors=['ef472e','ff9130','f7c326','50b785','019689','0584aa','2563a6','5749a3','9056a1','d64b75','e95743','08afae']
paint=[mat('Cabin %02d  •  Lacquer'%(i+1),v,.26,.24,.45)for i,v in enumerate(colors)]
def obj(n,dat,loc,col,parent=None,rot=(0,0,0)):
    o=O.new(n,dat);col.objects.link(o)
    if parent:o.parent=parent
    o.location=loc
    if hasattr(rot,'to_euler'):o.rotation_euler=rot.to_euler()
    else:o.rotation_euler=rot
    if not dat:o.empty_display_size=.09
    return o
def mesh(n,vs,fs):
    m=bpy.data.meshes.new(n);m.from_pydata(vs,[],fs);m.update()
    return m
def part(n,d,loc,ma,col,parent=None,rot=(0,0,0),bev=0,ns=3):
    o=obj(n,d,loc,col,parent,rot)
    if not d.materials:d.materials.append(ma)
    if d.materials[0]!=ma:o.material_slots[0].link='OBJECT';o.material_slots[0].material=ma
    if bev:
        b=o.modifiers.new('Edge highlights','BEVEL');b.width=bev;b.segments=ns;b.limit_method='ANGLE';b.angle_limit=.56;b.harden_normals=True
        o.modifiers.new('Face weighting','WEIGHTED_NORMAL')
    return o
def box(n,a,d,ma,col,parent=None,b=0,rot=(0,0,0),ns=3):
    key=('box',tuple(d))
    if key not in meshes:
        vs=[(x*d[0]/2,y*d[1]/2,z*d[2]/2)for x,y,z in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
        meshes[key]=mesh(n,vs,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    return part(n,meshes[key],a,ma,col,parent,rot,b,ns)
def spinmesh(n,profile,N,split=False):
    # The meridian walks upward on the outside. Smooth only between ribs.
    vs=[];fs=[];smooth=[]
    for rad,z in profile:
        vs.extend([(rad*cos(tau*j/N),rad*sin(tau*j/N),z) for j in range(N)])
    for k,(r,z)in enumerate(profile):
        t=(k+1)%len(profile);rt,zt=profile[t]
        for j in range(N):
            a=(j+1)%N
            fs.append((k*N+j,k*N+a,t*N+a,t*N+j));smooth.append(N>=16 and abs(z-zt)>1e-7)
    d=mesh(n,vs,fs)
    for p,v in zip(d.polygons,smooth):p.use_smooth=v
    return d
def turn(n,a,r,h,ma,col,parent=None,axis='Z',hole=0,b=0,N=48,rot=None):
    if rot is None:rot={'Z':(0,0,0),'X':(0,pi/2,0),'Y':(pi/2,0,0)}[axis]
    key=('turn',r,round(h,8),hole,b,N)
    if key not in meshes:
        k=h*.5
        profile=([(r-b,-k),(r,-k+b),(r,k-b),(r-b,k)]if b else[(r,-k),(r,k)])
        if hole:
            profile.extend([(hole,k),(hole,-k)])
            m=spinmesh(n,profile,N)
        else:
            vs=[];fs=[]
            for rr,z in profile:vs.extend([(rr*cos(tau*j/N),rr*sin(tau*j/N),z) for j in range(N)])
            for i in range(len(profile)-1):
                for j in range(N):
                    m=(j+1)%N;fs.append((i*N+j,i*N+m,(i+1)*N+m,(i+1)*N+j))
            fs.append(tuple(range(N-1,-1,-1)));fs.append(tuple(range((len(profile)-1)*N,len(profile)*N)))
            m=mesh(n,vs,fs)
            if N>=16:
                for p in list(m.polygons)[:-2]:p.use_smooth=True
        meshes[key]=m
    return part(n,meshes[key],a,ma,col,parent,rot)
def sculta(n,k,a,ma,col,parent=None,rot=(pi/2,0,0),edge=.0018):
    key=('sculta',k)
    if key not in meshes:
        p=ROOT/'02_assets'/'sculta'/(k+'.obj')
        v=[];f=[]
        for row in p.read_text().splitlines():
            if row.startswith('v '):v.append(tuple(map(float,row.split()[1:4])))
            elif row.startswith('f '):f.append(tuple(int(x.split('/')[0])-1 for x in row.split()[1:]))
        assert v and f
        d=mesh(n,v,f);meshes[key]=d
    ob=part(n,meshes[key],a,ma,col,parent,rot,edge,2)
    ob['generated_mesh']='02_assets/sculta/'+k+'.obj'
    return ob
def rod(n,a,b,r,ma,col,parent=None,bevel=0,N=14):
    u=V(a);v=V(b);vec=v-u
    return turn(n,(u+v)/2,r,vec.length,ma,col,parent,b=bevel,N=N,rot=vec.to_track_quat('Z','Y'))
def bar(n,a,b,w,h,ma,col,parent=None,edge=.006):
    u=V(a);v=V(b);vec=v-u
    return box(n,(u+v)/2,(w,h,vec.length),ma,col,parent,edge,vec.to_track_quat('Z','Y'),2)
def keyed(o,prop,f,v):
    setattr(o,prop,v);o.keyframe_insert(data_path=prop,frame=f)
def channels(o):
    if o.animation_data and o.animation_data.action:
        for a in o.animation_data.action.layers:
            for strip in a.strips:
                for bag in strip.channelbags:yield from bag.fcurves
def smooth(o):
    for ch in channels(o):
        if ch.data_path.startswith('hide'):continue
        for p in ch.keyframe_points:p.interpolation='BEZIER';p.handle_left_type='AUTO_CLAMPED';p.handle_right_type='AUTO_CLAMPED'
        ch.update()
def travel(o,t0,t1,offset,way=None):
    goal=o.location.copy()
    # Feed from beyond the shot before the final holding point. No part materializes in view.
    if o.name.startswith(('Crosshead','Cross-brace','Hanger ','Lock ','Hub ','Rotor flange','Rotor finishing')):
        lead=15 if o.name.startswith(('Hanger ','Lock ')) else 21
        start=t0-lead
        off=V(offset)
        if o.name.startswith(('Hanger ','Lock ')):
            extra=V(((-1 if goal.x<0 else 1)*14,0,.68))
        else:extra=V((0,0,10.5))
        keyed(o,'location',start,goal+off+extra)
        keyed(o,'location',t0-3,goal+off+extra*.019)
    else:start=t0
    keyed(o,'location',t0,goal+V(offset))
    if way:
        for u,delta in way:keyed(o,'location',round(t0+(t1-t0)*u),goal+V(delta))
    keyed(o,'location',t1,goal)
    smooth(o)
    o['arrival_frame']=t1;o['start_frame']=start;o['seat']=list(goal)
    arrival.append((o.name,start,t1,*goal))
    return o
def P(a,r,y=0):
    return V((r*sin(a),y,r*cos(a)))
def bezrail(n,pp,r,ma,col,parent=None,closed=False):
    dat=bpy.data.curves.new(n,'CURVE');dat.dimensions='3D';dat.bevel_depth=r;dat.bevel_resolution=2;dat.resolution_u=6;dat.use_fill_caps=True
    q=dat.splines.new('POLY');q.points.add(len(pp)-1);q.use_cyclic_u=closed
    for pt,pos in zip(q.points,pp):pt.co=(*pos,1)
    return part(n,dat,(0,0,0),ma,col,parent)
def circbox(n,a,d,rd,ma,col,parent=None,b=.006,steps=7):
    key=('rr',tuple(d),rd,steps)
    if key not in meshes:
        vs=[];fs=[]
        w,l,h=d
        for z in [-h/2,h/2]:
            for i,(sx,sy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
                for j in range(steps+1):
                    t=(i+j/steps)*pi/2
                    vs.append(((w/2-rd)*sx+rd*cos(t),(l/2-rd)*sy+rd*sin(t),z))
        N=len(vs)//2
        for i in range(N):
            j=(i+1)%N;fs.append((i,j,N+j,N+i))
        fs+=[tuple(range(N-1,-1,-1)),tuple(range(N,2*N))]
        m=mesh(n,vs,fs)
        for p in list(m.polygons)[:-2]:p.use_smooth=True
        meshes[key]=m
    return part(n,meshes[key],a,ma,col,parent,bev=b,ns=3)
def ringsegment(n,t0,t1,rad,y,w,depth,ma,col,parent):
    vs=[];fs=[];N=22
    for i in range(N+1):
        q=t0+(t1-t0)*i/N
        for yy,rr in [(-1,-1),(-1,1),(1,1),(1,-1)]:vs.append(P(q,rad+rr*w/2,y+yy*depth/2))
    for i in range(N):
        for j in range(4):
            x=4*i+j;y2=4*i+(j+1)%4;fs.append((x,y2,y2+4,x+4))
    fs.extend([(3,2,1,0),(N*4,N*4+1,N*4+2,N*4+3)])
    m=mesh(n,vs,fs)
    if sum(f.normal.dot(f.center) for f in m.polygons if len(f.vertices)>2)<0:m.flip_normals()
    return part(n,m,(0,0,0),ma,col,parent,bev=min(.006,w/4,depth/4),ns=2)

# Station island. A replaceable, raised deck, tiered steps, brass shadow lines and tactile markings.
circbox('Isolator',(0,0,.045),(5.74,3.02,.09),.49,dk,base,b=.023)
circbox('Brass reveal',(0,0,.098),(5.91,3.22,.038),.53,gold,base,b=.008)
circbox('Base • lacquer',(0,0,.181),(5.96,3.24,.142),.54,ink,base,b=.025)
circbox('Deck light',(0,0,.251),(5.91,3.20,.021),.52,warm,base,b=.004)
circbox('Boarding platform',(0,0,.2795),(5.92,3.19,.041),.52,iv,base,b=.009)
for side in (-1,1):
    circbox('Landing lip',(0,side*1.73,.075),(2.24,.40,.15),.094,ink,base,b=.021)
    circbox('Landing lip • inset',(0,side*1.755,.153),(2.18,.36,.034),.087,tread,base,b=.009)
    circbox('Landing nosing',(0,side*1.91,.169),(1.99,.036,.012),.015,gold,base,b=.004)
    for j in range(21):
        box('Antiskid %d'%j,((j-10)*.088,side*1.753,.173),(.021,.142,.006),dk,base,b=.002,ns=1)
    for j in range(3):
        box('Boarding stripe',(0,side*(1.44+j*.045),.302),(1.97,.017,.004),gold if j!=1 else teal,base)
    for j in (-1,1):
        for k in range(3):
            turn('Deck light well',(j*(2.45+.145*k),side*.36,.306),.043,.012,ink,base,N=20)
            turn('Deck light lens',(j*(2.45+.145*k),side*.36,.314),.029,.011,warm,base,N=20)
for j in (-1,1):
    for i in range(9):
        box('Alignment marks',(j*2.732,.128*(i-4),.304),(.119 if i%2==0 else .062,.015,.007),teal,base)
# Flush steel insert, paired tracks and an engraved sunburst at the boarding gate.
circbox('Gate • apron',(0,0,.303),(2.22,2.62,.010),.125,tread,base,b=.002)
circbox('Gate • finished edge',(0,0,.311),(2.151,2.554,.009),.095,ink,base,b=.002)
circbox('Gate • ribbed panel',(0,0,.317),(2.095,2.504,.008),.09,tread,base,b=.002)
for j in range(29):
    x=(j-14)*.069
    for i in (-1,1):
        box('Tread • channel',(x,i*.865,.3218),(.008,.643,.0016),steel,base)
for j in (-1,1):
    for x in (-1,1):
        for k in range(2):
            box('Alignment stripe',(x*1.85,j*(.51+.043*k),.303),(1.16,.021,.006),gold if k==0 else ink,base,b=.002,ns=1)
        turn('Foot locator',(x*1.9,j*.9,.302),.365,.004,teal,base,hole=.350,N=64)
        turn('Foot • engraving',(x*1.9,j*.9,.302),.327,.004,steel,base,hole=.322,N=64)
for rr1 in (.188,.42,.459):
    turn('Deck crest',(0,0,.323),rr1,.004,gold if rr1>.45 else ink,base,hole=rr1-.018,N=80)
turn('Deck jewel',(0,0,.324),.143,.005,teal,base,N=64)
for j in range(12):
    a=tau*j/12
    bar('Meridian',(.22*cos(a),.22*sin(a),.324),(.377*cos(a),.377*sin(a),.324),.023,.003,gold if j%3==0 else ink,base,edge=.001)
# Base plates, anchor bolts and support pairs. The four feet seat in order around the point of view.
for index,(sx,sy) in enumerate([(1,-1),(-1,-1),(-1,1),(1,1)]):
    x,y=sx*1.90,sy*BY;label=('R' if sx>0 else 'L')+('F' if sy<0 else 'B')
    mount=sculta('Shoe • '+label,'shoe',(x,y,.336),ink,towers,rot=(0,0,0),edge=.004)
    mount['start_frame']=1+6*index;mount['arrival_frame']=23+6*index;mount['seat']=list(mount.location)
    arrival.append((mount.name,1+6*index,23+6*index,*mount.location))
    for k in range(4):
        xx=x+.213*(1-2*(k%2)); yy=y+.169*(1-2*(k//2))
        bolt=obj('Stud • '+label+'.%d'%(k+1),None,(xx,yy,.369),towers)
        turn('Anchor stem',(0,0,-.036),.021,.083,steel,towers,bolt,N=20)
        turn('Washer',(0,0,.009),.042,.012,gold,towers,bolt,hole=.021,b=.001,N=24)
        turn('Hex bolt',(0,0,.034),.035,.038,steel,towers,bolt,N=6,b=.003)
        turn('Seal',(0,0,.054),.013,.003,dk,towers,bolt,N=6)
        t=17+index*6+k*3
        travel(bolt,t,t+16,(0,0,3.92),[(.61,(0,0,.226))])
        keyed(bolt,'rotation_euler',t+8,(0,0,-pi*1.5));keyed(bolt,'rotation_euler',t+16,(0,0,0));smooth(bolt)
    # Trestles approach their mating position along the base normal.
    pair=obj('Trestle • '+label,None,(0,0,0),towers)
    st0=V((x,y,.388));en0=V((sx*.067,y,H-.147))
    vec=en0-st0;u=vec.normalized()
    bar('Pylon • '+label,st0,en0,.218,.182,iv,towers,pair,.019)
    bar('Blue spine • '+label,st0+u*.112+V((0,sy*.096,0)),en0-u*.105+V((0,sy*.096,0)),.099,.024,ink,towers,pair,.009)
    bar('Champagne inlay',st0+u*.24+V((0,sy*.109,0)),en0-u*.214+V((0,sy*.109,0)),.026,.007,gold,towers,pair,.002)
    box('Foot saddle • '+label,(x,y,.421),(.337,.302,.098),teal,towers,pair,.020)
    for j,q in enumerate((.048,.142,.676,.942)):
        cen=st0+q*vec
        bar('Pylon collar',cen-.055*u,cen+.055*u,.246,.236,teal if j!=2 else ink,towers,pair,.012)
        rod('Collar stud',cen+V((0,sy*.117,0)),cen+V((0,sy*.139,0)),.029,gold,towers,pair,.003,16)
    travel(pair,39+index*13,73+index*13,(sx*.77,sy*5,4.6),[(.68,(0,sy*.36,.42))])
for sy in (-1,1):
    y=sy*BY
    for j,(zz,rd) in enumerate(((.88,.065),(1.94,.043),(3.17,.034))):
        x=1.90+(.067-1.90)*((zz-.388)/(H-.147-.388))
        beam=bar('Crosshead %d'%j,(-x+.100,y,zz),(x-.100,y,zz),rd*2,rd*1.8,teal if j==0 else iv,towers,edge=.008)
        t0=96+9*j+(6 if sy==1 else 0)
        travel(beam,t0,t0+21,(0,sy*6,2.3),[(.63,(0,sy*.56,.09))])
        for sx in (-1,1):
            n=rod('Cross-brace',(.02*sx,y,zz),(sx*(x-.391),y,zz+.64),.0235,gold,towers,None,0,14)
            travel(n,t0+4,t0+22,(0,sy*4.8,1.16))
    race=obj('Bearing case %s'%sy,None,(0,y,H),towers)
    turn('Journal housing',(0,0,0),.294,.253,ink,towers,race,axis='Y',hole=.15,b=.015,N=80)
    turn('Journal ring',(0,sy*.112,0),.315,.044,teal,towers,race,axis='Y',hole=.229,b=.004,N=80)
    sculta('Journal cage','bearing',(0,sy*.18,0),gold,towers,race)
    for i in range(8):
        q=i*pi/4
        turn('Flange pin',(.187*cos(q),sy*.241,.187*sin(q)),.014,.019,steel,towers,race,axis='Y',N=6,b=.002)
    travel(race,131+(6 if sy==1 else 0),166+(6 if sy==1 else 0),(0,sy*4.7,4.55),[(.66,(0,sy*.51,.36))])
# Single mechanical controller. A bone along Y provides a signed driving angle. Its local Y rotation
# is copied by the rotor. Each gondola subtracts that angle in its own frame.
ad=bpy.data.armatures.new('Wheel • single DOF')
arm=obj('RIG • Turntable',ad,(0,0,H),rigs);arm.show_in_front=True
bpy.context.view_layer.objects.active=arm;arm.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
bn=ad.edit_bones.new('DRIVE');bn.head=(0,0,0);bn.tail=(0,1.35,0)
bpy.ops.object.mode_set(mode='POSE');pb=arm.pose.bones['DRIVE'];pb.rotation_mode='XYZ'
pb.lock_location=(True,True,True);pb.lock_rotation=(True,False,True);pb.lock_scale=(True,True,True)
pb['note']='Turn local Y. Final 60 degrees. Twelve counter-rotations are evaluated by native constraints.'
for f,q in [(1,0),(554,0),(568,1.5),(584,8.7),(642,47.2),(661,57.82),(672,60)]:
    pb.rotation_euler=(0,radians(q),0);pb.keyframe_insert(data_path='rotation_euler',index=1,frame=f)
bpy.ops.object.mode_set(mode='OBJECT');smooth(arm);arm.select_set(False)
wheel=obj('Wheel',None,(0,0,H),rigs)
def govern(item,sign):
    con=item.constraints.new('COPY_ROTATION');con.target=arm;con.subtarget='DRIVE'
    con.use_x=False;con.use_y=True;con.use_z=False;con.invert_y=sign<0
    con.target_space='LOCAL';con.owner_space='LOCAL';con.mix_mode='REPLACE'
    con.name='Local Y • '+('compensate' if sign<0 else 'drive')
govern(wheel,1)
axle=turn('Axle',(0,0,H),AX,2.316,steel,hubs,axis='Y',b=.0018,N=96)
travel(axle,179,202,(0,-6,0),[(.65,(0,-.798,0))])
for sy in (-1,1):
    x=sy*S
    hub=turn('Hub '+('front' if sy<0 else 'back'),(0,x,0),.348,.139,ink,hubs,wheel,axis='Y',hole=AX,b=.006,N=96)
    travel(hub,178,205,(0,-sy*.278,0))
    flange=sculta('Rotor flange','flange',(0,x+sy*.0915,0),gold,hubs,wheel)
    travel(flange,178,205,(0,-sy*.278,0))
    carrier=obj('Rotor finishing %d'%sy,None,(0,x+sy*.122,0),hubs,wheel)
    for j in range(12):
        q=tau*j/12
        turn('Rotor M18',(.307*cos(q),sy*.007,.307*sin(q)),.023,.031,steel,hubs,carrier,axis='Y',b=.002,N=6)
    turn('Hub insert',(0,sy*.028,0),.185,.067,teal,hubs,carrier,axis='Y',hole=.15,b=.004,N=96)
    travel(carrier,178,205,(0,-sy*.278,0))
    # Rotor end cover, independent of the stationary bearing.
    cap=obj('Drive medallion %d'%sy,None,(0,sy*1.180,0),hubs,wheel)
    turn('Seal body',(0,0,0),.218,.044,teal,hubs,cap,axis='Y',b=.009,N=72)
    turn('Cover face',(0,sy*.029,0),.187,.031,iv,hubs,cap,axis='Y',b=.004,N=72)
    turn('Copper badge',(0,sy*.048,0),.124,.018,gold,hubs,cap,axis='Y',b=.002,N=64)
    turn('Badge enamel',(0,sy*.059,0),.104,.009,ink,hubs,cap,axis='Y',N=48)
    for i in range(6):
        a=pi*i/3
        bar('Radiant',P(a,.022,sy*.066),P(a,.088,sy*.066),.019,.008,warm,hubs,cap,.002)
    turn('Sun',(0,sy*.073,0),.024,.016,gold,hubs,cap,axis='Y',N=32)
    travel(cap,208 if sy>0 else 221,228 if sy>0 else 244,(0,sy*4.2,0),[(.61,(0,sy*.313,0))])
# Ordered spoke insertion. Both faces are separated by the central cabin bay.
for idx in range(12):
    a=idx*pi/6
    for sy,col in [(-1,rim1),(1,rim2)]:
        y=sy*S
        g=obj('Spar %02d %s'%(idx,sy),None,(0,0,0),col,wheel)
        bar('Spoke %02d'%idx,P(a,.338,y),P(a,2.949,y),.073,.083,iv,col,g,.009)
        rod('Spoke gilding',P(a,.388,y+sy*.041),P(a,2.875,y+sy*.041),.010,gold,col,g,N=10)
        for r in (.447,1.98,2.838):
            bar('Sleeve',P(a,r-.059,y),P(a,r+.059,y),.108,.11,teal,col,g,.01)
            turn('Fastener',P(a,r,y+sy*.062),.026,.016,gold,col,g,axis='Y',b=.002,N=10)
        for sign in (-1,1):
            aa=a+sign*.254
            rod('Tension lace',P(a,1.986,y),P(aa,2.942,y),.018,steel,col,g,N=12)
            rod('Wire',P(a,.429,y),P(aa,2.945,y),.0115,gold,col,g,N=10)
        # Pairs start at the bottom. The lower spokes arrive from within separate axial lanes.
        k=[6,7,5,8,4,9,3,10,2,11,1,0].index(idx);f0=226+7*k+(4 if sy<0 else 0)
        delta=P(a,.62,-sy*.233)
        dx=1 if sin(a)>.03 else -1
        if cos(a)<-.35:
            off=V((dx*9,-sy*.233,-.56))
            via=[(.66,(dx*.39,-sy*.233,-.29)),(.83,(0,-sy*.166,0))]
        else:
            off=P(a,8.5,-sy*.233)
            via=[(.68,delta),(.86,(0,-sy*.099,0))]
        travel(g,f0,f0+29,off,via)
# Double ring: visible seams, pinned channels and two rows of gilded lamps.
for idx in range(12):
    a=idx*pi/6;aa=a+pi/6;mid=(a+aa)/2
    for sy,col in [(-1,rim1),(1,rim2)]:
        y=sy*S
        seg=obj('Rail %02d %s'%(idx,sy),None,(0,0,0),col,wheel)
        for rr,ww,dd,ma in [(2.948,.052,.085,teal),(3.171,.055,.093,iv)]:
            ringsegment('Formed rail',a+.0005,aa-.0005,rr,y,ww,dd,ma,col,seg)
        ringsegment('Brass lip',a+.001,aa-.001,3.174,y+sy*.050,.019,.011,gold,col,seg)
        sculta('Pin frame %02d'%idx,'hanger_boss',P(a,3.06,y),gold,col,seg,edge=.001)
        for j in range(4):
            q=a+(j+.50)*pi/24
            rod('Chevron',P(a+j*pi/24,2.977 if j%2==0 else 3.145,y),P(a+(j+1)*pi/24,3.145 if j%2==0 else 2.977,y),.015,iv,col,seg,N=12)
            turn('Marker',P(q,3.174,y+sy*.061),.024,.026,warm,col,seg,axis='Y',b=.004,N=16)
        # Interleaved arrivals from outside the wheel radius. No scale keys are used.
        rank=[5,6,4,7,3,8,0,11,1,10,2,9].index(idx);f0=334+5*rank+(7 if sy<0 else 0)
        off=P(mid,8.0,-sy*.116)
        if cos(mid)<-.22:
            sign=1 if sin(mid)>0 else -1
            off=V((sign*10,-sy*.23,-.585));way=[(.66,(sign*.61,-sy*.20,-.33)),(.86,(sign*.086,-sy*.106,-.067))]
        else:way=[(.72,P(mid,.56,-sy*.11)),(.85,P(mid,.145,-sy*.04))]
        travel(seg,f0,f0+26,off,way)

# Floating cabin, a sealed roof, rounded glazing with segmented uprights and illuminated toe kick.
# A shaft is inserted from the near side after each carriage is located.
def carriage(k,a):
    col=cabins[k];ma=paint[k];sid='%02d'%k
    cabin=obj('Cabin '+sid,None,P(a,R),col,wheel)
    govern(cabin,-1)
    cabin['clockwise_index']=k+1;cabin['pivot_radius']=R
    turn('Suspension '+sid,(0,0,0),.073,.286,gold,col,cabin,axis='Y',hole=PIN,b=.003,N=64)
    for side in (-1,1):
        turn('Sleeve ferrule',(0,side*.153,0),.085,.022,teal,col,cabin,axis='Y',hole=PIN,b=.002,N=48)
        for x in (-1,1):
            rod('Hanger fork',(0,side*.124,-.045),(x*.16,side*.147,-.21),.023,steel,col,cabin,N=16)
    circbox('Cab '+sid,(0,0,-.880),(.778,.614,.245),.177,ma,col,cabin,.034)
    circbox('Toe guard',(0,0,-1.012),(.643,.516,.047),.145,dk,col,cabin,.012)
    circbox('Lower bead',(0,0,-.971),(.748,.599,.037),.16,gold,col,cabin,.008)
    circbox('Window sill',(0,0,-.757),(.791,.633,.050),.179,iv,col,cabin,.011)
    circbox('Panorama glazing',(0,0,-.534),(.746,.591,.405),.166,glass,col,cabin,.018)
    circbox('Canopy • eave',(0,0,-.327),(.797,.641,.049),.174,iv,col,cabin,.011)
    circbox('Canopy • crown',(0,0,-.262),(.833,.663,.119),.194,ma,col,cabin,.033)
    circbox('Ridgeline',(0,0,-.201),(.476,.389,.034),.081,gold,col,cabin,.012)
    for x in (-1,1):
        for y in (-1,1):
            px,py=x*.212,y*.296
            box('Window post',(px,py,-.534),(.037,.021,.404),iv,col,cabin,.005,ns=2)
            box('Door kick',(x*.294,y*.282,-.848),(.054,.013,.033),warm,col,cabin,.004,rot=(0,0,-x*y*.50),ns=2)
        box('Side separator',(x*.374,0,-.534),(.016,.048,.404),gold,col,cabin,.004,ns=2)
        box('Split door',(0,x*.297,-.534),(.018,.019,.404),steel,col,cabin,.004,ns=2)
        for z in [-.548,-.568]:
            box('Flush handle',(.045,x*.307,z),(.055,.014,.012),gold,col,cabin,.003,ns=2)
        # Fine visor, and a two-digit identification plate on the exterior.
        box('Visor',(0,x*.298,-.37),(.423,.018,.035),dk,col,cabin,.006,ns=2)
        box('ID • plate',(0,x*.308,-.851),(.205,.012,.117),ink,col,cabin,.005,ns=2)
        # Numeric inlays, built as geometry, no font dependency.
        digit_segments=['abcedf','bc','abged','abgcd','fgbc','afgcd','afgecd','abc','abcdefg','abcdfg']
        for h,digit in enumerate('%02d'%(k+1)):
            for seg in digit_segments[int(digit)]:
                dx,dz,length,vertical={'a':(0,1,.038,False),'b':(1,.5,.034,True),'c':(1,-.5,.034,True),
                    'd':(0,-1,.038,False),'e':(-1,-.5,.034,True),'f':(-1,.5,.034,True),'g':(0,0,.038,False)}[seg]
                box('Fleet ID',(x*((.5-h)*.077-dx*.024),x*.3155,-.851+dz*.041),(.009 if vertical else length,.004,length if vertical else .008),warm,col,cabin)
    return cabin
# Highest pockets first. Opposite low-level approaches stay above the landing deck.
sequence=[0,1,11,2,10,3,9,4,8,6,5,7]
for j,k in enumerate(sequence):
    a=k*pi/6;si=1 if sin(a)>-.02 else -1;col=cabins[k]
    cab=carriage(k,a)
    t0=394+j*10
    if cos(a)>.1:
        delta=P(a,9)
        via=[(.62,P(a,.88)),(.84,P(a,.19))]
    else:
        delta=V((si*11,0,0))
        via=[(.64,(si*1.02,0,0)),(.84,(si*.179,0,0))]
    if k in (5,7):
        via=[(.46,(si*1.74,0,-.23)),(.64,(si*.978,0,-.205)),(.81,(si*.20,0,-.064))]
    # The very bottom cabin takes an unobstructed horizontal approach.
    travel(cab,t0,t0+22,delta,via)
    Q=P(a,R)
    pin=turn('Hanger %02d'%k,Q,PIN,1.193,steel,pins,wheel,axis='Y',b=.0008,N=64)
    travel(pin,t0+20,t0+34,(0,-5.4,0),[(.41,(0,-1.33,0)),(.82,(0,-.165,0))])
    for sign in (-1,1):
        block=obj('Lock %02d %d'%(k,sign),None,Q+V((0,sign*.548,0)),pins,wheel)
        turn('Lock washer',(0,0,0),.073,.024,iv,pins,block,axis='Y',hole=PIN,N=32,b=.001)
        turn('Lock cap',(0,sign*.023,0),.058,.028,brass,pins,block,axis='Y',hole=PIN,N=8,b=.002)
        turn('Lit stud',(0,sign*.052,0),.037,.012,warm,pins,block,axis='Y',N=24,b=.002)
        travel(block,t0+29,t0+43,(0,sign*3.6,0),[(.7,(0,sign*.157,0))])
# Studio. Absolute positions only on the stage. The cyclorama turns continuously up behind the model.
world=bpy.data.worlds.new('Aquamarine studio');s.world=world;world.use_nodes=True
world.node_tree.nodes['Background'].inputs['Color'].default_value=(.54,.70,.85,1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value=.40
cyc=bpy.data.materials.new('Seamless lightwell');cyc.use_nodes=True
nt=cyc.node_tree;nt.nodes.clear()
def node(ty,pos):
    x=nt.nodes.new(ty);x.location=pos;return x
def ln(a,x,b,y):nt.links.new(a.outputs[x],b.inputs[y])
g=node('ShaderNodeNewGeometry',(-860,0))
# Distance from the turntable center gives a seamless soft radial sweep.
k=node('ShaderNodeVectorMath',(-640,0));k.operation='DISTANCE';k.inputs[1].default_value=(0,0,0);ln(g,'Position',k,0)
mp=node('ShaderNodeMapRange',(-450,0));mp.inputs[1].default_value=0;mp.inputs[2].default_value=41.5;mp.clamp=True;ln(k,'Value',mp,0)
co=node('ShaderNodeValToRGB',(-230,0));ln(mp,0,co,0)
rr=co.color_ramp;rr.interpolation='EASE'
rr.elements[0].color=(*rgb('afc7cc'),1);rr.elements[1].color=(*rgb('296080'),1)
rr.elements.new(.24).color=(*rgb('5c98ad'),1);rr.elements.new(.57).color=(*rgb('458097'),1)
bs=node('ShaderNodeBsdfPrincipled',(110,10));ln(co,0,bs,'Base Color');ln(co,0,bs,'Emission Color')
bs.inputs['Emission Strength'].default_value=.45;bs.inputs['Roughness'].default_value=.68
bs.inputs['Specular IOR Level'].default_value=.21
out=node('ShaderNodeOutputMaterial',(420,0));ln(bs,0,out,'Surface')
# A shallow, circular cove keeps the horizon intact throughout the camera move.
verts=[];faces=[];n=128
profile=[(32,-.003)]+[(32+6*sin(i*pi/40),-.003+6*(1-cos(i*pi/40))) for i in range(1,21)]+[(38,54)]
for rr1,zz in profile:verts.extend([(rr1*cos(j*tau/n),rr1*sin(j*tau/n),zz)for j in range(n)])
faces.append(tuple(range(n)))
for i in range(len(profile)-1):
    for j in range(n):
        q=(j+1)%n
        faces.append((i*n+j,(i+1)*n+j,(i+1)*n+q,i*n+q))
floor=part('Infinity cove',mesh('Cyclorama',verts,faces),(0,0,0),cyc,st)
floor.display_type='WIRE'
for p in floor.data.polygons:p.use_smooth=True
def soft(n,p,target,power,color,dim):
    d=bpy.data.lights.new(n,'AREA');d.energy=power;d.shape='RECTANGLE';d.size=dim[0];d.size_y=dim[1];d.color=color
    return obj(n,d,p,st,rot=(V(target)-V(p)).to_track_quat('-Z','Y'))
soft('North • silk',(-5.6,-5.2,10.1),(0,0,3.3),1330,(1,.882,.733),(5.8,4.1))
soft('Edge • strip',(5.3,2.4,8.1),(0,0,4.1),1510,(.78,.93,1),(2.3,6.75))
soft('Warm kicker',(-3.2,4.55,6.79),(0,0,3.1),1050,(1,.68,.35),(4.8,2.45))
soft('Window card',(3.7,-6.2,5.1),(0,0,3.3),570,(.84,.939,1),(1.6,4.9))
# One tracked perspective camera. All distances denote the target plane height in metres.
cd=bpy.data.cameras.new('58 mm • travelling portrait');cd.sensor_width=36;cd.lens=55;cd.clip_start=.022;cd.clip_end=200
cam=obj('Camera • SH01',cd,(0,-16,5),st);s.camera=cam
cd.passepartout_alpha=1
aim=obj('Gaze • SH01',None,(0,0,3.9),st)
q=cam.constraints.new('TRACK_TO');q.target=aim;q.track_axis='TRACK_NEGATIVE_Z';q.up_axis='UP_Y'
points=[
(1,35,24,2.23,1.26,-.67,.575),
(27,29,26,1.74,1.70,-.815,.545),
(53,21,21,3.39,.67,-.67,1.04),
(85,5,15,5.23,.13,-.13,2.59),
(125,-19,11,6.67,0,.04,2.75),
(154,-36,13,5.36,.18,0,3.40),
(177,-51,15,3.13,.03,-.23,4.39),
(199,-61,14,2.09,0,-.10,4.52),
(228,-45,10,2.45,0,-.33,4.52),
(255,-30,6,4.72,-.44,-.12,4.07),
(292,-15,5,7.51,-.26,0,4.46),
(339,8,7,7.99,.09,0,4.5),
(383,22,6,8.48,0,0,4.39),
(409,22,8,7.68,.03,0,4.94),
(441,13,9,6.90,.03,0,5.33),
(473,3,6,7.26,.07,0,4.39),
(507,-8,5,8.4,0,0,3.97),
(550,-10,5,9.51,0,0,3.77),
(578,-2,4,9.42,0,0,3.79),
(617,14,6,9.58,0,0,3.74),
(651,29,9,9.81,0,0,3.67),
(672,34,10,9.88,0,0,3.65)]
for f,az,el,h,x,y,z in points:
    a,e=radians(az),radians(el)
    v=V((x,y,z));d=h*cd.lens/20.25
    keyed(aim,'location',f,v);keyed(cam,'location',f,v+V((sin(a)*cos(e),-cos(a)*cos(e),sin(e)))*d)
smooth(cam);smooth(aim)
for f,title in [(1,'01  |  Anchors'),(74,'02  |  A-frames'),(181,'03  |  Through axle'),(224,'04  |  Lace'),(344,'05  |  Formed rails'),(407,'06  |  Cabins'),(555,'07  |  60° travel')]:
    s.timeline_markers.new(title,frame=f)
# Bullet seating of four Sculta shoes on the actual platform. The visible part and the
# solved part are one and the same. The box collision hull uses the net contact planes.
rbgroup=group('08   |   Captive vertical slides')
def activate(o):
    bpy.ops.object.select_all(action='DESELECT');bpy.context.view_layer.objects.active=o;o.select_set(True)
def makebody(o,kind):
    activate(o)
    assert bpy.ops.rigidbody.object_add(type=kind)=={'FINISHED'}
    r=o.rigid_body;r.collision_shape='BOX';r.mesh_source='BASE'
    r.use_margin=True;r.collision_margin=.00001;r.friction=.48;r.restitution=.005
    r.use_deactivation=False
    return r
s.frame_set(1)
s.use_gravity=True;s.gravity=(0,0,-9.81)
deck=O['Boarding platform']
makebody(deck,'PASSIVE')
for ix,shoe in enumerate([O['Shoe • '+x] for x in ['RF','LF','LB','RB']]):
    t0=shoe['start_frame'];t1=shoe['arrival_frame']
    begin=t0+1
    seat=V(shoe['seat']);shoe.animation_data_clear()
    shoe.location=seat+V((0,0,2.34))
    shoe['release_frame']=begin;shoe['drop_height_m']=2.34
    shoe['measured_surface']='Sliding along Z. Lower face at Z minus 0.036 m over platform at Z=0.300 m.'
    # The first pose is physically held. The release key hands control to the solver.
    r=makebody(shoe,'ACTIVE');r.mass=9.6;r.linear_damping=.025;r.angular_damping=.12
    r.kinematic=True;r.keyframe_insert('kinematic',frame=1)
    r.keyframe_insert('kinematic',frame=begin-1)
    r.kinematic=False;r.keyframe_insert('kinematic',frame=begin)
    for fc in channels(shoe):
        for kp in fc.keyframe_points:kp.interpolation='CONSTANT'
    g=obj('Guide • '+shoe.name,None,shoe.location,rbgroup,rot=(0,-pi/2,0))
    g.empty_display_type='ARROWS';g.empty_display_size=.15
    bpy.context.view_layer.update();activate(g)
    assert bpy.ops.rigidbody.constraint_add(type='SLIDER')=={'FINISHED'}
    c=g.rigid_body_constraint;c.object1=deck;c.object2=shoe;c.disable_collisions=False
    c.use_limit_lin_x=False;c.use_breaking=False;c.use_override_solver_iterations=True;c.solver_iterations=64
activate(arm);arm.select_set(False);bpy.context.view_layer.objects.active=None
rbworld=s.rigidbody_world;rbworld.substeps_per_frame=32;rbworld.solver_iterations=48
rbworld.time_scale=1;rbworld.use_split_impulse=False
cache=rbworld.point_cache;cache.frame_start=1;cache.frame_end=672
assert not cache.use_disk_cache
s['solver']='Bullet gravity. Four captive feet. 32 substeps/frame, 48 iterations, 64 on slides. 1–672 baked inside this file. No thread or structural simulation.'
s['air']='No smoke in the product shot. Controlled flow study is supplied as a separate scene.'
s.frame_set(1);bpy.context.view_layer.update()
with bpy.context.temp_override(point_cache=cache):
    result=bpy.ops.ptcache.bake(bake=True)
assert 'FINISHED' in result and cache.is_baked
print('BAKED BULLET',cache.info,flush=True)
for f in (1,2,7,11,15,17,18,19,20,23,26,32,38,45,150,672):
    s.frame_set(f)
    print('DROP',f,*(round(O['Shoe • '+code].matrix_world.translation.z,7) for code in ['RF','LF','LB','RB']),flush=True)

# Hide parked components before their flight, including their reflections.
for partname,t0,t1,*_ in arrival:
    if t0<=1 or partname.startswith('Shoe • '):continue
    ob=O[partname]
    for item in [ob]+list(ob.children_recursive):
        if item.type not in {'MESH','CURVE'}:continue
        for prop in ('hide_render','hide_viewport'):
            keyed(item,prop,1,True);keyed(item,prop,t0-1,True);keyed(item,prop,t0,False)
for scr in bpy.data.screens:
    for ar in scr.areas:
        if ar.type=='VIEW_3D':
            sp=ar.spaces.active;sp.overlay.show_overlays=False;sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
            sp.region_3d.view_perspective='CAMERA';sp.region_3d.view_camera_zoom=9;sp.camera=cam
            sp.clip_start=.01;sp.clip_end=300
        for sp in ar.spaces:
            if sp.type=='FILE_BROWSER':
                for key in ('params','asset_params'):
                    u=getattr(sp,key,None)
                    if u and hasattr(u,'directory'):
                        try:u.directory=b'//'
                        except:pass
guide=bpy.data.texts.new('START HERE • TWELVE')
guide.write('''BB-1489 / FW6598
Single shot • 672 frames / 24 fps / 28 s
Four shoes use actual gravity on vertical guides. The baked cache travels inside the file.
Start at frame 1 for assembly. Scrub 555–672 for a 60° trial run.
RIG • Turntable / DRIVE: local Y angle drives the wheel and twelve independent leveling pivots.
Camera • SH01 and Gaze • SH01 can be edited separately. No Python needed to open or render.
Joint OD/ID, clearances, contacts and study notes are in the accompanying technical files.
1 BU = 1 m for this illustrative mechanism. No structural certification or passenger load claim.
''');guide.use_fake_user=True
for k,data in [('seats.csv',[('assembly','start','seated','x','y','z')]+arrival),('path.csv',[('frame','azimuth_deg','elevation_deg','target_height','x','y','z')]+points)]:
    with (ROOT/'02_assets'/k).open('w',newline='',encoding='utf-8-sig') as fp:csv.writer(fp).writerows(data)
bpy.data.orphans_purge(do_recursive=True)
s.frame_set(672);bpy.context.view_layer.update()
def allcheck():
    print('RIG',wheel.matrix_world.to_euler()[:],O['Cabin 00'].matrix_world.to_euler()[:],flush=True)
    assert abs(wheel.matrix_world.to_euler().y-radians(60))<.0001
    assert max(((O['Cabin %02d'%i].matrix_world.to_3x3() @ V((0,0,1)))-V((0,0,1))).length for i in range(12))<1e-5
    assert len([o for o in s.objects if o.type=='CAMERA'])==1
allcheck()
s.frame_set(621);bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT),compress=True,relative_remap=False)
print('BUILT',len(s.objects),'objects',len(arrival),'animated insertions',OUT.stat().st_size,flush=True)
