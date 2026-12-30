"""Offline inventory check for FW6598, Python 3.10+ standard library. No file writes."""
from pathlib import Path, PurePosixPath
import hashlib,sys,re,csv,json
if not __debug__:raise SystemExit("Please run this verifier without -O")
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools'))
from verify_png import inspect
def need(x,label):
    if not x:raise ValueError('Check failed: '+str(label))
def safe(rel):
    p=PurePosixPath(rel)
    need(p.as_posix()==rel and '\\' not in rel and ':'not in rel and not p.is_absolute() and '..' not in p.parts,rel)
    dst=root/rel
    need(dst.resolve().is_relative_to(root) and not dst.is_symlink() and dst.is_file(),rel)
    return dst
def hashfile(p):
    h=hashlib.sha256()
    with p.open('rb') as fp:
        for block in iter(lambda:fp.read(1048576),b''):h.update(block)
    return h.hexdigest()
def table(p):
    with safe(p).open('r',encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f))
def readj(rel):return json.loads(safe(rel).read_text(encoding='utf8'))
def verify():
    ledger={};size=0
    for ln in safe('SHA256SUMS.txt').read_text(encoding='utf8').splitlines():
        need(re.fullmatch('[0-9a-f]{64}  .+',ln),'malformed ledger')
        sha,name=ln[:64],ln[66:];need(name not in ledger and name!='SHA256SUMS.txt',name)
        ledger[name]=sha
    j=readj('manifest.json')
    need(j['project']=='FW6598' and j['order_id']==6598 and j['blender_version']=='5.3.1','project identity')
    need(j['billable_seconds']==28 and j['duration_seconds']==28 and j['fps']==24,'timing')
    files={v['path']:v for v in j['files']}
    need(len(files)==len(j['files']) and set(ledger)==set(files)|{'manifest.json'},'manifest vs ledger')
    need(sum(x['bytes']for x in files.values())==j['indexed_bytes'] and j['indexed_files']==len(files),'inventory totals')
    for index,(name,sha)in enumerate(ledger.items(),1):
        path=safe(name);bytes_=path.stat().st_size
        need(bytes_>0 and hashfile(path)==sha,name)
        if name in files:need(files[name]['bytes']==bytes_ and files[name]['sha256']==sha,'manifest '+name)
        size+=bytes_
        if index%200==0:print('Verified',index,'files',flush=True)
    for d in ('01_project','02_assets','03_cache','04_render','05_edit','06_audio','07_output','08_preview'):
        need(any(n.startswith(d+'/') for n in ledger),d)
    need(len([k for k in ledger if k.endswith('.blend')])==2,'two Blender projects')
    need(not any(Path(v).suffix.lower() in ('.blend1','.blend2','.blend@','.bak','.tmp','.partial','.pyc','.pdb','.pdf') for v in ledger),'backup or private document')
    shots=table('shotlist.csv');need([s['shot']for s in shots]==['SH01','FLOW'],'two shot records')
    need(sum(int(s['billable_seconds'])for s in shots)==28,'billable seconds')
    need([(i['id'],i['frames'])for i in j['shots']]==[('SH01',672),('FLOW',96)],'manifest shots')
    proof='08_preview/checks/'
    match=readj(proof+'same_frame.json')
    for s,count,shot in zip(shots,[672,96],j['shots']):
        tag=s['shot'];prefix='04_render/'+tag+'/'
        need([int(s[k])for k in ('start','end','frames','fps','seconds')]==[1,count,count,24,count//24],tag+' timing')
        for key in ['source','output','preview','contact','same_frame']:
            need(s[key] in ledger and s[key]==shot[key],key)
        native=readj(proof+'native_'+tag+'.json')
        need(native['sha256']==ledger[s['source']]==shot['source_sha256'] and native['camera']==s['camera'] and native['resolution']==[1920,1080] and native['depth']==16 and native['samples']==8,tag+' native scene')
        need(not native['libraries'] and not native['required_addons'] and not native['missing_materials'] and not native['external_fonts'],tag+' dependencies')
        need(not any(native['orphan_counts'].values()) and not native['mesh_validation_repairs'],tag+' data blocks')
        need([r['frame']for r in match['frames'][tag]]==[1,count//2,count],tag+' render comparison')
        need(match['relocation']['copies'][tag]['source_sha256']==native['sha256'],'relocated '+tag)
        media=readj(proof+tag+'_media.json')
        for key,where,w,h in [('full','output',1920,1080),('preview','preview',960,540)]:
            v=media[key]
            need(ledger[s[where]]==v['sha256'] and v['width']==w and v['height']==h and v['audio_streams']==0 and v['frame_pts_checked']==count and v['r_frame_rate']=='24/1',tag+' '+key)
        need(media['monitoring']['frames']==count and not media['monitoring']['uniform_or_blank'],tag+' decoded sequence')
        need(len([x for x in ledger if x.startswith(prefix)])==count,tag+' frame count')
        flist=table(proof+tag+'_frames.csv');need(len(flist)==count,tag+' inventory')
        streams=set()
        for i,row in enumerate(flist,1):
            fn=s['render']%i;path=safe(fn)
            need(fn.startswith(prefix) and row['file']==path.name and int(row['number'])==i and row['sha256']==ledger[fn] and int(row['bytes'])==path.stat().st_size,fn)
            stream,frame,meta=inspect(path)
            need(frame==i and stream==row['idat_sha256'] and stream not in streams,fn+' sequence')
            need(int(meta['cycles.ViewLayer.samples'])==8 and meta['Camera']==s['camera'],fn+' camera')
            streams.add(stream)
        print(tag,'OK',count,'RGB16 frames, 1920 x 1080, 24 fps',flush=True)
    for ext in ['.vdb','.uni']:
        need(len([n for n in ledger if n.startswith('03_cache/air/') and n.endswith(ext)])==96,ext)
    m=readj(proof+'motion.json');r=readj(proof+'rigid_check.json');a=readj(proof+'flow_check.json')
    need(m['main_sha256']==r['sha256']==a['main_sha256']==ledger[shots[0]['source']],'main source')
    need(a['project_sha256']==ledger[shots[1]['source']],'flow source')
    need(m['frames']==672 and m['checked_placements']==149 and m['shaft_contact_checks']==2532 and m['max_offset']<.00001 and m['min_overlap']>0 and m['minimum_above_trim']>0 and not m['missing_paths'],'contact geometry')
    need(len(table(proof+'contact.csv'))==2532 and len(table(proof+'clearance.csv'))==1596 and len(table('02_assets/motions.csv'))==149,'motion records')
    need(r['baked'] and r['cache']==[1,672] and r['rows']==2688 and r['control']['rebake_readings']==2688,'rigid cache')
    need(a['baked'] and a['frames_read']==96 and a['unique_fields']==96 and a['control']['distinct_density_frames']>0,'air field')
    vdb=readj(proof+'openvdb.json')
    need(vdb['exact_f32_density_matches']==96 and vdb['grids_read']==480,'OpenVDB readback')
    for row in table(proof+'openvdb.csv'):
        need(ledger['03_cache/air/data/'+row['file']]==row['sha256'],'OpenVDB cache digest')
    need(len(table('02_assets/rights/third_party.csv'))==0,'material BOM')
    parts=table('02_assets/sculta_parts.csv')
    need(len(parts)==4 and sum(int(k['instances'])for k in parts)==32,'Sculta models')
    for item in parts:
        for field in ['obj','recipe']:need(ledger[item[field]]==item[field+'_sha256'],item[field])
    extras=[f.relative_to(root).as_posix()for f in root.rglob('*') if f.is_file()and f.name!='SHA256SUMS.txt' and f.relative_to(root).as_posix()not in ledger]
    print('PASS',len(ledger),'files and',size,'bytes match the ledger. 2 Blender files, 768 renders, 96 VDB + 96 UNI. Main film: 672/24 = 28 s. Study: 4 s, excluded from billing.')
    if extras:print('Additional local files ignored:',len(extras))
if __name__=='__main__':verify()
