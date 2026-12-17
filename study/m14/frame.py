import csv,re,json
from pathlib import Path
def norm(x):return re.sub('[^a-z0-9]','',x.lower())
def rows(f):return list(csv.DictReader(open(f)))
def save(f,items):
 with open(f,'w',newline='') as out:
  w=csv.DictWriter(out,fieldnames=list(items[0]),lineterminator='\n')
  w.writeheader();w.writerows(items)
if not Path('snapshot.csv').exists():
 blocked=set(Path('../m12/blocked.txt').read_text().splitlines())
 blocked.update(norm(s) for s in Path('../m10/candidates.txt').read_text().splitlines())
 for f,key in [('m11/frame','key'),('m12/frame','key'),('m12/sources','name')]:
  blocked.update(norm(r[key]) for r in rows('../'+f+'.csv'))
 Path('blocked.txt').write_text('\n'.join(sorted(blocked-{''}))+'\n')
 data={}
 for f in [Path('first.json')]+sorted(Path().glob('q*-*.json')):
  for r in json.loads(f.read_bytes())['items']:
   a=data.setdefault(r['id'],dict(id=r['id'],repo=r['full_name'],language=r['language'],stars=r['stargazers_count'],queries=''))
   a['queries']+=f.name[1] if f.name.startswith('q') else '0'
 save('snapshot.csv',list(data.values()))
seen=set(Path('blocked.txt').read_text().splitlines())
result=[]
for r in sorted(rows('snapshot.csv'),key=lambda r:(-int(r['stars']),r['repo'].lower(),int(r['id']))):
 key=norm(r['repo'].split('/')[-1])
 if not key or key in seen or r['language'] not in ['Go','Java','JavaScript','TypeScript']:continue
 seen.add(key);result.append(dict(rank=len(result)+1,key=key,**r))
save('frame.csv',result)
