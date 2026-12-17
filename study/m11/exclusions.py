"""Execute in the local M9 repo, PYTHONPATH=. using the registered M10 frame."""
from pathlib import Path
import re,csv,json,subprocess
from analysis.m9_eligible import family,measured_families
p=Path(__file__).resolve().parent
keys=set(measured_families(Path('.')))
keys.update((p.parent/'m10/candidates.txt').read_text().splitlines())
for l in (p.parent/'m10/catalog.md').read_text().splitlines():
 m=re.search(r'^- \[([^\]]+)\].*?`[^`]*Docker[^`]*`',l)
 if m:
  keys.add(m[1])
  for owner,name in re.findall(r'github.com/([\w.-]+)/([\w.-]+)',l):keys.add(name)
for f in ['corpus/loop3/candidates.csv','corpus/loop3/m9/eligible.csv','corpus/loop3/m9/exclusions.csv','corpus/loop3/m9/images.csv','corpus/images.csv']:
 for r in csv.DictReader(open(f)):
  keys.update(filter(None,[r.get(k) for k in ('family','software','product')]))
for f in subprocess.check_output(['git','ls-files','evidence/*jsonl'],text=True).splitlines():
 for l in open(f):
  if not l.strip():continue
  x=json.loads(l)
  if not isinstance(x,dict):continue
  for k in ('family','software','product','image'):
   v=x.get(k)
   if isinstance(v,str) and v:
    v=v.split('@')[0].split('/')[-1].split(':')[0]
    keys.update([v,family(v)])
norm=lambda x:re.sub('[^a-z0-9]','',x.lower())
(p/'exclude.txt').write_text(''.join(x+'\n' for x in sorted(set(map(norm,keys))) if len(x)>=2))
