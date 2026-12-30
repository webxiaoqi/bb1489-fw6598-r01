"""Recreate the silent videos and head/middle/tail review sheets directly from the provided PNG sequences.
Python 3.10+ with FFmpeg and ffprobe on PATH. Run: python 05_edit/encode.py NEW_EMPTY_FOLDER
No external post-production or retiming. Use the source sRGB transfer, BT.709 primaries and a BT.709 YUV matrix. Nominal grid 24/1 throughout.
"""
from pathlib import Path
import subprocess,sys,json,struct,csv,os,hashlib,re,math,statistics
root=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True;sys.path.insert(0,str(root/'tools'))
from verify_png import inspect
def stamp(d,key,val):d[key]=val;return val
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(2**20),b''):h.update(block)
    return h.hexdigest()
def run(a):subprocess.run(a,check=True)
def table(p,h,items):
    with p.open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp);w.writerow(h);w.writerows(items)
def safe(p):p.parent.mkdir(parents=True,exist_ok=True);return p
def write(p,data):safe(p).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def source(folder,start=1):
    return ['ffmpeg','-hide_banner','-nostdin','-v','error','-threads','3','-filter_threads','2','-n','-xerror','-framerate','24','-start_number',str(start),'-i',str(folder/'FW_%04d.png'),'-map_metadata','-1','-map_chapters','-1','-an','-sn']
def metadata(movie,wh,n):
    data=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_entries','stream=codec_type,codec_name,width,height,r_frame_rate,avg_frame_rate,duration,nb_read_frames,color_space,pix_fmt,color_transfer,color_primaries,color_range:format_tags=title','-of','json',str(movie)]))
    assert len(data['streams'])==1
    v=data['streams'][0]
    assert v['codec_type']=='video' and v['codec_name']=='h264'
    assert (v['width'],v['height'])==tuple(wh)
    assert v['color_space']==v['color_primaries']=='bt709' and v['color_transfer']=='iec61966-2-1' and v['pix_fmt']=='yuv420p' and v['color_range']=='tv'
    assert v['r_frame_rate']==v['avg_frame_rate']=='24/1' and int(v['nb_read_frames'])==n and abs(float(v['duration'])-n/24)<1.e-6
    raw=subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','frame=best_effort_timestamp_time','-of','csv=p=0',str(movie)],text=True)
    pts=[float(line.split(',')[0]) for line in raw.splitlines() if re.match(r'^-?\d',line)]
    assert len(pts)==n and max(abs(v-i/24) for i,v in enumerate(pts))<=1.e-6
    v['sha256']=digest(movie);v['bytes']=movie.stat().st_size;v['frame_pts_checked']=n;v['audio_streams']=0
    return v
def video(folder,movie,n,wh=(1920,1080),crf=14,title='BB-1489 / FW6598',start=1):
    if movie.exists():raise FileExistsError(movie)
    safe(movie)
    tmp=movie.with_name(movie.stem+'.building.mp4')
    vf='scale=%d:%d:in_range=full:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,format=yuv420p,setsar=1'%wh
    cmd=source(folder,start)+['-vf',vf,'-frames:v',str(n),'-c:v','libx264','-profile:v','high','-preset','medium','-threads','4','-crf',str(crf),'-g','48','-keyint_min','24','-colorspace','bt709','-color_primaries','bt709','-color_trc','iec61966-2-1','-color_range','tv','-movflags','+faststart','-metadata','title='+title,str(tmp)]
    print('ENCODE',movie.name,n,wh,flush=True);run(cmd)
    info=metadata(tmp,wh,n)
    tmp.replace(movie)
    return info
def checkframes(folder,n,wh=(1920,1080),depth=16,clean=False):
    names=sorted(folder.glob('FW_*.png'))
    assert len(names)==n,(len(names),n)
    data=[];perms=set()
    for i,p in enumerate(names,1):
        assert p.name=='FW_%04d.png'%i
        stream,f,meta=inspect(p,wh,depth,strip=clean)
        assert f==i,(f,i)
        if depth==16:assert int(meta['cycles.ViewLayer.samples'])==8
        data.append((i,p.name,p.stat().st_size,digest(p),stream,meta.get('Camera',''),meta.get('cycles.ViewLayer.samples','')))
        perms.add(stream)
        if i%144==0:print('FRAME CHECK',i,flush=True)
    assert len(perms)==n,('duplicate image streams',n-len(perms))
    return data
