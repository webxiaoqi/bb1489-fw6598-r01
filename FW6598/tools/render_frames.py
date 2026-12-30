"""Blender 5.3.1 background runner. Writes atomically, resumes verified frames."""
import bpy,sys,os,time,struct,hashlib,ctypes,datetime
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
from verify_png import inspect
opts=sys.argv[sys.argv.index('--')+1:];src,dst,frames,size,samples,threads=opts[:6]
src=Path(src).resolve();dst=Path(dst).resolve();dst.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
sc=bpy.context.scene
sc.render.resolution_percentage=int(size);sc.render.threads_mode='FIXED';sc.render.threads=int(threads)
if int(samples)>0:sc.cycles.samples=int(samples)
sc.render.use_persistent_data=True;sc.render.image_settings.color_depth='16' if int(size)==100 else '8'
if int(size)!=100:
    sc.cycles.adaptive_min_samples=1;sc.cycles.use_adaptive_sampling=False
    sc.cycles.denoising_prefilter='FAST'
    sc.cycles.max_bounces=2
frameset=[]
for interval in frames.split(','):
    t=[int(a) for a in interval.split('-')]
    frameset+=list(range(t[0],t[1]+1,t[2] if len(t)>2 else 1)) if len(t)>1 else [int(t[0])]
def validate(f):
    assert f.is_file()
    with f.open('rb') as fd:
        h=fd.read(26)
        assert h[:8]==b'\x89PNG\r\n\x1a\n'
        assert struct.unpack('>IIBB',h[16:26])==(1920*int(size)//100,1080*int(size)//100,int(sc.render.image_settings.color_depth),2)
        fd.seek(-8,2);assert fd.read(4)==b'IEND'
def log(*m): print('FRAME',datetime.datetime.now().isoformat(timespec='seconds'),*m,flush=True)
guard=ctypes.windll.kernel32.SetThreadExecutionState if os.name=='nt' else None
if guard:guard(0x80000001)
try:
    log('BEGIN',src.name,'frames',len(frameset),'samples',sc.cycles.samples,'percent',size)
    for f in frameset:
        if (dst/'PAUSE_AFTER_FRAME').exists():
            log('PAUSE');break
        assert sc.frame_start<=f<=sc.frame_end
        final=dst/('FW_%04d.png'%f)
        if final.exists():
            validate(final)
            signature,frame_num,meta=inspect(final,(1920*int(size)//100,1080*int(size)//100),int(sc.render.image_settings.color_depth))
            assert frame_num is None or frame_num==f
            continue
        t0=time.perf_counter();sc.frame_set(f)
        tmp=dst/('building_%04d.png'%f);sc.render.filepath=str(tmp)
        bpy.ops.render.render(write_still=True)
        validate(tmp)
        signature,frame_num,meta=inspect(tmp,(1920*int(size)//100,1080*int(size)//100),int(sc.render.image_settings.color_depth),True)
        assert frame_num is None or frame_num==f,(frame_num,f)
        tmp.replace(final)
        log('SAVED',f,round(time.perf_counter()-t0,3),final.stat().st_size)
    log('END')
finally:
    if guard:guard(0x80000000)