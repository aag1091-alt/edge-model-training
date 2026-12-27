"""Disposable non-device test. No device manifests, weights, loaders or examples."""
from pathlib import Path as P
import sys,os,hashlib,random,json
assert __debug__ and os.environ['CUDA_VISIBLE_DEVICES']=='-1' and os.nice(0)>=10
src=P(__file__).resolve().parent
assert hashlib.sha256((src/'core/train.py').read_bytes()).hexdigest()=='63d998981060e8f0fad2c2e3e76cb9d021c201610bd03d29d0c01161359e01f7'
sys.path.insert(0,str(src/'core'))
import train as t,torch
torch.set_num_interop_threads(1)
out=P(os.environ['NETCONFIG_OUTPUT_DIR'])
inputs=src/'inputs';inputs.mkdir()
rng=random.Random(783861)
spec=dict(device='toy',codec='ids',classes=['x','y'],vocab=11,limit=6,slots=2,width=8,blocks=1)
def doc(split,n):
 records=[]
 for j in range(n):
    x=[rng.randint(1,10) for _ in range(5)]
    obj=dict(device='toy',id=split+str(j),group=split+str(j),input=x,positions=[1,3])
    if split=='train':obj['labels']=[rng.choice(spec['classes']) for _ in range(2)]
    records.append(obj)
 return dict(device='toy',split=split,adapter=t.H(spec),records=records)
a=doc('train',5);b=doc('roster',3)
plan=dict(version=t.VERSION,device='toy',run=out.parent.name,producer='smoke',core=t.CORE,adapter=t.H(spec),train=t.H(a),roster=t.H(b),seed=718,fresh=True,parent=None,batch=2,epochs=2,lr=.001)
for k,v in dict(adapter=spec,plan=plan,train=a,roster=b).items():t.save(inputs/(k+'.json'),t.pack(v))
torch.manual_seed(plan['seed'])
init=t.state_hash(t.architecture(torch,spec)().state_dict())
folder=out/'result'
info=t.entry(inputs,folder,'toy',t.H(plan),init)
assert info['steps']==6 and info['n']==3 and info['fresh']
trace=[t.read(p) for p in sorted(folder.glob('step-*.json'))]
assert t.H(trace)==info['update_trace'] and [e['counter'] for e in trace]==list(range(1,7))
assert [init]+[e['after'] for e in trace]==[e['before'] for e in trace]+[info['final']]
assert (folder/'predictions.json').read_bytes()==(folder/'replay.json').read_bytes()
assert t.sha((folder/'final.pt').read_bytes())==info['checkpoint']
result=dict(info=info,trace=trace,env=t.read(folder/'environment.json'),boundary=t.read(folder/'plan.json')['batches'])
t.save(out/'proof.json',t.pack(result))
print('toy verified',t.H(result),info['steps'],info['core'])
