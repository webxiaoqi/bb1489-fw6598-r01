"""Check frames after relocation. Python 3.10+, FFmpeg on PATH.
python tools/compare_frames.py FOLDER_FROM_RELOCATE NEW_OUTPUT
Rows on each check image: released frames above the matching fresh renders.
Metrics use the original RGB16 channels, never the scaled sheet or the H.264 video.
"""
from pathlib import Path
import sys,subprocess,hashlib,json,csv,array,math,os
if not __debug__:raise SystemExit('Run without -O')
sys.dont_write_bytecode=True
from verify_png import inspect
root=Path(__file__).resolve().parents[1]
def unpack(p):
    b=subprocess.check_output(['ffmpeg','-nostdin','-hide_banner','-v','error','-threads','1','-xerror','-i',str(p),'-vframes','1','-pix_fmt','rgb48le','-f','rawvideo','pipe:1'])
    if len(b)!=1920*1080*6:raise ValueError(p.name)
    return b
def compare(p,q,i):
    h,j,t=inspect(p);k,y,u=inspect(q)
    assert i==j==y and t.get('Camera')==u.get('Camera')
    assert t['cycles.ViewLayer.samples']==u['cycles.ViewLayer.samples']=='8'
    a=unpack(p);b=unpack(q);peak=total=changed=squares=0
    if a!=b:
        x=array.array('H',a);z=array.array('H',b)
        if sys.byteorder!='little':x.byteswap();z.byteswap()
        for m,n in zip(x,z):
            if m!=n:
                v=abs(m-n);peak=max(peak,v);total+=v;changed+=1;squares+=v*v
    L=1920*1080*3
    return dict(frame=i,rgb16_identical=a==b,reference_sha256=hashlib.sha256(a).hexdigest(),reopened_sha256=hashlib.sha256(b).hexdigest(),max_abs=peak,mean_abs=total/L,rmse=math.sqrt(squares/L),different_channels=changed,total_channels=L)
def grid(files,dst):
    assert len(files)==6
    args=['ffmpeg','-v','error','-nostdin','-hide_banner','-n','-filter_complex_threads','2']
    for p in files:args+=['-threads','1','-i',str(p)]
    graph=['[%d:v]scale=640:360:flags=lanczos,format=rgb24[o%d]'%(i,i) for i in range(6)]
    graph+=['[o0][o1][o2][o3][o4][o5]xstack=inputs=6:layout=0_0|646_0|1292_0|0_373|646_373|1292_373:fill=0x0c2837,pad=1944:745:6:6:color=0x0c2837[v]']
    args+=['-filter_complex',';'.join(graph),'-map','[v]','-map_metadata','-1','-frames:v','1','-threads','1',str(dst)]
    subprocess.run(args,check=True)
if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit(__doc__)
    b,dst=map(lambda z:Path(z).resolve(),sys.argv[1:])
    if dst==root or root in dst.parents or dst==b:raise SystemExit('Choose a new folder outside the project')
    log=json.loads((b/'audit/relocated.json').read_text(encoding='utf8'))
    if dst.exists() and any(dst.iterdir()):raise SystemExit('Choose an empty folder')
    dst.mkdir(parents=True,exist_ok=True)
    result={'method':'FFmpeg, raw RGB48 little-endian samples. All RGB channels at native 1920 x 1080. 0 to 65535 per channel. Rows on each sheet are original then reopened. Exact identity may vary on other hardware.','relocation':log,'frames':{}}
    for tag,samples in [('SH01',[1,336,672]),('FLOW',[1,48,96])]:
        assert log['rendered'][tag]==samples
        frames=lambda loc:[loc/tag/('FW_%04d.png'%i)for i in samples]
        a=frames(root/'04_render');z=frames(b/'rerender')
        result['frames'][tag]=[compare(p,q,i)for p,q,i in zip(a,z,samples)]
        grid(a+z,dst/(tag+'_check.png'))
    (dst/'same_frame.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    for tag,lst in result['frames'].items():
        print(tag,[(r['frame'],r['rgb16_identical'],r['max_abs'],round(r['mean_abs'],6))for r in lst])
    if not all(t['rgb16_identical']for lst in result['frames'].values()for t in lst):
        print('REVIEW: pixel differences detected. Inspect the corresponding frames and same_frame.json.');sys.exit(3)
    print('All 6 source and reopened frames are RGB16-identical.')
