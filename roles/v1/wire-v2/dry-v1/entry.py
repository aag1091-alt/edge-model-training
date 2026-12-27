"""R169 dry-only wire v2 admission boundary. No fit mode."""
from pathlib import Path
import hashlib, json, re, sys, types

VERSION = 'wire2-entry-dry-1'
CORE = '63d998981060e8f0fad2c2e3e76cb9d021c201610bd03d29d0c01161359e01f7'
WIRE = 'b24ed90d0a0426de6d80b4a9d6ab80a6233082dfb7aa4c23a061b00d49933a2a'
FILES = ('adapter.json','train.json','train.txt','roster.json','roster.txt','plan.json')
SEEDS = dict(switch=41011,camera=41012)

def need(ok,reason):
    if not ok:
        raise ValueError(reason)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def read(p):
    need(not p.is_symlink() and p.is_file(), 'regular files required')
    return p.read_bytes()

def exact(raw,pin):
    need(type(pin) is str and re.fullmatch('[0-9a-f]{64}',pin) and sha(raw)==pin,'digest mismatch')
    return raw

def module(path,raw,pin):
    m=types.ModuleType(path.stem)
    m.__file__=str(path)
    exec(compile(exact(raw,pin),str(path),'exec'),m.__dict__)
    return m

def dry(device,folder,commit,lock,core_path,wire_path):
    need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,'use -I -S -B')
    need(device in SEEDS,'device')
    frozen=exact(read(commit),lock)
    wire_bytes=exact(read(wire_path),WIRE)
    core_bytes=exact(read(core_path),CORE)
    w=module(wire_path,wire_bytes,WIRE)
    manifest=w.parse(frozen)
    w.keys(manifest,'version device entry core validator files')
    need(manifest['version']==VERSION and manifest['device']==device,'identity')
    need(manifest['core']==CORE==w.CORE and manifest['validator']==WIRE and
         manifest['entry']==sha(read(Path(__file__))), 'source pin')
    digests=manifest['files']
    w.keys(digests,' '.join(FILES))
    def inventory():
        need(folder.is_dir() and not folder.is_symlink() and
             {p.name for p in folder.iterdir()}==set(FILES),'inventory')
        return {k:exact(read(folder/k),digests[k]) for k in FILES}
    data=inventory()
    spec=w.parse(data['adapter.json'])
    need(w.pin(spec)==w.pin(w.adapter(device)),'adapter')
    def checked(split):
        return w.validate(device,split,data[split+'.json'],data[split+'.txt'],digests[split+'.txt'])
    train=checked('train')
    roster=checked('roster')
    for field in ('id','group','input'):
        seen={r[field] for r in train['records']}
        need(not any(r[field] in seen for r in roster['records']),'overlap '+field)
    plan=w.parse(data['plan.json'])
    expected=dict(version='roles-1.0.0',core=CORE,device=device,run='dry-'+device,
                  producer='preflight',adapter=w.pin(spec),train=w.pin(train),roster=w.pin(roster),
                  seed=SEEDS[device],fresh=True,parent=None,batch=32,epochs=1,lr=.001)
    need(w.pin(plan)==w.pin(expected),'dry plan')
    core=module(core_path,core_bytes,CORE)
    need(core.CORE==CORE and core.VERSION==expected['version'],'core')
    # Recheck for drift, never replace the already validated objects.
    need(read(commit)==frozen and inventory()==data and read(core_path)==core_bytes and
         read(wire_path)==wire_bytes,'changed during validation')
    info,batches,other,opt=core.prepare(spec,train,roster,plan)
    return dict(mode=VERSION,device=device,commit=lock,entry=manifest['entry'],core=CORE,validator=WIRE,
                train=len(train['records']),roster=len(other),batches=len(batches),
                ordered=info['plan_batches'],plan=w.pin(plan),fit_allowed=False)

if __name__=='__main__':
    _,dev,folder,commit,lock,core,wire=sys.argv
    print(json.dumps(dry(dev,Path(folder),Path(commit),lock,Path(core),Path(wire)),sort_keys=True))

