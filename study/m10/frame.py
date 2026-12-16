from pathlib import Path
import csv,sys,re,json,hashlib
from analysis.m9_eligible import measured_families,family
p=Path(__file__).resolve().parent
seen=measured_families(Path('.'))
for f in ['eligible','exclusions','images']:
 seen.update(r['family'] for r in csv.DictReader(open('corpus/loop3/m9/'+f+'.csv')))
for f in [*Path('evidence').rglob('*c0*.jsonl'),Path('evidence/cbom-2026-12-09/corpus-with-controls.jsonl')]:
 for line in f.open():
  r=json.loads(line)
  for x in (r.get('software'),r.get('image','').split('@')[0].split('/')[-1].split(':')[0]):
   if x: seen.update([x.lower(),family(x)])
catalog=(p/'catalog.md').read_text()
key=lambda n:hashlib.sha256(('M10-2026-12-16/'+n).encode()).hexdigest()
names=set()
for x in re.findall(r'^- \[([^\]]+)\].*?`[^`]*Docker[^`]*`',catalog,re.M):
 n=re.split('[^a-z0-9]',x.lower())[0]
 if n and n not in seen and family(n) not in seen:names.add(n)
print('provisional',len(names))
(p/'candidates.txt').write_text(''.join(n+'\n' for n in sorted(names,key=key)))
with (p/'wave1.txt').open('w') as f:
 for row in sorted((p/'refs').read_text().splitlines(),key=lambda r:key(r.split()[0])):
  n,ref=row.split()
  if n in names:print(n,ref+':latest',file=f)
  else:print('exclude',n)
