import csv,json,re,hashlib
from pathlib import Path
from collections import defaultdict
d=Path(__file__).resolve().parent
sources=[('tree.json','runtipi/runtipi-appstore','1a99cd09946ea5923a051ff9f37f2761bf74db70',r'apps/([^/]+)/docker-compose\.yml'),('templates.json','Dokploy/templates','5a4bc1c0923e724463bcdcd1cc17f851ccb5f725',r'blueprints/([^/]+)/docker-compose\.ya?ml'),('coolify.json','coollabsio/coolify','ac60d23d8143df0466a85af6ce9b596770d1d209',r'templates/compose/([^/]+)\.ya?ml'),('casa.json','IceWhaleTech/CasaOS-AppStore','00d7a65411ac33e7105883c4b9fa78704527e8cf',r'Apps/([^/]+)/docker-compose\.yml')]
def norm(s):return re.sub('[^a-z0-9]','',s.lower())
def write(name,fields,rows):
 with (d/name).open('w') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(fields);w.writerows(rows)
fields=['catalog','revision','path','blob','name']
if all((d/x[0]).exists() for x in sources):
 rows=[]
 for file,repo,rev,pat in sources:
  tree=json.loads((d/file).read_text());assert not tree['truncated'] and tree['sha']==rev
  for x in tree['tree']:
   m=re.fullmatch(pat,x['path'])
   if m and x['type']=='blob':rows.append([repo,rev,x['path'],x['sha'],m[1]])
 write('sources.csv',fields,rows)
m=d.parent/'m11'
if (m/'snapshot.csv').exists():
 blocked=set((m/'exclude.txt').read_text().splitlines())|{norm(x['chart']) for x in csv.DictReader((m/'snapshot.csv').open())}|{x['key'] for x in csv.DictReader((m/'frame.csv').open())}
 (d/'blocked.txt').write_text(''.join(k+'\n' for k in sorted(blocked)))
blocked=set((d/'blocked.txt').read_text().splitlines())
groups=defaultdict(list)
for x in csv.DictReader((d/'sources.csv').open()):
 k=norm(re.sub(r'[-_.](?:\d+|server|app|latest|ce|oss|enterprise|dev)$','',x['name'].lower()))
 if len(k)<3 or k in blocked or any(t in blocked for t in re.split('[-_.]',x['name'].lower()) if len(t)>=4):continue
 groups[k].append(x)
write('frame.csv',['key']+fields,([k]+list(groups[k][0].values()) for k in sorted(groups,key=lambda s:hashlib.sha256(('m12-1/'+s).encode()).hexdigest())))
print(len(list(csv.DictReader((d/'sources.csv').open()))),'listings',len(groups),'provisional project keys')
