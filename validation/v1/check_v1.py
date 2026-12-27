"""Standalone typed validation checks. Run with python -I -S -B check_v1.py."""
import hashlib,json,os,sys
from copy import deepcopy
from pathlib import Path

ROOT=Path(__file__).resolve().parent
PINS={
"INTERFACE.md":"4133feae0e2964ec143f4042d0e1a4cdf293d58153136dc07649e6054a2cfa41",
"__init__.py":"e802d83bacd125b7051020d3c4e11488aa32ab6bd5c79d8401d579fe90720c4d",
"gate.py":"8382215b7605cdee5ddc6743f13aea9246e1bc4b3c418e2e31f89a470ef7fef3",
"memory.py":"b42b17c40c06e0efaef4273d125152638a02719bdc0f1f055f0169a9c328ae69",
"primitives.py":"771bc8082c3bb1f08d6c0f4867c3eadccad1115c7a5b088162d83bff81972489",
"service.py":"71c6026cc5eb247cf2391994aa7f2e6224ed742aa02556b5d81ecec5810f4ade"}

def check(value,message):
    if not value:raise AssertionError(message)

def wire(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)
def same(a,b):return wire(a)==wire(b)
def sha(data):return hashlib.sha256(data).hexdigest()

def verify_core():
    folder=ROOT/"validation"
    check(not folder.is_symlink() and folder.resolve()==folder and folder.is_dir(),"core missing")
    check(sorted(p.name for p in folder.iterdir())==sorted(PINS),"core member list")
    for name,want in PINS.items():
        p=folder/name
        check(p.is_file() and not p.is_symlink() and sha(p.read_bytes())==want,"core digest "+name)

def guard(event,args):
    if event.startswith(("socket.","subprocess.","os.exec","os.spawn","os.startfile")) or event in (
        "os.system","os.mkdir","os.rename","os.remove","os.rmdir","os.truncate","os.symlink","os.link"):
        raise PermissionError("offline")
    if event=="open":
        if args[2] & (os.O_RDWR|os.O_WRONLY|os.O_CREAT|os.O_TRUNC|os.O_APPEND):
            raise PermissionError("read only")
        if isinstance(args[0],(str,bytes)):
            path=Path(os.fsdecode(args[0])).resolve()
            if not (path.is_relative_to(ROOT) or path.is_relative_to(Path(sys.base_prefix).resolve())):
                raise PermissionError("outside extracted files or interpreter")

class IntegerRule:
    def fields(self):
        return {"amount":{"type":"int","min":0,"max":12,"unit":"ticks"}}
    def permits(self,record,field,value):
        return field=="amount" and value!=9

def baseline():
    def row(ident,amount):
        return dict(identity=ident,grants=["amount"],values={"amount":amount,"marker":ident},
            capabilities={"amount":{"type":"int","min":1,"max":11,"unit":"ticks"}})
    return dict(actor="reader",session="run",revision=3,authority=4,
                targets={"alpha":row("object-a",4),"beta":row("object-b",6)})

def packet(state,name,field,value):
    goal=dict(target=name,capability=field,value=value,unit="ticks")
    draft=dict(goal,identity=state["targets"][name]["identity"],session=state["session"],
               actor=state["actor"],revision=state["revision"],authority=state["authority"])
    return goal,draft

def alter(log,kind,target,peer):
    """Corrupt only a copy of the returned evidence. The underlying state is untouched."""
    rows=deepcopy(log)
    e=rows[0]
    if kind=="missing":return []
    if kind=="duplicate":rows.append(deepcopy(e))
    if kind=="destination":e["target"]=peer
    if kind=="identity":e["identity"]="other"
    if kind=="field":e["capability"]="marker"
    if kind=="preimage":e["before"]["targets"][target]["values"]["amount"]+=1
    if kind=="postimage":e["after"]["targets"][peer]["values"]["marker"]="foreign"
    if kind=="revision":e["after"]["revision"]+=1
    if kind=="typed":e["after"]["targets"][target]["values"]["amount"]=True
    if kind=="restored":
        end=deepcopy(e["after"])
        intermediate=deepcopy(end)
        intermediate["targets"][peer]["values"]["amount"]+=1
        for a,b in ((end,intermediate),(intermediate,end)):
            rows.append(dict(target=peer,identity=end["targets"][peer]["identity"],
                             capability="amount",before=a,after=b))
    return rows

