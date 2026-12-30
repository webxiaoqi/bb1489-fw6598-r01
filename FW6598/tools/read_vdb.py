"""Optional independent read-back using the OpenVDB module included in the production build.
Run with Blender 5.3.1: blender -b --factory-startup --disable-autoexec --python-exit-code 2 -P tools/read_vdb.py -- ../FW_vdb_test
No changes to caches or projects. Field comparison uses the x-fastest layout of Blender's density_grid.
"""
from pathlib import Path
import sys,json,csv,hashlib,math
import numpy as np
import openvdb
root=Path(__file__).resolve().parents[1]
dest=Path(sys.argv[sys.argv.index('--')+1]).resolve()
if dest==root or root in dest.parents or (dest.exists() and any(dest.iterdir())):raise ValueError('Select an empty folder outside the project.')
dest.mkdir(exist_ok=True,parents=True)
if not __debug__:raise RuntimeError("Checks disabled")
checks=root/'08_preview'/'checks'
with (checks/'flow_fields.csv').open(encoding='utf-8-sig',newline='')as f:ref=list(csv.DictReader(f))
assert len(ref)==96
stats=[];names={'density','velocity','temperature','shadow','flame'}
keys={'class','file_base_resolution','file_bbox_max','file_bbox_min','file_compression','file_mem_bytes','file_voxel_count','file_voxel_size','is_saved_as_half_float','name'}
meta_values={};seen=set()
for i,r in enumerate(ref,1):
    assert int(r['frame'])==i
    p=root/'03_cache/air/data'/('fluid_data_%04d.vdb'%i)
    grids,file_meta=openvdb.readAll(str(p))
    assert not file_meta
    assert len(grids)==5 and {g.name for g in grids}==names
    match=None;v=0
    for g in grids:
        m=g.metadata
        assert set(m)==keys and m['name']==g.name and g.valueTypeName==('vec3s'if g.name=='velocity'else 'float')
        for k,val in m.items():
            if isinstance(val,str):meta_values.setdefault(k,set()).add(val)
        nx,ny,nz=m['file_base_resolution']
        assert (nx,ny,nz)==(112,48,56) and int(m['file_voxel_count'])==g.activeVoxelCount()
        arr=np.zeros((nx,ny,nz,3)if g.name=='velocity'else(nx,ny,nz),dtype=np.float32)
        g.copyToArray(arr)
        assert np.isfinite(arr).all()
        if g.name=='velocity':
            v=float(np.max(np.abs(arr)))
        if g.name!='density':continue
        d=arr.transpose(2,1,0).copy(order='C')
        sha=hashlib.sha256(d.tobytes()).hexdigest()
        match=sha==r['density_f32_sha256']
        err=abs(float(np.sum(d,dtype=np.float64))-float(r['density_sum']))
        assert err<1e-5 and int(np.sum(d>1e-5))==int(r['cells_over_1e-5']) and float(np.max(d))==float(r['max_density']),(i,err)
        seen.add(sha)
    assert v>0 and match,(i,v,match)
    stats.append([i,p.name,p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest(),len(grids),sha,match,err,v])
    if i%24==0:print('READ',i,'OK',flush=True)
assert len(seen)==96
with (dest/'openvdb.csv').open('w',encoding='utf-8-sig',newline='')as f:
    w=csv.writer(f);w.writerow(['frame','file','bytes','sha256','grids','density_f32_sha256','matches_blender','abs_sum_delta','max_abs_velocity_component_in_cache_units']);w.writerows(stats)
result=dict(vdb_files=len(stats),grids_read=5*len(stats),fields=sorted(names),density_resolution=[112,48,56],exact_f32_density_matches=sum(1 for s in stats if s[6]),max_sum_error=max(r[7]for r in stats),numeric_checks='All five fields read. All sampled components finite. Nonzero velocity samples in all 96 frames.',global_metadata_entries=0,grid_metadata_keys=sorted(keys),text_grid_metadata={k:sorted(v)for k,v in meta_values.items()})
(dest/'openvdb.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
print('OpenVDB OK',len(stats),flush=True)
