"""Run at the research repository root with Python 3.9+. Stdlib only, no network.
Reads immutable Git objects. No imports from the original analysis or harness.
"""
from collections import Counter, defaultdict
import csv, hashlib, io, json, math, statistics, subprocess, sys
from fractions import Fraction
from pathlib import Path

GIT = ['git']
if sys.platform == 'darwin':
    native = ['arch','-arm64','/usr/bin/git']
    if subprocess.run(native+['--version'],capture_output=True).returncode == 0:
        GIT = native
REV = 'd38f14e9ee0ff30922564c0bc3c48f95862ee114'
SEAL = 'f1d744ae6149c13641c8082bf3fd15b5d1b6ffde'
FREEZE = '6a4a6ccd7949e8510908a53d57eb7c50e3317d61'
BASE = 'evidence/loop3-m9/'
HYBRID, X, P = 0x11ec, 29, 23

def git(*args):
    return subprocess.check_output(GIT+list(args))

def read(name, rev=REV):
    return git('show',rev+':'+name)

def records(name, rev=REV):
    return [json.loads(line) for line in read(name,rev).splitlines() if line.strip()]

def csvrows(name):
    return list(csv.DictReader(io.StringIO(read(BASE+name,SEAL).decode())))

def completed(x,profile):
    a = ((x.get('tls') or {}).get(profile) or {})
    if any(n.startswith(profile+': probe timed out') for n in x.get('notes',[]) or []):
        return None
    if a.get('capture_ok') and 'CONNECTION ESTABLISHED' in (a.get('client_log') or ''):
        return a.get('selected_group')
    return None

def digest(x):
    return x['image'].split('@')[-1]

def eligible(x):
    return x.get('image') and isinstance(x['image'],str) and 'status' in x

def exact(b,c):
    n=b+c
    return min(1,2*sum(math.comb(n,j) for j in range(min(b,c)+1))/2**n)

def comparison(rows,key='library'):
    common=[r for r in rows if r['v2'] is not None and r[key] is not None]
    diffs=defaultdict(list)
    correct=Counter()
    for r in common:
        a,b=(int(r[m]==r['truth']) for m in ['v2',key])
        correct[a,b]+=1
        diffs[r['family']].append(a-b)
    win,loss=correct[1,0],correct[0,1]
    means=[Fraction(sum(v),len(v)) for v in diffs.values()]
    # Exact family-level sign flip, exploratory. Assume whole-family label exchangeability.
    dist=Counter({Fraction(0):1})
    for m in means:
        new=Counter()
        for v,n in dist.items():
            new[v+m]+=n
            new[v-m]+=n
        dist=new
    tail=sum(n for v,n in dist.items() if abs(v)>=abs(sum(means)))/2**len(means)
    return dict(images=len(rows),answered=len(common),v2=win+correct[1,1],
                comparator=loss+correct[1,1],wins=win,losses=loss,p=exact(win,loss),
                families=len(means),better=sum(v>0 for v in means),tied=means.count(0),
                worse=sum(v<0 for v in means),family_delta=float(statistics.mean(means)),
                exploratory_family_flip_p=tail)

git('merge-base','--is-ancestor',FREEZE,SEAL)
git('merge-base','--is-ancestor',SEAL,REV)
for f in ('PREDICTIONS.jsonl','P3.csv','validated.csv','SHA256SUMS'):
    assert read(BASE+f,SEAL)==read(BASE+f)
assert hashlib.sha256(read(BASE+'PREDICTIONS.jsonl')).hexdigest()==read(BASE+'SHA256SUMS').decode().split()[0]
for line in read(BASE+'RESULTS.sha256').decode().splitlines():
    h,f=line.split()
    assert hashlib.sha256(read(BASE+f)).hexdigest()==h