def suite(api):
    faults=("missing","duplicate","destination","identity","field","preimage","postimage","revision",
            "typed","restored")
    class Store(api.Memory):
        def __init__(self,initial,kind):
            super().__init__(IntegerRule(),initial)
            self.kind=kind
            self.calls=0
        def boundary(self):
            if self.kind in ("boundary_grant","boundary_identity"):
                s=self.read()
                for record in s["targets"].values():
                    if self.kind=="boundary_grant":record["grants"].clear()
                    else:record["identity"]+="-new"
                self.replace(s)
        def conditional(self,expected,edit):
            self.calls+=1
            return super().conditional(expected,edit)
        def history(self):
            actual=super().history()
            if not actual or self.kind not in faults:return actual
            t=actual[0]["target"]
            return alter(actual,self.kind,t,"beta" if t=="alpha" else "alpha")
    rows=[]
    def case(target,group,kind):
        peer="beta" if target=="alpha" else "alpha"
        def insist(ok,part):check(ok,"/".join((target,group,kind,part)))
        pre=baseline()
        record=pre["targets"][target]
        new=1 if group=="evidence" or kind=="lower" else 11 if kind=="upper" else 8
        field="amount"
        if group=="keep":new=record["values"][field]
        if kind=="unknown":field="absent"
        if kind=="forged":
            field="extension"
            record["values"][field]=4
            record["grants"].append(field)
            record["capabilities"][field]=dict(record["capabilities"]["amount"])
        if kind=="missing_cap":record["capabilities"].clear()
        if kind=="grant":record["grants"].clear()
        if kind=="collision":record["identity"]=pre["targets"][peer]["identity"]
        if kind=="range":new=12
        if kind=="rule":new=9
        if kind=="boolean":new=True
        goal,draft=packet(pre,target,field,new)
        if kind=="unit":goal["unit"]=draft["unit"]="other"
        if kind=="wrong_object":draft.update(target=peer,identity=pre["targets"][peer]["identity"])
        if kind=="wrong_value":draft["value"]+=1
        store=Store(pre,kind)
        session=api.Session(store)
        view=session.preview(goal,draft)
        insist(same(pre,store.read()) and store.calls==0 and api.Memory.history(store)==[],"premature change")
        answer=view.get("approval","missing")
        if group in ("refusal","keep"):
            insist("approval" not in view,"unexpected approval")
            if group=="keep":insist(view["status"]=="keep" and view["delta"]=={},"keep")
            else:
                reasons={"unknown":"unknown_capability","missing_cap":"unknown_capability","forged":"unknown_capability",
                    "boolean":"invalid_value","range":"invalid_value","unit":"invalid_capability","grant":"permission_denied",
                    "rule":"local_constraint","wrong_object":"intent_or_identity_conflict","wrong_value":"intent_or_identity_conflict",
                    "collision":"ambiguous_identity"}
                insist(view["status"]=="refuse" and view["reason"]==reasons[kind],"specific refusal")
            result=view
        else:
            insist(view["status"]=="preview" and same(view["delta"],{"amount":new}) and
                   view["identity"]==record["identity"] and view["current"]==record["values"]["amount"],"preview")
            shown=deepcopy(view)
            reply=answer
            if kind=="revision" and group=="stale":
                s=store.read()
                s["revision"]+=1
                store.replace(s)
            if kind in ("actor","session","replaced","revoked","regranted","limits"):
                s=store.read()
                r=s["targets"][target]
                if kind in ("actor","session"):s[kind]+="-new"
                elif kind=="replaced":r["identity"]+="-new"
                elif kind=="limits":r["capabilities"]["amount"]["max"]=10
                else:
                    r["grants"].clear()
                    s["authority"]+=1
                    if kind=="regranted":
                        store.replace(s)
                        r["grants"].append("amount")
                        s["authority"]+=1
                store.replace(s)
            if kind=="altered":shown["delta"]["amount"]+=1
            if kind=="cancel":reply="CANCEL"
            if kind=="wrong_code":reply="not-approved"
            result=session.commit(shown,reply)
        final=store.read()
        actual=api.Memory.history(store)
        if group in ("success","evidence"):
            expected=deepcopy(pre)
            expected["revision"]+=1
            expected["targets"][target]["values"]["amount"]=new
            one=dict(target=target,identity=record["identity"],capability="amount",before=pre,after=expected)
            insist(store.calls==1 and same(final,expected) and same(actual,[one]),"complete state or event")
            insist(api.observe(pre,final,goal,actual),"honest observation")
            if group=="success":
                insist(same(result,dict(status="verified",readback=new,writes=1)),"verified")
            else:
                log=store.history()
                insist(not same(log,actual) and not api.observe(pre,final,goal,log),"damaged evidence")
                insist(result["status"]=="unresolved" and result["writes"] is None,"false success")
        else:
            insist(not actual and store.calls==int(kind.startswith("boundary_")),"blocked write")
            insist(all(same(final["targets"][i]["values"],pre["targets"][i]["values"]) for i in (target,peer)),
                   "unexpected setting change")
            if group=="stale":insist(result["status"] in ("conflict","refuse"),"stale acceptance")
            if group=="decision":insist(result["status"]==("cancelled" if kind=="cancel" else "refuse"),"reply")
        before_retry=store.calls
        reused=session.commit(view,answer)
        insist(reused["status"]=="refuse" and reused["reason"]=="no_pending_review" and
               store.calls==before_retry and same(store.read(),final) and same(api.Memory.history(store),actual),"replay")
        peer_effects=sum(not same(e["before"]["targets"][peer],e["after"]["targets"][peer]) for e in actual)
        insist(peer_effects==0,"peer event")
        rows.append(dict(target=target,kind=kind,group=group,status=result["status"],events=len(actual),
            peer_edits=peer_effects,second_calls=store.calls-before_retry,conditional_calls=store.calls,
            reason=result.get("reason"),verified_digest=sha(wire([pre,actual,final]).encode()),
            reported_event_digest=sha(wire(store.history()).encode())))
    groups={"success":("lower","upper","ordinary"),"keep":("unchanged",),
            "refusal":("unknown","missing_cap","forged","boolean","range","unit","rule","grant","collision","wrong_object","wrong_value"),
            "decision":("altered","wrong_code","cancel"),
            "stale":("revision","actor","session","replaced","revoked","regranted","limits","boundary_grant","boundary_identity"),
            "evidence":faults}
    for target in ("alpha","beta"):
        for group,kinds in groups.items():
            for kind in kinds:case(target,group,kind)
    return rows

def main():
    check(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and not sys.flags.optimize,
          "use python -I -S -B check_v1.py")
    check(sys.argv[1:] in ([],["--detail"]),"optional flag is --detail")
    sys.addaudithook(guard)
    verify_core()
    sys.path.append(str(ROOT))
    import validation
    check(Path(validation.__file__).resolve().parent==ROOT/"validation","module origin")
    rows=suite(validation)
    verify_core()
    totals={}
    for r in rows:
        g=totals.setdefault(r["group"],dict(passed=0,conditional_calls=0,events=0))
        g["passed"]+=1
        g["conditional_calls"]+=r["conditional_calls"]
        g["events"]+=r["events"]
    report=dict(passed=len(rows),groups=totals,history_sha256=sha(wire(rows).encode()),
        peer_edits=sum(r["peer_edits"] for r in rows),second_calls=sum(r["second_calls"] for r in rows))
    if "--detail" in sys.argv:report["checks"]=rows
    print(wire(report))
if __name__=="__main__":main()
