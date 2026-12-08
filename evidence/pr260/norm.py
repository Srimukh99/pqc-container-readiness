import json,sys,re
U=re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$')
b=json.load(open(sys.argv[1])); b.pop('serialNumber',None); b.get('metadata',{}).pop('timestamp',None)
def s(o):
    if isinstance(o,dict): return {k:s(v) for k,v in o.items()}
    if isinstance(o,list): return sorted((s(v) for v in o), key=lambda v: json.dumps(v,sort_keys=True))
    if isinstance(o,str) and U.match(o): return "<uuid>"
    return o
print(json.dumps(s(b),sort_keys=True,indent=1))
