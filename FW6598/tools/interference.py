"""Blender 5.3.1. Screen moving assembly envelopes and triangle contacts at each frame.
Contacts include intended fits and joins. This test is not an engineering certification.
"""
from pathlib import Path
import bpy,sys,csv,math,hashlib,collections,json,time,os
from mathutils.bvhtree import BVHTree
import numpy as np
args=sys.argv[sys.argv.index('--')+1:];root=Path(args[0]).resolve();dst=Path(args[1]).resolve();dst.mkdir(exist_ok=True,parents=True)
src=root/'01_project/FW6598.blend'
bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
s=bpy.context.scene;s.frame_set(554);deps=bpy.context.evaluated_depsgraph_get()
groups=[o for o in s.objects if 'arrival_frame' in o]
names=[o.name for o in groups]+['Boarding platform']
t0=np.array([int(o['start_frame']) for o in groups]+[1]);t1=np.array([int(o['arrival_frame']) for o in groups]+[0])
class Cluster:
    def __init__(self,k,ctrl,objs):
        self.k=k;self.ctrl=ctrl;self.names=[];self.vertices=[];self.triangles=[];self.tree=None
        self.inv=np.linalg.inv(np.array(ctrl.matrix_world)) if ctrl else np.eye(4)
        self.ranges=[];self.offset=0;self.ntri=0;self.count=0
        vlist=[];tlist=[]
        for obj in objs:
            if obj.type not in {'MESH','CURVE'}:continue
            cur=obj.evaluated_get(deps);me=cur.to_mesh()
            me.calc_loop_triangles()
            if not me.loop_triangles:cur.to_mesh_clear();continue
            vs=np.empty(3*len(me.vertices),np.float32);tri=np.empty(3*len(me.loop_triangles),np.int32)
            me.vertices.foreach_get('co',vs);me.loop_triangles.foreach_get('vertices',tri)
            mat=self.inv@np.array(obj.matrix_world)
            vlist.append(vs.reshape(-1,3)@mat[:3,:3].T+mat[:3,3])
            tlist.append(tri.reshape(-1,3)+self.offset)
            self.offset+=len(me.vertices); self.ntri+=len(me.loop_triangles);self.ranges.append(self.ntri)
            self.names.append(obj.name);cur.to_mesh_clear()
        self.vertices=np.concatenate(vlist)
        self.triangles=np.concatenate(tlist).tolist();self.last=None
        self.anchor=np.array([self.vertices.min(0),self.vertices.max(0)])
        self.middle=self.anchor.mean(axis=0);self.rads=self.anchor[1]-self.middle
        self.update()
    def update(self):
        m=np.array(self.ctrl.matrix_world) if self.ctrl else np.eye(4)
        if self.last is not None and np.array_equal(self.last,m):return
        self.last=m
        cen=m[:3,:3]@self.middle+m[:3,3];dist=np.abs(m[:3,:3])@self.rads
        self.low=cen-dist;self.high=cen+dist;self.tree=None
    def treeOf(self):
        if self.tree is None:
            w=self.vertices@self.last[:3,:3].T+self.last[:3,3]
            self.tree=BVHTree.FromPolygons(w.tolist(),self.triangles,all_triangles=True)
        return self.tree
    def label(self,num):
        import bisect
        return self.names[bisect.bisect_right(self.ranges,num)]
cells=[]
for k,o in enumerate(groups):
    cells.append(Cluster(k,o,[o]+list(o.children_recursive)))
cells.append(Cluster(len(cells),None,next(c for c in bpy.data.collections if c.name.startswith('01   |')).objects))
wheel=s.objects['Wheel'];rot=np.array([(o.parent==wheel) for o in groups]+[False])
swing=np.array([x.startswith('Cabin ') for x in names])
print('START',len(cells),sum(c.ntri for c in cells),'triangles',flush=True)
def examine(f,ids,rotmode=False,allpairs=False):
    global candidates
    s.frame_set(f)
    for j in ids:cells[j].update()
    for j in np.nonzero(t1==f-1)[0]:cells[j].update()
    lo=np.array([c.low for c in cells]);hi=np.array([c.high for c in cells])
    use=t0<=f;done=set()
    for j in ids:
        mask=use & (lo<hi[j]-0.00015).all(1)&(hi>lo[j]+0.00015).all(1)
        if rotmode:mask &= ((~rot)|(swing!=swing[j]))
        for k in np.nonzero(mask)[0]:
            if k==j or (k,j) in done:continue
            done.add((j,k));candidates+=1
            ca=cells[j];cb=cells[k]
            hits=ca.treeOf().overlap(cb.treeOf())
            if not hits:continue
            if j>k: ca,cb=cb,ca
            i=ca.k;l=cb.k
            pairs=set()
            for u,v in hits:
                if j>k:u,v=v,u
                pairs.add((ca.label(u),cb.label(v)))
            if allpairs:
                final[(i,l)]=pairs
            elif rotmode:
                spinning[(i,l)].append((f,len(hits),pairs))
            else:
                touched[(i,l)].append((f,len(hits),pairs))
candidates=0;final={};touched=collections.defaultdict(list);spinning=collections.defaultdict(list)
examine(554,range(len(cells)),allpairs=True)
for f in range(1,555):
    ids=np.nonzero((t0<=f)&(t1>=f))[0]
    if len(ids):examine(f,ids)
    if f%80==0:print('FRAME',f,'contacts',len(touched),flush=True)
for f in range(555,673):
    examine(f,np.nonzero(rot)[0],rotmode=True)
    if f%30==0:print('FRAME',f,'rotor vs fixed',len(spinning),flush=True)
def show(pair):return [names[i] for i in pair]
def details(d):
    out=[]
    for pair,events in sorted(d.items()):
        parts=set().union(*(a[2] for a in events))
        extra=parts-final.get(pair,set())
        out.append(dict(group=show(pair),first=events[0][0],last=events[-1][0],n=len(events),first_delta=int(max(t1[i] for i in pair)-events[0][0]),largest=max(a[1] for a in events),final_pair=pair in final,arriving_only=sorted(extra),pieces=sorted(parts)))
    return out
report={'project_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'groups_including_deck':len(cells),'broadphase_candidates':candidates,'frames_assembly':[1,554],'frames_drive':[555,672],
'final':[dict(group=show(p),pieces=sorted(x)) for p,x in sorted(final.items())],'moving':details(touched),'drive':details(spinning)}
(dst/'triangle.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
with (dst/'triangle.csv').open('w',encoding='utf-8-sig',newline='') as fp:
    w=csv.writer(fp);w.writerow(['period','left','right','frame','triangle_pairs','piece_pairs','new_piece_pairs'])
    for period,ht in [('assembly',touched),('drive',spinning)]:
        for p,events in sorted(ht.items()):
            for f,n,parts in events:w.writerow([period,*show(p),f,n,len(parts),len(parts-final.get(p,set()))])
print('SUMMARY',len(final),len(touched),len(spinning),sum(len(r['arriving_only'])>0 for r in report['moving']),flush=True)