pred={digest(x):x for x in records(BASE+'PREDICTIONS.jsonl',SEAL)}
p3={digest(x):x for x in csvrows('P3.csv')}
valid={digest(x) for x in csvrows('validated.csv')}
assert valid=={k for k,x in p3.items() if x['passed']=='True'}=={k for k,x in pred.items() if x['p3_pass']}
assert all(x['freeze']==FREEZE for x in pred.values())
old=set()
exposed=set()
prior_records=set()
old_families=set()
for name in git('ls-tree','-r','--name-only',FREEZE,'evidence').decode().splitlines():
    if not name.endswith('.jsonl'):continue
    for x in records(name,FREEZE):
        if not eligible(x):continue
        k=digest(x)
        if k not in pred:continue
        assert x.get('condition')=='C0', (name,k)
        old.add(k)
        old_families.add(pred[k]['family'])
        if x.get('tls') and x.get('status')=='ok':prior_records.add(k)
        if completed(x,'P1') is not None:exposed.add(k)

wire=defaultdict(dict)
for x in records(BASE+'m9-c2.jsonl'):
    k=digest(x)
    assert x['seal']==SEAL and x['harness_sha'].startswith('3cb3e5e') and x['condition']=='C2-tls'
    assert x['platform']==pred[k]['platform'] and x['image_id']==pred[k]['image_id']
    assert x['port'] not in wire[k]
    wire[k][x['port']]=x
assert set(wire)==valid
rows=[]
multi=mixed=0
port_outcomes=Counter()
for k,ports in wire.items():
    states=[]
    for port,x in ports.items():
        g,h,c=(completed(x,t) for t in ['P1','P6','P3'])
        if g==HYBRID:state='hybrid'
        elif g==X:state='accepts_only_when_forced_in_test' if h==HYBRID else 'X25519'
        elif g is None and c==P:
            primary=(x.get('tls') or {}).get('P1') or {}
            assert primary.get('capture_ok') and primary.get('outcome') in ('server_alert','no_tls','no_response','no_tls_handshake'), primary.get('outcome')
            state='P256'
        else:
            assert x['status']!='ok', (k,port,g,h,c)
            continue
        states.append(state)
        port_outcomes[state]+=1
    assert states
    multi+=len(states)>1
    mixed+=len({s=='hybrid' for s in states})>1
    rows.append(dict(pred[k],truth='hybrid' in states,states=states,classical=False))
report=read(BASE+'SCORE.json')
primary={r['image']:r['truth'] for r in json.loads(report)['rows']}
assert all(primary[r['image']]==r['truth'] for r in rows)
traces=records(BASE+'m9-ebpf.jsonl')
assert {digest(x) for x in traces}=={k for k in valid if pred[k]['platform']=='linux/arm64'}
labels=Counter()
matches=Counter()
for x in traces:
    assert x['harness_sha'].startswith('d9d5f99') and x['seal']==SEAL
    if x['status']!='observed':continue
    labels[x['observed']['groups_set_by']]+=1
    for z in x['wire']:
        y=wire[digest(x)].get(z['port'])
        if not y:continue
        for t in ('P1','P3','P6'):
            a,b=completed(y,t),z['selected'].get(t)
            if None not in (a,b): matches[t,'agree' if a==b else 'differ']+=1

print('Revision',REV)
print('C0 digest overlap, any / TLS status ok / completed primary',len(valid&old),len(valid&prior_records),len(valid&exposed))
print('Prior primary families',sorted(pred[k]['family'] for k in exposed&valid))
print('Eligibility by architecture',Counter((x['platform'],x['passed']) for x in p3.values()))
print('Endpoint classes',port_outcomes,'multi-listener images',multi,'mixed binary',mixed)
print('Completed observer jobs by origin',labels,'repeat port matches',matches)
print('M9 primary',comparison(rows))
print('Always classical',comparison(rows,'classical'))
for label,subset in [('Exclude prior completed primary',[r for r in rows if r['digest'] not in exposed]),
                     ('Exclude any prior C0 digest',[r for r in rows if r['digest'] not in old]),
                     ('Exclude product families with a completed prior primary',[r for r in rows if r['family'] not in {pred[k]['family'] for k in exposed}]),
                     ('No prior C0 family among pinned digests',[r for r in rows if r['family'] not in old_families])]:
    if any(r['v2'] is not None for r in subset):print(label,comparison(subset))
