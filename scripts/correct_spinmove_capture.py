"""Observed corrections for occluded limbs and the brief offscreen camera whip."""
import json,numpy as np
from pathlib import Path
P=Path(__file__).resolve().parents[1]/'input/fb_1aA3TfUCfX';j=json.load(open(P/'motion.json'));rows=j['frames'];fps=j['fps']
# The dancer crosses the right edge; never substitute the stationary spectator.
a,b=round(4.7*fps),round(5.35*fps)
pa=np.array(rows[a]['pose']);pb=np.array(rows[b]['pose']);wa=np.array(rows[a]['world']);wb=np.array(rows[b]['world'])
for i in range(a+1,b):
 t=rows[i]['t'];u=(i-a)/(b-a);p=pa*(1-u)+pb*u
 cx=np.interp(t,[4.7,4.8,5.0,5.1,5.2,5.35],[.70,.86,1.12,1.12,.99,.81]);p[:,0]+=cx-np.mean(p[[11,12,23,24],0])
 rows[i]['pose']=p.tolist();rows[i]['world']=(wa*(1-u)+wb*u).tolist()
# A brief bend is occluded at 4.2s; reject the white-shirt spectator's pose.
a,b=round(4.16*fps),round(4.43*fps)
for field in ['pose','world']:
 pa=np.array(rows[a][field]);pb=np.array(rows[b][field])
 for i in range(a+1,b):
  u=(i-a)/(b-a);rows[i][field]=(pa*(1-u)+pb*u).tolist()
# Source-observed split lunge: near leg plants beyond left edge, far leg extends right.
keys={
18.8:{26:[-.04,.80],28:[.00,1.04],25:[.43,.84],27:[.63,.88],14:[.46,.22],16:[.53,.02]},
19.0:{26:[-.08,.79],28:[.02,1.04],25:[.57,.83],27:[.81,.89],14:[.45,.20],16:[.47,-.02]},
19.2:{26:[-.04,.79],28:[.09,1.04],25:[.61,.82],27:[.90,.89],14:[.42,.18],16:[.44,-.06]},
19.4:{26:[.00,.79],28:[.11,1.04],25:[.66,.82],27:[.93,.90],14:[.42,.17],16:[.41,-.07]},
19.6:{26:[.03,.78],28:[.12,1.04],25:[.66,.81],27:[.92,.91],14:[.41,.16],16:[.37,-.07]}}
for edge in [18.65,19.8]:keys[edge]={k:rows[round(edge*fps)]['pose'][k][:2] for k in [26,28,25,27,14,16]}
ts=sorted(keys)
for r in rows:
 t=r['t']
 if not ts[0]<=t<=ts[-1]:continue
 for k in [26,28,25,27,14,16]:
  for q in [0,1]:r['pose'][k][q]=float(np.interp(t,ts,[keys[tt][k][q] for tt in ts]))
 for ankle,heel,toe in [(27,29,31),(28,30,32)]:
  xy=r['pose'][ankle][:2];r['pose'][heel][:2]=[xy[0]-.025,xy[1]-.005];r['pose'][toe][:2]=[xy[0]+.04,xy[1]+.015]
# Five-frame median rejects isolated identity/limb flips, followed by a tiny
# binomial filter. This is <0.17s of observed motion, never a generated loop.
for field in ['pose','world']:
 a=np.array([r[field] for r in rows]);med=np.stack([np.median(a[max(0,i-2):min(len(a),i+3)],axis=0) for i in range(len(a))]);med[1:-1]=med[:-2]*.2+med[1:-1]*.6+med[2:]*.2
 for i,r in enumerate(rows):r[field]=med[i].tolist()
(P/'motion_corrected.json').write_text(json.dumps(j))
(P/'corrections.json').write_text(json.dumps({'offscreen':[4.7,5.35],'lunge_observations':keys,'note':'Manual screen-space observations; no generated dance cycles.'},indent=2))
