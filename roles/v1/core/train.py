"""Shared v1. One adapter per invocation. No model or optimizer import path from input."""
import hashlib,json,os,random,re,sys
from pathlib import Path
VERSION='roles-1.0.0'
def pack(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def H(x):return sha(pack(x))
CORE=sha(Path(__file__).read_bytes())
def need(ok,msg):
 if not ok:raise ValueError(msg)
def exact(x,keys):need(type(x)==dict and set(x)==set(keys.split()),'unknown or missing field')
def unique(pairs):
 d=dict(pairs);need(len(d)==len(pairs),'duplicate key');return d
def read(path):
 need(path.is_file() and not path.is_symlink(),'not a regular file')
 return json.loads(path.read_bytes(),object_pairs_hook=unique)
def name(x):return type(x)==str and bool(re.fullmatch('[a-zA-Z0-9._-]{1,96}',x)) and x not in ('.','..')
def integer(x,a,b):return type(x)==int and a<=x<=b
def save(path,b):
 with path.open('xb') as h:h.write(b);h.flush();os.fsync(h.fileno())
def prepare(spec,train,roster,plan):
 exact(spec,'device codec classes vocab limit slots width blocks')
 exact(plan,'version core device run producer adapter train roster seed fresh parent batch epochs lr')
 dev=spec['device']
 need(name(dev) and plan['device']==dev and all(name(plan[k]) for k in ['run','producer']),'identity')
 need(plan['version']==VERSION and plan['core']==CORE,'core pin')
 need(plan['adapter']==H(spec) and plan['train']==H(train) and plan['roster']==H(roster),'manifest pin')
 need(plan['fresh'] is True and plan['parent'] is None,'fresh only')
 for k,a,b in [('seed',0,2**31-1),('epochs',1,32),('batch',1,256)]:need(integer(plan[k],a,b),k)
 need(type(plan['lr'])==float and 0<plan['lr']<=.01,'lr')
 need(spec['codec'] in ('ascii','ids'),'codec')
 for k,a,b in [('vocab',2,65536),('limit',1,512),('slots',1,16),('width',8,256),('blocks',1,6)]:need(integer(spec[k],a,b),k)
 classes=spec['classes']
 need(spec['width']%4==0 and type(classes)==list and 2<=len(classes)<=32 and all(map(name,classes)) and len(set(classes))==len(classes),'shape')
 seen=set();groups=set();encoded=set()
 def decode(doc,fit):
    exact(doc,'device split adapter records')
    need(doc['device']==dev and doc['adapter']==H(spec) and doc['split']==('train' if fit else 'roster'),'manifest identity')
    need(type(doc['records'])==list and doc['records'],'empty')
    result=[]
    for row in doc['records']:
        exact(row,'device group id input positions'+(' labels' if fit else ''))
        need(row['device']==dev and name(row['id']) and name(row['group']),'row identity')
        need(row['id'] not in seen,'duplicate id');seen.add(row['id'])
        if fit:groups.add(row['group'])
        else:need(row['group'] not in groups,'parent overlap')
        x=row['input'];i=row['positions']
        if spec['codec']=='ascii':
            need(type(x)==str and x.isascii() and x.isprintable(),'ascii');x=list(x.encode('ascii'))
        need(type(x)==list and 0<len(x)<=spec['limit'] and all(integer(v,1,spec['vocab']-1) for v in x),'tokens')
        need(type(i)==list and len(i)==spec['slots'] and all(integer(v,0,len(x)-1) for v in i) and len(set(i))==len(i),'positions')
        key=H([x,i]);need(key not in encoded,'duplicate encoding');encoded.add(key)
        item=dict(id=row['id'],group=row['group'],x=x+[0]*(spec['limit']-len(x)),i=i)
        if fit:
            y=row['labels'];need(type(y)==list and len(y)==len(i) and all(v in classes for v in y),'classes')
            item['y']=[classes.index(v) for v in y]
        result.append(item)
    return result
 data=decode(train,True);test=decode(roster,False)
 rng=random.Random(plan['seed']);batches=[];size=plan['batch']
 for epoch in range(plan['epochs']):
    idx=list(range(len(data)));rng.shuffle(idx)
    for j in range(0,len(idx),size):batches.append([data[t] for t in idx[j:j+size]])
 opt=dict(algorithm='AdamW',lr=plan['lr'],weight_decay=.01,betas=[.9,.999],eps=1e-8,foreach=False,clip=1.,loss='mean-role-ce',epochs=plan['epochs'],batch=size)
 info={k:plan[k] for k in 'version core device run producer adapter train roster seed fresh parent'.split()}
 info.update(planned=len(batches),plan_batches=H([H(b) for b in batches]),optimizer=H(opt),n=len(test))
 return info,batches,test,opt

def state_hash(state):
 return H([[k,str(v.dtype),list(v.shape),sha(v.detach().cpu().contiguous().numpy().tobytes())] for k,v in sorted(state.items())])
def load_checked(torch,path,expected,identity,final,model):
 need(not path.is_symlink() and sha(path.read_bytes())==expected,'checkpoint bytes')
 obj=torch.load(path,weights_only=True,map_location='cpu')
 exact(obj,'identity state')
 need(pack(obj['identity'])==pack(identity),'foreign checkpoint')
 stored=state_hash(obj['state']);need(stored==final,'stored state')
 model.load_state_dict(obj['state'],strict=True)
 restored=state_hash(model.state_dict());need(restored==stored,'restored state')
 return stored,restored
def train_v1(spec,train,roster,plan,dest,expected_plan,expected_initial):
 info,batches,test,opt=prepare(spec,train,roster,plan)
 need(H(plan)==expected_plan,'plan changed')
 need(os.environ.get('CUDA_VISIBLE_DEVICES')=='-1' and os.environ.get('HF_HUB_OFFLINE')=='1' and os.nice(0)>=10,'isolated CPU only')
 import torch
 from torch import nn
 need(not torch.cuda.is_available() and torch.get_num_threads()<=4,'capacity')
 torch.use_deterministic_algorithms(True)
 Model=architecture(torch,spec)
 torch.manual_seed(plan['seed']);model=Model()
 initial=state_hash(model.state_dict());need(initial==expected_initial,'unexpected initialization')
 dest.mkdir()
 save(dest/'environment.json',pack(dict(run=plan['run'],job=Path(os.environ['NETCONFIG_RUN_DIR']).name,torch=torch.__version__,python=sys.version,trainer=CORE)))
 info.update(initial=initial,batch_owner=CORE,update_owner=CORE,save_owner=CORE)
 save(dest/'plan.json',pack(dict(info=info,config=opt,spec=spec,batches=[H(b) for b in batches])))
 optimizer=torch.optim.AdamW(model.parameters(),lr=opt['lr'],weight_decay=opt['weight_decay'],betas=tuple(opt['betas']),eps=opt['eps'],foreach=opt['foreach'])
 need(not optimizer.state,'warm optimizer')
 def tensor(batch,k):return torch.tensor([r[k] for r in batch],dtype=torch.long)
 before=initial;actual=[];trace=[]
 for step,b in enumerate(batches,1):
    x,i,y=(tensor(b,k) for k in ('x','i','y'))
    observed=[dict(id=r['id'],group=r['group'],x=v,i=j,y=u) for r,v,j,u in zip(b,x.tolist(),i.tolist(),y.tolist(),strict=True)]
    actual.append(H(observed));need(actual[-1]==H(b) and state_hash(model.state_dict())==before,'drift')
    optimizer.zero_grad(set_to_none=True)
    logits=model(x,i)
    loss=nn.functional.cross_entropy(logits.flatten(0,1),y.flatten())
    need(torch.isfinite(loss).item(),'nonfinite loss');loss.backward()
    need(all(p.grad is not None for p in model.parameters()),'missing gradient')
    nn.utils.clip_grad_norm_(model.parameters(),opt['clip'],error_if_nonfinite=True)
    optimizer.step()
    counts={int(optimizer.state[p]['step']) for p in model.parameters()}
    need(counts=={step} and all(p.isfinite().all() for p in model.parameters()),'step failure')
    after=state_hash(model.state_dict());need(after!=before,'no change')
    event=dict(run=info['run'],device=info['device'],core=CORE,step=step,counter=counts.pop(),skipped=False,batch=actual[-1],inputs=H([x.tolist(),i.tolist()]),before=before,after=after,loss=loss.item())
    save(dest/f'step-{step:06d}.json',pack(event));trace.append(event);before=after
 need(H(actual)==info['plan_batches'] and before!=initial,'unmatched run')
 info.update(steps=len(trace),observed_batches=H(actual),update_trace=H(trace),final=before)
 identity=dict(plan=H(plan),adapter=H(spec),run=plan['run'],device=spec['device'],core=CORE,initial=initial,trace=H(trace))
 path=dest/'final.pt'
 with path.open('xb') as h:torch.save(dict(identity=identity,state=model.state_dict()),h)
 info['checkpoint']=sha(path.read_bytes())
 def predict(net):
    net.eval();results=[]
    with torch.inference_mode():
        for j in range(0,len(test),opt['batch']):
            b=test[j:j+opt['batch']]
            scores=net(tensor(b,'x'),tensor(b,'i'))
            need(scores.isfinite().all(),'invalid prediction')
            results.extend(dict(id=row['id'],scores=z) for row,z in zip(b,scores.tolist(),strict=True))
    return pack(dict(run=plan['run'],device=spec['device'],checkpoint=info['checkpoint'],roster=info['roster'],rows=results))
 raw=predict(model);save(dest/'predictions.json',raw)
 clone=Model()
 stored,restored=load_checked(torch,path,info['checkpoint'],identity,before,clone)
 replay=predict(clone);save(dest/'replay.json',replay)
 need(raw==replay,'reload score mismatch')
 info.update(stored_state=stored,restored_state=restored,reload_ok=True,predictions=sha(raw),replay_predictions=sha(replay))
 save(dest/'producer.json',pack(info))
 return info


def architecture(torch,spec):
 nn=torch.nn
 class Model(nn.Module):
    def __init__(self):
        super().__init__();d=spec['width']
        self.tokens=nn.Embedding(spec['vocab'],d,padding_idx=0)
        self.pos=nn.Embedding(spec['limit'],d)
        self.layers=nn.ModuleList([nn.TransformerEncoderLayer(d,4,4*d,dropout=0,batch_first=True,norm_first=True,activation='gelu') for _ in range(spec['blocks'])])
        self.head=nn.Sequential(nn.LayerNorm(d),nn.Linear(d,len(spec['classes'])))
    def forward(self,x,i):
        z=self.tokens(x)+self.pos(torch.arange(x.size(1)))
        for layer in self.layers:z=layer(z,src_key_padding_mask=x.eq(0))
        return self.head(z[torch.arange(len(x))[:,None],i])
 return Model

def entry(folder,out,device,plan_sha,initial):
 need(name(device) and {p.name for p in folder.iterdir()}=={'adapter.json','plan.json','train.json','roster.json'},'input boundary')
 spec,train,roster,plan=[read(folder/(k+'.json')) for k in ('adapter','train','roster','plan')]
 need(spec['device']==device,'wrong run or device')
 return train_v1(spec,train,roster,plan,out,plan_sha,initial)
if __name__=='__main__':
 _,device,plan_sha,initial=sys.argv
 entry(Path('inputs'),Path(os.environ['NETCONFIG_OUTPUT_DIR'])/'result',device,plan_sha,initial)