for m in ('v2','library'):
    print(m,'prediction, observed hybrid',Counter((x[m],x['truth']) for x in rows))
print('Family-level differences',[(f,sum((r['truth']==r['v2'])-(r['truth']==r['library']) for r in rows if r['family']==f and r['v2'] is not None)) for f in sorted(set(r['family'] for r in rows))])
print('Control and selection summary')
for f in ['m9-controls-loop3.jsonl','m9-controls-negative.jsonl']:
    print(f,[(x['condition'],x['status'],completed(x,'P1'),completed(x,'P3')) for x in records(BASE+f)])
print('Image offer matrix',Counter((any(completed(x,'P1')==HYBRID for x in ports.values()),
                                    any(completed(x,'P6')==HYBRID for x in ports.values())) for ports in wire.values()))
print('Listener offer matrix',Counter((completed(x,'P1'),completed(x,'P6')) for ports in wire.values() for x in ports.values() if x['status']=='ok'))
print('Discordant listeners',sorted((pred[k]['family'],port) for k,ports in wire.items() for port,x in ports.items()
      if completed(x,'P1')==X and completed(x,'P6')==HYBRID))
print('Observer classifications',Counter(x['status'] for x in traces))
print('Readiness checks')
for m in ['v2','library']:
    pos=[r for r in rows if r[m] is True]
    print(m,'flagged hybrid',len(pos),'correct',sum(r['truth'] for r in pos),
          'false',sum(not r['truth'] for r in pos),'unknown',sum(r[m] is None for r in rows))
print('P3 total / included / excluded',len(p3),len(valid),len(p3)-len(valid))
print('Raw references',len(list(csv.DictReader(io.StringIO(read('corpus/loop3/m9/images.csv',SEAL).decode())))))
print('First M9 wire UTC',min(x['started_at'] for ports in wire.values() for x in ports.values()))
print('Seal Git commit time',git('show','-s','--format=%cI',SEAL).decode().strip())
print('Confirmed list of distinct prior primary outcomes',sorted((pred[k]['family'],k) for k in valid&exposed))
print('Completion checks passed')
print('Classified listeners accepting hybrid alone',sum(port_outcomes[v] for v in ('hybrid','accepts_only_when_forced_in_test')),'of',sum(port_outcomes.values()))
print('Exploratory primary family flip p rounded to three decimal places',round(comparison(rows)['exploratory_family_flip_p'],3))
print('Family flip versus constant, rounded',round(comparison(rows,'classical')['exploratory_family_flip_p'],3))
early=json.loads(read('evidence/loop3-ebpf/PREDICTIONS.json'))['predictions']
counts=Counter()
for x in records('evidence/loop3-ebpf/results/results-ebpf-subset.jsonl'):
    if x['status']!='observed':continue
    k=x['image'] if x['image'] in early else x['image'].split('@')[0]
    g=x['observed']['groups_set_by']
    pred8,obs8=early[k],x['observed']
    lists=obs8.get('app_group_lists',[])
    match=(g==pred8['groups_set_by']
           and ('app_group_list' not in pred8 or pred8['app_group_list'] in lists)
           and (pred8.get('list_has_x25519') is not False or all('X25519' not in l for l in lists))
           and ('legacy_curve' not in pred8 or pred8['legacy_curve'] in obs8.get('legacy_curves',[])))
    counts[k.startswith('pqcr-syn/'),g!='unobserved',match]+=1
print('Earlier tracing (synthetic, assigned origin, match)',counts)
for synthetic in (None,False):
    a=sum(n for (s,g,m),n in counts.items() if (synthetic is None or synthetic==s) and g)
    b=sum(n for (s,g,m),n in counts.items() if (synthetic is None or synthetic==s) and g and m)
    print('All' if synthetic is None else 'Non-synthetic','mechanism matches among origin-labelled records',b,'of',a)
