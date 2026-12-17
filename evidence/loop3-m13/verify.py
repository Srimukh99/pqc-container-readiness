import json,hashlib
from pathlib import Path
p=Path(__file__).resolve().parent
a=[json.loads(x) for x in (p/'observations.jsonl').read_text().splitlines()]
assert ''.join(x['arm'] for x in a)=='ABACBA'
print('step arm mixed_OpenSSL mixed_Go classical_control hybrid_only')
for j,x in enumerate(a,1):
 assert x['step']==j
 rows=[r for r in x['results'] if r['port']==443]
 assert len(rows)==1
 r=rows[0];assert r['image_id']=='sha256:a2d676f39c1c0bf713f22dd232deba607b10e6a6b8a99b54950e39e44fa06809'
 assert r['harness_sha']=='3cb3e5ee0a57892c13c2bdb6f3de5ed875ec8342'
 assert r['probe_image'].endswith('e3134a0184a737b8343f53d5058217c3a2e5bad2b464aff64de16088d0341792')
 g=r['second_client'];assert g['version']=='TLS 1.3' and not g.get('error')
 def label(k):
  t=r['tls'][k]
  assert t['capture_ok'] and not any(n.startswith(k+': probe timed out') for n in r['notes'])
  if t['outcome']=='server_alert' and t['alert'] is not None:return 'alert-'+str(t['alert'])
  assert t['outcome']=='server_hello' and 'CONNECTION ESTABLISHED' in t['client_log']
  return t['selected_group']
 values=(label('P1'),g['curve_id'],label('P3'),label('P6'))
 print(j,x['arm'],*values)
 expected=29 if x['arm']=='B' else 4588
 assert values[:3]==(expected,expected,29)
 assert str(values[3]).startswith('alert-') if expected==29 else values[3]==4588
print('All 6 primary phases passed. Both clients agreed in 6 of 6. Classical controls passed in 6 of 6. Hybrid-only completed in 4 and returned alerts in 2.')
