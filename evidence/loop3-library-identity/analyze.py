from pathlib import Path
from collections import defaultdict
import json,csv,math
base=Path(__file__).resolve().parent
m=Path('evidence/loop3-m9')
def read(f):return [json.loads(l) for l in f.read_text().splitlines()]
rows=json.loads((m/'SCORE.json').read_text())['rows']
pins={r['image']:r for r in read(m/'PREDICTIONS.jsonl') if r['p3_pass']}
obs={r['image']:r.get('libs_mapped') or {} for r in read(m/'m9-ebpf.jsonl')}
files=read(base/'hashes.jsonl')
H={r['image']:r for r in files}
assert len(files)==len(H)==len(set(r['image_id'] for r in files))==67
assert set(H)==set(pins)=={r['image'] for r in rows}
for r in read(m/'m9-c2.jsonl'):
 assert r['image_id']==H[r['image']]['image_id']
out=[]
for r in rows:
 i=r['image']; h=H[i]
 assert all(h[k]==pins[i][k] for k in ['image_id','family','platform','digest'])
 def hashes(kind):return sorted(set(x['sha256'] for x in h['files'] if x['kind']==kind))
 ssl,crypto=map(hashes,['libssl','libcrypto'])
 cfg=sorted((x['path'],x['sha256']) for x in h['files'] if x['kind']=='cnf')
 mapped='unavailable' if i not in obs else str(all(any(x['kind']=='lib'+k and '/' + x['path']==obs[i].get(k) for x in h['files']) for k in ['ssl','crypto']))
 out.append(dict(**r,platform=h['platform'],ssl='|'.join(ssl),crypto='|'.join(crypto),config=json.dumps(cfg),mapped=mapped,eligible=len(ssl)==len(crypto)==1))
with (base/'audit.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=out[0],lineterminator='\n');w.writeheader();w.writerows(out)
for fields in [('platform','ssl','crypto'),('platform','ssl','crypto','config')]:
 groups=defaultdict(list)
 for r in out:
  if r['eligible']:groups[tuple(r[x] for x in fields)].append(r)
 errors=0; mixed=[];repeated=0
 for key,g in sorted(groups.items()):
  n=sum(r['truth'] for r in g);e=min(n,len(g)-n);errors+=e
  if len(g)>1:repeated+=len(g)
  if e:mixed.extend(g)
  print(key[0],key[1][:10],key[2][:10],len(g),n,'hybrid',len(g)-n,'classical',len(json.loads(g[0]['config'])) if len(fields)==4 else '-', 'config files')
  if e:
   for r in g:print(' ',r['family'],r['image'].split('@')[0],r['truth'],r['mapped'],r['v2'],r['library'])
 print(fields,'eligible',sum(map(len,groups.values())),'groups',len(groups),'repeated images',repeated,'mixed images',len(mixed),'families',len(set(r['family'] for r in mixed)),'minimum errors',errors)
paired=[r for r in rows if None not in (r['v2'],r['library'])]
d=[r for r in paired if r['v2']!=r['library']]
n=len(d);k=sum(r['truth']==r['v2'] for r in d)
assert (len(paired),n,k)==(62,13,8)
def bound(x,t):
 a,b=0.,1.
 for _ in range(60):
  p=(a+b)/2
  if sum(math.comb(n,j)*p**j*(1-p)**(n-j) for j in range(x+1))>t:a=p
  else:b=p
 return (a+b)/2
print('Conditional win proportion %.1f%%, exact 95%% interval %.1f%% to %.1f%%'%(100*k/n,100*bound(k-1,.975),100*bound(k,.025)))
