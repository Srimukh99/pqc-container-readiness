"""Reproduce deterministic chart grouping from the public package identifiers."""
import csv,hashlib,json,re,collections
from pathlib import Path
p=Path(__file__).resolve().parent
def write(name,header,rows):
 with (p/name).open('w') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(header);w.writerows(rows)
def canonical(n):
 return re.sub('[^a-z0-9]','',re.sub(r'([_.-](?:helm|chart|server|community|enterprise|oss|ha|standalone|cluster|app|k8s|v[0-9]+))+$','',n.lower()))
def order(k):return hashlib.sha256(('M11-independent-v1/'+k).encode()).hexdigest()
if (p/'pages').exists():
 rows={}
 for f in sorted((p/'pages').glob('*.json')):
  for r in json.load(f.open())['packages']:
   repo=r['repository']
   rows.setdefault(r['package_id'],[r['package_id'],repo['name'],r['name'],r['version'],int(bool(r.get('official'))),int(bool(repo.get('verified_publisher'))),int(bool(r.get('deprecated')))])
 write('snapshot.csv',['id','repo','chart','version','official','verified','deprecated'],sorted(rows.values()))
exclude=set((p/'exclude.txt').read_text().splitlines())
groups=collections.defaultdict(list);flow=collections.Counter()
for r in csv.DictReader((p/'snapshot.csv').open()):
 name=r['chart'].lower();k=canonical(name)
 if r['deprecated']=='1':why='deprecated'
 elif len(k)<3 or not re.fullmatch(r'[a-z0-9][a-z0-9._-]*',name):why='invalid or short key'
 elif k in exclude or any(x in exclude for x in re.split('[-_.]',name) if len(x)>=4):why='prior catalog match'
 elif re.search(r'(^|[-_.])(crds?|operator|exporter|sidecar|plugin|chart|init|lib|library|example|demo|sample|test|templates?|common|cli|csi|job|cronjob|sdk|config|secrets?|bundle|base|controller|agent|hello|bootstrap|provisioner|client|dashboard-config)([-_.]|$)',name):why='packaging filter'
 else:why='retained chart';groups[k].append(r)
 flow[why]+=1
out=[]
for k in sorted(groups,key=order):
 r=min(groups[k],key=lambda x:(-int(x['official']),-int(x['verified']),x['repo'],x['chart'],x['id']))
 out.append([k,r['repo'],r['chart'],r['version'],r['id'],len(groups[k])])
write('frame.csv',['key','repo','chart','version','id','group_size'],out)
print('unique package ids',sum(flow.values()),dict(flow),'provisional keys',len(out))
