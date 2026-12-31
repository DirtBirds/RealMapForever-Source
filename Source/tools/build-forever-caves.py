from pathlib import Path
import json,collections,math
root=Path(__file__).resolve().parents[1]
tiles=json.loads((root/'physical-tiles.json').read_text())
review=json.loads((root/'geometry-comparison.json').read_text())
groups={}
for key,c in sorted(review['caves'].items(),key=lambda v:int(v[0])):
 uids={h['uid']for h in c['candidates']}
 selected=[t for t in tiles if t['cont']==c['cont']and t['uid']in uids and t['flags']&0x2000]
 assert selected,c['name']
 identity=(c['cont'],tuple(sorted({t['uid']for t in selected})))
 if identity not in groups:groups[identity]=dict(id=-200000-int(key),name=c['name'],instance=c['cont'],aliases=[],tiles=selected)
 groups[identity]['aliases'].append(int(key))
regions={};aliases={};proof=[]
def lua(o):
 if isinstance(o,dict):return '{'+','.join('['+lua(k)+']='+lua(v)for k,v in o.items())+'}'
 if isinstance(o,list):return '{'+','.join(lua(v)for v in o)+'}'
 if isinstance(o,str):return json.dumps(o,ensure_ascii=True)
 if isinstance(o,bool):return 'true'if o else'false'
 return format(o,'.12g')
for identity,g in groups.items():
 rows=sorted(g['tiles'],key=lambda t:(t['z'],t['uid'],t['group'],t['tile'][0]))
 b=[min(t['bounds'][i]for t in rows)for i in (0,1)]+[max(t['bounds'][i]for t in rows)for i in(2,3)]
 layers=[g['instance'],*b,[v for t in rows for v in t['tile']]]
 regions[g['id']]={'name':g['name'],'layers':layers}
 for id in g['aliases']:aliases[id]=g['id']
 proof.append(dict(id=g['id'],name=g['name'],aliases=g['aliases'],instance=g['instance'],bounds=b,pieces=rows))
# Old independent overviews completely contained in the same world object can
# stay addressable without competing with its new complete named overview.
inventory=[l.split('\t')for l in(root/'inventory.tsv').read_text().splitlines()]
old=collections.defaultdict(list);conts={}
for r in inventory:
 if r[0]=='WMO'and r[1]=='MapCaveMinimap':conts[int(r[2])]=int(r[3])
 if r[0]=='WMO_TILE'and r[1]=='MapCaveMinimap'and r[3].isdigit():old[int(r[2])].append(list(map(float,r[3:])))
superseded={}
for index,parts in old.items():
 for region in proof:
  if conts[index]!=region['instance']:continue
  if all(any(int(a[0])==b['tile'][0]and math.hypot(a[1]-b['tile'][1],a[2]-b['tile'][2])<.16 for b in region['pieces'])for a in parts):
   superseded[index]=region['id'];break
out=root/'RealMapForever/Data/ForeverCaveTerrain.lua'
out.write_text('-- Generated from installed wowf 1.60.1.71346 world-object placements and WMOMinimapTexture.\n-- Combined-floor terrain overviews, never retail micro-map charts. See map-art-manifest.json.\nlocal _,R=...\nR.ForeverCaveTerrain='+lua(dict(aliases=aliases,regions=regions,superseded=superseded))+'\n')
print(len(aliases),'legacy coordinates preserved;',len(regions),'Forever overviews;',sum(len(r['pieces'])for r in proof),'pieces;',len(superseded),'old partial overviews superseded')
