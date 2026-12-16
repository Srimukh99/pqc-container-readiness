"""Reproduce M9 from the sealed list, frozen wire results and observer records."""
from collections import Counter, defaultdict
from pathlib import Path
from hashlib import sha256
import json
import csv
import math
from analysis.c2_summary import classify_v2
from analysis.score_predictions import _mcnemar_exact

D = Path('evidence/loop3-m9')
SEAL = 'f1d744ae6149c13641c8082bf3fd15b5d1b6ffde'


def stats(rows, key):
    eligible = [r for r in rows if r['truth'] is not None]
    a = [(r[key], r['truth']) for r in eligible if r[key] is not None]
    n = len(a)
    c = sum(x == y for x,y in a)
    out = dict(n=len(rows), conclusive=len(eligible), answered=n, correct=c,
               unknown=len(eligible)-n, false_hybrid=sum(x and not y for x,y in a),
               false_classical=sum(y and not x for x,y in a),
               correct_over_conclusive=c/len(eligible) if eligible else None)
    if n:
        z = 1.959963984540054
        p = c/n
        mid = p + z*z/(2*n)
        half = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))
        u,v = sum(x for x,y in a)/n, sum(y for x,y in a)/n
        pe = u*v + (1-u)*(1-v)
        out.update(accuracy=p, wilson95=[(mid+t*half)/(1+z*z/n) for t in (-1,1)],
                   kappa=(p-pe)/(1-pe) if pe < 1 else None)
    return out


def paired(rows, baseline):
    a = [r for r in rows if None not in (r['truth'],r['v2'],r[baseline])]
    diffs = defaultdict(list)
    for r in a:
        diffs[r['family']].append(int(r['v2']==r['truth'])-int(r[baseline]==r['truth']))
    counts = Counter(x for d in diffs.values() for x in d)
    b,c = counts[1],counts[-1]
    delta = [sum(d)/len(d) for d in diffs.values()]
    loo = [(sum(delta)-v)/(len(delta)-1) for v in delta] if len(delta)>1 else []
    return dict(n=len(a), v2_only=b, baseline_only=c, discordant=b+c,
                exact_p=_mcnemar_exact(b,c) if a else None, families=len(delta),
                equal_family_delta=sum(delta)/len(delta) if delta else None,
                leave_one_family_out_range=[min(loo),max(loo)] if loo else None,
                v2=stats(a,'v2'), comparator=stats(a,baseline))


def main():
    assert sha256((D/'PREDICTIONS.jsonl').read_bytes()).hexdigest()==(D/'SHA256SUMS').read_text().split()[0]
    pred = {x['image']:x for x in map(json.loads,(D/'PREDICTIONS.jsonl').open())}
    selected = {r['image'] for r in csv.DictReader((D/'validated.csv').open())}
    wire = defaultdict(list)
    for x in map(json.loads,(D/'m9-c2.jsonl').open()):
        i = x['image']
        assert x['seal']==SEAL and x['harness_sha']=='3cb3e5ee0a57892c13c2bdb6f3de5ed875ec8342'
        assert x['condition']=='C2-tls' and x['platform']==pred[i]['platform'] and x['recipe_revision']==pred[i]['revision']
        wire[i].append(x)
    assert len(pred)==87 and len(selected)==67 and selected==set(wire)=={i for i,p in pred.items() if p['p3_pass']}
    obs = {r['image']:r for r in map(json.loads,(D/'m9-ebpf.jsonl').open())}
    assert set(obs)=={i for i in selected if pred[i]['platform']=='linux/arm64'}
    assert all(x['seal']==SEAL and x['harness_sha'].startswith('d9d5f99') for x in obs.values())
    rows,misses = [],[]
    for i in sorted(wire):
        p = pred[i]
        cls = classify_v2(wire[i])
        y = None if cls=='inconclusive' else cls=='hybrid_preferred'
        row = dict(image=i,family=p['family'],v2=p['v2'],library=p['library'],classical=False,truth=y,outcome=cls)
        rows.append(row)
        if None not in (p['v2'],y) and p['v2']!=y:
            o = obs.get(i,{}).get('observed') or {}
            cause = 'Unresolved. The inventory inference disagreed with the completed handshake.'
            if p['family']=='zabbix' and o.get('app_group_lists')==['prime256v1']:
                cause = 'Model selected a Go entrypoint. Observer recorded an application P-256 list.'
            elif p['family']=='postfix' and o.get('groups_set_by')=='app':
                cause = 'Model assumed library defaults. Observer found application group calls. Exact controlling call unresolved.'
            elif cls=='hybrid_supported_not_preferred':
                cause = 'Hybrid supported but not selected under the primary offer. Cause of preference unresolved.'
            misses.append(dict(**row,reason=p['reason'],trace=o.get('groups_set_by'),diagnosis=cause))
    scores = {k:stats(rows,k) for k in ('v2','library','classical')}
    tests = {k:paired(rows,k) for k in ('library','classical')}
    result = dict(scores=scores,paired=tests,underpowered=tests['library']['discordant']<15,
                  classes=Counter(r['outcome'] for r in rows),observer=Counter(r['status'] for r in obs.values()),
                  by_family={f:{k:stats([r for r in rows if r['family']==f],k) for k in scores}
                             for f in sorted({r['family'] for r in rows})},misses=misses,rows=rows)
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()