def report(movie,csvpath):
    # Analyze decoded pictures at a fixed diagnostic scale. This is a content continuity screen.
    w,h=128,72;l=w*h;cmd=['ffmpeg','-nostdin','-v','error','-xerror','-threads','3','-filter_threads','2','-i',str(movie),'-an','-vf','scale=128:72:flags=area,format=gray','-f','rawvideo','-pix_fmt','gray','-']
    buf=subprocess.check_output(cmd);assert len(buf)%l==0 and len(buf)>0
    prev=None;rows=[]
    for k in range(0,len(buf),l):
        cur=buf[k:k+l]
        avg=sum(cur)/l;std=(max(0,sum(v*v for v in cur)/l-avg**2))**.5
        mad=sum(abs(a-b) for a,b in zip(cur,prev))/l if prev is not None else 0.0
        rows.append((1+k//l,avg,std,mad));prev=cur
    table(safe(csvpath),['frame','mean_luma','stddev_luma','previous_mean_abs_luma_delta'],rows)
    delta=[q[-1] for q in rows[1:]];peak=max(delta);peaks=sorted(rows[1:],key=lambda r:r[3],reverse=True)[:10]
    black=[r[0]for r in rows if r[2]<1 or r[1]<1 or r[1]>254]
    duplicate=[r[0]for r in rows[1:] if r[-1]==0]
    return {'frames':len(rows),'uniform_or_blank':black,'repeated_lowres_frames':duplicate,'peak_delta':peak,'median_delta':statistics.median(delta),'highest_change_frames':[r[0]for r in peaks],'range_mean':[min(q[1]for q in rows),max(q[1]for q in rows)],'method':'Every decoded frame, grayscale area samples 128 x 72. Differences are a review aid, not a geometric tolerance.'}
def sheet(folder,out,frames,width=512,columns=3):
    safe(out);height=width*9//16
    selection='+'.join('eq(n,%d)'%(n-1)for n in frames)
    filt=f"select='{selection}',scale={width}:{height}:flags=lanczos,format=rgb24,tile={columns}x{math.ceil(len(frames)/columns)}:padding=5:margin=5:color=0x0c2837"
    run(source(folder)+['-vf',filt,'-frames:v','1','-threads','1',str(out)])
if __name__=='__main__':
    import argparse
    if not __debug__:
        raise SystemExit('Run with normal Python checks enabled (omit -O).')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path,help='New empty output folder')
    parser.add_argument('--shot',choices=('SH01','FLOW'),help='Only encode the selected sequence. By default encode both.')
    parser.add_argument('--existing-project',action='store_true',help='Add missing deliverables to an existing folder without replacing movies.')
    args=parser.parse_args()
    out=args.output.resolve()
    if out.exists() and any(out.iterdir()) and not args.existing_project:
        raise FileExistsError('Choose an empty output folder')
    for tag,n,title in [('SH01',672,'BB-1489 / TWELVE / 28 s'),('FLOW',96,'BB-1489 / Crosswind study / supplementary')]:
        if args.shot and tag!=args.shot:
            continue
        folder=root/'04_render'/tag;checks=out/'08_preview/checks';checks.mkdir(exist_ok=True,parents=True)
        mp4='FW6598_1080p24.mp4' if tag=='SH01' else 'FW6598_FLOW_study_1080p24.mp4'
        path=out/'07_output'/mp4 if tag=='SH01' else out/'08_preview/study'/mp4
        low=out/'08_preview/shots'/(tag+'_review.mp4')
        for dest in [path,low,out/'08_preview/shots'/(tag+'_contact.png'),checks/(tag+'_media.json'),checks/(tag+'_frames.csv'),checks/(tag+'_luma.csv')]:
            if dest.exists():
                raise FileExistsError(dest)
        data=checkframes(folder,n)
        table(checks/(tag+'_frames.csv'),['number','file','bytes','sha256','idat_sha256','camera','sample_limit'],data)
        media={'full':video(folder,path,n,title=title),'preview':video(folder,low,n,(960,540),22,title+' / review')}
        media['monitoring']=report(path,checks/(tag+'_luma.csv'))
        assert media['monitoring']['frames']==n and not media['monitoring']['uniform_or_blank']
        sheet(folder,out/'08_preview/shots'/(tag+'_contact.png'),[1,n//2,n],640)
        write(checks/(tag+'_media.json'),media)
        print('MEDIA OK',tag,media['full']['sha256'],flush=True)
