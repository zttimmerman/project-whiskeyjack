"""Helmet trial B: does the helmet cut into the body in the shipped clips? Reads dump_head_poses.gd's JSON.

    Blender --background --factory-startup --python scripts/tools/trials/helmet_b/check_clearance.py -- <poses.json>

Skins line_soldier.glb, carries the helmet on the Head joint and counts the triangle pairs that cross (0 = clear).
"""

import json
import math
from collections import Counter
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
NAMES={'pelvis':'Hips','spine_01':'Spine','spine_02':'Chest','spine_03':'UpperChest','neck_01':'Neck','Head':'Head','root':'Root'}
for s,L in (('l','Left'),('r','Right')):
    NAMES.update({'clavicle_'+s:L+'Shoulder','upperarm_'+s:L+'UpperArm','lowerarm_'+s:L+'LowerArm','hand_'+s:L+'Hand','thigh_'+s:L+'UpperLeg','calf_'+s:L+'LowerLeg','foot_'+s:L+'Foot','ball_'+s:L+'Toes'})
def clearance(c, HV, HF, tags, path):
    clips=json.load(open(path)); me=c.data; n=len(me.vertices)
    co=np.array([tuple(v.co) for v in me.vertices]); g3=np.stack([co[:,0],co[:,2],-co[:,1],np.ones(n)],1)
    names=[NAMES.get(g.name) for g in c.vertex_groups]
    W={}
    for v in me.vertices:
        for x in v.groups:
            if x.weight>0 and names[x.group]: W.setdefault(names[x.group],[]).append((v.index,x.weight))
    hw=np.zeros(n)
    for i,w in W['Head']: hw[i]=w
    arm=np.zeros(n)
    for k in W:
        if 'LowerArm' in k or 'Hand' in k:
            for i,w in W[k]: arm[i]+=w
    T=[t.vertices[:] for t in me.loop_triangles if max(hw[i] for i in t.vertices)<.3 and min(co[i][2] for i in t.vertices)>1.35 and max(arm[i] for i in t.vertices)<.2]
    H=np.array([0,.0174,1.5998]); hv=np.array([tuple(p) for p in HV])+H; h4=np.stack([hv[:,0],hv[:,2],-hv[:,1],np.ones(len(hv))],1)
    res={}
    for clip,frames in clips.items():
        rows=[]
        for f,pose in enumerate(frames):
            out=np.zeros((n,3)); tw=np.zeros(n)
            for k,l in W.items():
                if k not in pose: continue
                M=np.array(pose[k]).reshape(3,4); i=np.array([a for a,_ in l]); w=np.array([b for _,b in l])
                out[i]+=(g3[i]@M.T)*w[:,None]; tw[i]+=w
            out/=np.maximum(tw,1e-6)[:,None]
            M=np.array(pose['Head']).reshape(3,4); hp=h4@M.T
            b=BVHTree.FromPolygons([Vector(p) for p in out],T); a=BVHTree.FromPolygons([Vector(p) for p in hp],HF)
            ov=b.overlap(a); R=np.array(pose['UpperChest']).reshape(3,4)[:,:3].T@M[:,:3]
            rows.append((len(ov),f,dict(Counter(tags[j] for _,j in ov)),'yaw %.0f nod %.0f roll %.0f'%tuple(math.degrees(x) for x in (math.atan2(R[0,2],R[2,2]),math.asin(max(-1,min(1,-R[1,2]))),math.atan2(R[1,0],R[1,1])))))
        res[clip]=(sum(1 for r in rows if r[0]),max(rows,key=lambda r:r[0]))
    return res


if __name__ == "__main__":
    import os
    import sys
    import bpy
    here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here); sys.dont_write_bytecode = True
    import build_helmet as helmet
    helmet.build_all()
    bpy.ops.import_scene.gltf(filepath=os.path.join(here, "../../../../assets/meshes/line_soldier.glb"))
    body = next(o for o in bpy.data.objects if o.type == "MESH" and "Head" in o.vertex_groups)
    body.data.calc_loop_triangles()
    for clip, (hit, worst) in clearance(body, helmet.V, helmet.F, helmet.TAG, sys.argv[-1]).items():
        print("CLEARANCE %s: %d of 16 frames touch; worst frame %d, %d pairs %s, head %s" % (clip, hit, worst[1], worst[0], worst[2], worst[3]))
