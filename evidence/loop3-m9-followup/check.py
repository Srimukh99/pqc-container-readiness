"""Check the follow-up against the original OpenSSL M9 evidence. No Docker required."""
from pathlib import Path
import json,hashlib
from collections import Counter
here=Path(__file__).resolve().parent
cases=list(map(json.loads,(here/'replication.jsonl').open()))
assert len(cases)==4
source=hashlib.sha256((here/'client.go').read_bytes()).hexdigest()
wire={}
for row in map(json.loads,open('evidence/loop3-m9/m9-c2.jsonl')):
    def group(t):
        q=(row.get('tls') or {}).get(t) or {}
        if q.get('capture_ok') and 'CONNECTION ESTABLISHED' in (q.get('client_log') or ''):
            return q['selected_group']
    if group('P1')==29 and group('P6')==4588:
        wire[row['image'],str(row['port'])]=row['image_id']
seen=set()
controls=set()
count=Counter()
assert len(set(c['client'] for c in cases))==1
for c in cases:
    assert c['code']==source
    for port in sorted(set(x['port'] for x in c['results'])):
        rows=[x for x in c['results'] if x['port']==port]
        assert [x['offer'] for x in rows]==['mixed','alone','alone','mixed']
        img=c['image']
        if img.startswith('pqcr-syn/'):
            controls.add(img)
        else:
            assert wire[img,port]==c['id']
            seen.add((img,port))
        for x in rows:
            assert x['go']=='go1.25.14'
            mixed=x['offer']=='mixed'
            assert x['groups']==x['shares']==([4588,29] if mixed else [4588])
            if 'bookworm' in img and not mixed:
                assert x['error']=='remote error: tls: handshake failure' and not x.get('completed')
                continue
            assert x['completed'] and not x['resumed']
            assert x['selected']==(4588 if 'trixie' in img or not mixed else 29)
            if img not in controls:count[x['offer'],x['selected']]+=1
assert seen==set(wire) and controls=={'pqcr-syn/nginx-trixie:test','pqcr-syn/nginx-bookworm:test'}
print('Go 1.25.14 targeted post-hoc replication. Controls',len(controls),'listeners',len(seen),'fresh successful handshakes',sum(count.values()))
print('Mixed X25519',count['mixed',29],'hybrid alone X25519MLKEM768',count['alone',4588])
