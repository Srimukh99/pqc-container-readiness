"""Run from the research repository with Python 3.10+. Reads committed data only."""
import collections, csv, json, subprocess, sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from analysis.cbom_layers import claim_library, app_rule
from analysis.c2_summary import classify_v2
REV = '3656a10d244d53d6402d25f8980ddf55ce75824e'
# Use the native Git wrapper when the Mac runs Python under Rosetta.
GIT = ['git']
if sys.platform == 'darwin':
    native = ['/usr/bin/arch','-arm64','/usr/bin/git']
    if subprocess.run(native+['--version'], capture_output=True).returncode == 0:
        GIT = native
def read(path):
    return subprocess.check_output(GIT+['show',REV+':'+str(path)],text=True)
def lines(path):
    return map(json.loads,read(path).splitlines())
p=Path('evidence/loop3-m6')
v={r['image']:r['label'] for r in lines(p/'results-restatic-c2.jsonl') if r.get('protocol')=='tls'}
by=collections.defaultdict(list)
for path in sorted(Path('evidence/loop3-rerun/v3').glob('results-v3-*.jsonl')):
    if "c2px" in path.name: continue  # separately reported proxy cohort
    for r in lines(path):
        if r['condition'].startswith('C2'):by[r['image']].append(r)
pairs=[]
for img,rr in by.items():
    ok=[r for r in rr if r['status']=='ok']
    if not ok: continue
    c=classify_v2(ok)
    if c not in ('hybrid_preferred','classical_x25519','p256_only'):continue
    a=app_rule(img,rr[0].get('software'))
    pairs.append((c=='hybrid_preferred',claim_library(rr[0]['static']),v.get(img),v.get(img) if a=='defer' else a))
summary=json.loads(read(p/'LAYERS.json'))
def tally(rows,i):
    return [sum(x[i] is not None for x in rows),sum(x[i]==x[0] for x in rows),sum(x[i] is True and not x[0] for x in rows),sum(x[i] is False and x[0] for x in rows)]
print('M6 images',len(pairs),'columns: answered, correct, false hybrid, false classical')
for i,k in enumerate(['L','L+C v2','L+C v2+A'],1):
    vals=tally(pairs,i)
    print(k,vals)
    assert vals==[summary[k][key] for key in ['covered','correct','false_pq_claims','false_classical_claims']]
common=[x for x in pairs if x[1] is not None and x[3] is not None]
print('Common answers',len(common),'library',tally(common,1),'layered',tally(common,3))
print('Paired correctness (library, layered)',collections.Counter((x[0]==x[1],x[0]==x[3]) for x in common))
print('Library false hybrid outcomes',collections.Counter('abstain' if x[3] is None else 'wrong' if x[3] else 'correct' for x in pairs if not x[0] and x[1]))
m=list(csv.DictReader(read('corpus/loop3/m9/images.csv').splitlines()))
print('M9 rows',len(m),'digests',len(set(x['digest'] for x in m)),'non-deferred app rules',sum(app_rule(x['ref'],x['family'])!='defer' for x in m))
from analysis.score_predictions import score, compare, truth, library_baseline
h=Path("evidence/loop3-holdout")
sealed={(x["image"],x["protocol"]):x["label"] for x in lines(h/"predictions.jsonl")}
records=[x for f in sorted((h/'results').glob('results*.jsonl')) for x in lines(f)]
ref=json.loads(read(h/'SCORE.json'))
for method,key in [(score,'per_endpoint'),(compare,'vs_library_baseline')]:
    actual=json.loads(json.dumps(method(records,sealed)))
    assert actual==ref[key], key
    print(key,{k:v for k,v in actual.items() if k!='by_product'})
wins,losses=collections.Counter(),collections.Counter()
for r in records:
    y=truth(r)
    if y is None:continue
    pred=sealed[(r['image'],'tls')]
    if pred!=y:losses[r['software']]+=1
    elif library_baseline(r['static'])!=y:wins[r['software']]+=1
print('Blind wins versus library',wins,'all predictor misses',losses)
