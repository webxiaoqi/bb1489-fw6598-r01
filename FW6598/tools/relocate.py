"""Relocate both projects and all required external dependencies. The source remains unchanged.
Python 3.10+, set BLENDER_EXE or add Blender 5.3.1 to PATH.
python tools/relocate.py NEW_FOLDER [--threads 8] [--audit-only]
python tools/relocate.py NEW_FOLDER --resume [--threads 8]
A new user profile, factory preferences, disabled auto-execution and renamed projects are used.
"""
from pathlib import Path
import os,sys,argparse,json,csv,shutil,tempfile,subprocess,hashlib,math
if not __debug__:raise SystemExit('Run without -O')
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent;root=here.parent
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('folder',type=Path);p.add_argument('--threads',type=int,default=8)
p.add_argument('--audit-only',action='store_true');p.add_argument('--resume',action='store_true')
opt=p.parse_args();b=opt.folder.resolve()
if b==root or root in b.parents or b in root.parents:raise SystemExit('Use an independent destination')
if not 1<=opt.threads<=256:raise SystemExit('Invalid thread count')
bl=os.environ.get('BLENDER_EXE') or shutil.which('blender')
if not bl or not Path(bl).is_file():raise SystemExit('Set BLENDER_EXE or add Blender to PATH')
bl=str(Path(bl).resolve())
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def get(path):return json.loads(path.read_text(encoding='utf8'))
def put(path,v):path.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def data(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
items={'SH01':('FW6598.blend','A_moved.blend',[1,336,672]),'FLOW':('FW6598_flow.blend','B_moved.blend',[1,48,96])}
plan={root/'01_project'/i[0]:Path('01_project')/i[1] for i in items.values()}
for f in (root/'03_cache/air').rglob('*'):
    if f.is_file() and f.suffix.lower() in {'.vdb','.uni'}:plan[f]=f.relative_to(root)
assert len(plan)==194
marker=b/'validation-copy.json'
src={dst.as_posix():digest(orig) for orig,dst in plan.items()}
if opt.resume:
    if not marker.is_file() or get(marker)!=src:raise SystemExit('The folder does not match this project')
else:
    if b.exists() and any(b.iterdir()):raise SystemExit('Select a new empty folder')
    b.mkdir(parents=True,exist_ok=True)
    for orig,dst in plan.items():
        f=b/dst;f.parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(orig,f)
    put(marker,src)
for rel,sha in src.items():
    f=b/rel
    assert f.resolve().is_relative_to(b) and digest(f)==sha,rel
audit=b/'audit';audit.mkdir(exist_ok=True);ref=root/'08_preview/checks'
keep={'SYSTEMROOT','WINDIR','PROGRAMDATA','PROGRAMFILES','PROGRAMFILES(X86)','COMMONPROGRAMFILES','SYSTEMDRIVE','NUMBER_OF_PROCESSORS','PROCESSOR_ARCHITECTURE','PROCESSOR_IDENTIFIER','COMSPEC','PATHEXT','LANG','LC_ALL'}
def run(script,*args):
    with tempfile.TemporaryDirectory(dir=b) as td:
        env={k:v for k,v in os.environ.items() if k.upper() in keep}
        env.update(HOME=td,USERPROFILE=td,TEMP=td,TMP=td,TMPDIR=td,APPDATA=td,LOCALAPPDATA=td,USERNAME='review',PYTHONUTF8='1',BLENDER_USER_CONFIG=str(Path(td)/'fresh'),BLENDER_USER_SCRIPTS=str(Path(td)/'empty'))
        if os.name=='nt':
            w=Path(os.environ['WINDIR'])
            env['PATH']=os.pathsep.join([str(w/'System32'),str(w)])
        else:env['PATH']=os.defpath
        command=[bl,'-b','--factory-startup','--disable-autoexec','-t',str(opt.threads),'--python-exit-code','2','-P',str(here/script),'--',*(str(z) for z in args)]
        subprocess.run(command,check=True,cwd=b,env=env)
if not (opt.resume and (audit/'relocated.json').exists()):
    run('audit_rigid.py',b,audit,'--file',items['SH01'][1],'--no-control')
    run('audit_flow.py',b,audit,'--file',items['FLOW'][1])
rig=get(audit/'rigid_check.json');air=get(audit/'flow_check.json')
assert rig['version']==air['blender']=='5.3.1' and rig['baked'] and air['baked']
assert rig['sha256']==air['main_sha256']==src['01_project/'+items['SH01'][1]]
assert air['project_sha256']==src['01_project/'+items['FLOW'][1]]
m=data(audit/'rigid_motion.csv');r=data(ref/'rigid_motion.csv');assert len(m)==len(r)==2688
pairs=list(zip(m,r))
assert all((x['frame'],x['part'],x['animated_hold'])==(y['frame'],y['part'],y['animated_hold']) for x,y in pairs)
err=max(abs(float(x[z])-float(y[z]))for x,y in pairs for z in ('origin_x_m','origin_y_m','origin_z_m'))
assert math.isfinite(err) and err<1e-5
a=data(audit/'flow_fields.csv');s=data(ref/'flow_fields.csv');assert len(a)==len(s)==96
matched=sum((x['frame'],x['density_f32_sha256'])==(y['frame'],y['density_f32_sha256'])for x,y in zip(a,s))
assert matched==96 and air['missing_paths']==0 and air['external_libraries']==0
res={'blender':air['blender'],'fresh_preferences':True,'auto_execution':False,'changed_project_names':True,'copies':{tag:{'filename':t[1],'source_sha256':src['01_project/'+t[1]]} for tag,t in items.items()},'production_files_verified':len(src),'rigid_samples':len(m),'max_coordinate_delta_m':err,'matching_gas_frames':matched,'external_libraries':0,'flow_missing_paths':air['missing_paths'],'rendered':{}}
put(audit/'relocated.json',res)
print('RELOCATION DATA OK',len(src),len(m),matched,flush=True)
if not opt.audit_only:
    from verify_png import inspect
    for tag,(_,fn,frames) in items.items():
        dst=b/'rerender'/tag
        run('render_frames.py',b/'01_project'/fn,dst,','.join(map(str,frames)),100,8,opt.threads)
        for n in frames:
            actual=dst/('FW_%04d.png'%n)
            idat,num,info=inspect(actual)
            assert num==n
        res['rendered'][tag]=frames
        put(audit/'relocated.json',res)
    print('RELOCATION RENDER OK',res['rendered'],flush=True)
for rel,sha in src.items():assert digest(b/rel)==sha
