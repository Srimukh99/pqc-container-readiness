"""From the research checkout use python3 path/to/replay.py certs_folder fresh_output_folder.
Requires the cached lab images and golang:1.25. No pulls, host networking or published ports.
"""
from pathlib import Path
import sys,os,json,csv,uuid,hashlib,subprocess,time
sys.path.insert(0,str(Path.cwd()))
from harness import docker_ops as d
from harness.run_corpus import expand_run_args
certs=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve()
out.mkdir()
source=Path(__file__).resolve().with_name('client.go')
def docker(*args):
    return subprocess.check_output(['docker',*args],text=True,timeout=150)
def ident(img):
    return docker('image','inspect','--format','{{.Id}}',img).strip()
builder='golang:1.25'
probe='pqcr-probe:latest'
net='pqcr-'+uuid.uuid4().hex[:8]
d.create_network(net)
try:
    docker('run','--rm','--pull=never','--network',net,'-v',str(source)+':/lab/client.go:ro','-v',str(out)+':/out',
           '-e','GOPROXY=off','-e','GOTOOLCHAIN=local','-e','CGO_ENABLED=0',builder,'go','build','-o','/out/verify','/lab/client.go')
finally:
    docker('network','rm',net)
cases=[('pqcr-syn/nginx-trixie:test',[443],''),('pqcr-syn/nginx-bookworm:test',[443],'')]
for r in csv.DictReader(open('evidence/loop3-m9/validated.csv')):
    for prefix,ports in [('couchbase:',[18091,18092]),('emqx/emqx:',[8084,8883])]:
        if r['image'].startswith(prefix):cases.append((r['image'],ports,r['run_args']))
assert len(cases)==4
pred={x['image']:x for x in map(json.loads,open('evidence/loop3-m9/PREDICTIONS.jsonl'))}
for img,ports,args in cases:
    iid=ident(img)
    if img in pred:assert iid==pred[img]['image_id'] and pred[img]['platform']=='linux/arm64'
    net='pqcr-'+uuid.uuid4().hex[:8]
    d.create_network(net)
    cid=None
    try:
        cid=d.run_target(img,'linux/arm64',net,expand_run_args(args,certs),certs)
        deadline=time.monotonic()+120
        while not set(ports)<=set(d.listening_ports(probe,cid)):
            if not d.container_running(cid) or time.monotonic()>deadline:raise RuntimeError('missing lab listener')
            time.sleep(2)
        time.sleep(3)
        reply=docker('run','--rm','--pull=never','--network',net,'--cap-drop','ALL','-v',str(out/'verify')+':/verify:ro','--entrypoint','/verify',builder,*map(str,ports))
        results=list(map(json.loads,reply.splitlines()))
        assert len(results)==4*len(ports)
        record=dict(image=img,id=iid,client=ident(builder),code=hashlib.sha256(source.read_bytes()).hexdigest(),results=results)
        with (out/'replication.jsonl').open('a') as f:print(json.dumps(record),file=f,flush=True)
        print(img.split('@')[0],[x.get('selected','failed') for x in results],flush=True)
        if img.startswith('pqcr-syn/'):
            target=[4588]*4 if 'trixie' in img else [29,None,None,29]
            assert [x.get('selected') for x in results]==target
            assert all(x['shares']==x['groups']==([4588,29] if x['offer']=='mixed' else [4588]) for x in results)
    finally:
        d.cleanup(cid,net,img,False)
