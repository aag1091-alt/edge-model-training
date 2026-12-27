"""Shared one-field validation. The host supplies independent intent, policy and state."""
from copy import deepcopy
from threading import RLock
from typing import Protocol
from .gate import Review,stop
from .primitives import eq,valid

class Policy(Protocol):
    def fields(self) -> dict: ...
    def permits(self, record:dict, field:str, value:int) -> bool: ...

class Port(Protocol):
    lock: RLock
    policy: Policy
    def read(self) -> dict: ...
    def history(self) -> list: ...
    def conditional(self, expected:dict, edit:dict) -> bool: ...

class Refusal(ValueError):pass

def need(ok,reason):
    if not ok:raise Refusal(reason)

def word(value):
    return type(value) is str and bool(value) and value.isprintable() and value.strip()==value

def plain(obj):
    if type(obj) is dict:return all(word(k) and plain(v) for k,v in obj.items())
    if type(obj) is list:return all(plain(v) for v in obj)
    return type(obj) in (int,str,bool) or obj is None

def fields_of(obj,keys):
    return type(obj) is dict and set(obj)==set(keys.split())

def spec_ok(spec):
    return (fields_of(spec,"type min max unit") and spec["type"]=="int" and
        type(spec["min"]) is type(spec["max"]) is int and spec["min"]<=spec["max"] and word(spec["unit"]))

def _evaluate(policy,state,intent,draft):
    need(plain(state) and fields_of(state,"actor session revision authority targets"),"unknown_state")
    need(word(state["actor"]) and word(state["session"]) and all(type(state[k]) is int and state[k]>=0
        for k in ("revision","authority")),"invalid_binding")
    need(plain(intent) and fields_of(intent,"target capability unit value"),"missing_intent")
    need(plain(draft) and fields_of(draft,"target capability unit value identity actor session revision authority"),
         "invalid_draft")
    t,k,v=intent["target"],intent["capability"],intent["value"]
    need(word(t) and word(k) and word(intent["unit"]) and t!="*","missing_scope")
    targets=state["targets"]
    need(type(targets) is dict and t in targets,"unknown_target")
    identities=set()
    for record in targets.values():
        need(fields_of(record,"identity capabilities grants values"),"invalid_record")
        d=record["identity"]
        need(word(d) and d not in identities,"ambiguous_identity")
        identities.add(d)
        need(type(record["grants"]) is list and all(word(i) for i in record["grants"]) and
             type(record["capabilities"]) is dict and type(record["values"]) is dict,"invalid_record")
    r=targets[t]
    expected=dict(intent,identity=r["identity"],**{j:state[j] for j in ("actor","session","revision","authority")})
    need(eq(draft,expected),"intent_or_identity_conflict")
    declared=policy.fields()
    need(type(declared) is dict and k in declared and k in r["capabilities"],"unknown_capability")
    rule=declared[k]
    live=r["capabilities"][k]
    need(spec_ok(rule) and spec_ok(live) and rule["unit"]==live["unit"]==intent["unit"]
         and rule["min"]<=live["min"]<=live["max"]<=rule["max"],"invalid_capability")
    need(k in r["grants"],"permission_denied")
    need(k in r["values"] and valid(live,r["values"][k]) and valid(live,v),"invalid_value")
    need(policy.permits(deepcopy(r),k,v) is True,"local_constraint")
    delta={} if eq(r["values"][k],v) else {k:v}
    return dict(status="preview" if delta else "keep",request=dict(intent=intent,draft=draft),
        revision=state["revision"],identity=r["identity"],current=r["values"][k],
        capability=live,delta=delta,writes=0)

def validate(policy,state,intent,draft):
    """No write or approval. Source-of-truth values are never filled from a draft."""
    try:return deepcopy(_evaluate(policy,state,intent,draft))
    except Refusal as exc:return stop(str(exc))
    except (KeyError,TypeError,ValueError,AttributeError,OverflowError,RecursionError):
        return stop("invalid_input")

def observe(before,after,edit,events):
    """Verify all objects, the exact change, the ordered effect and its destination."""
    try:
        expected=deepcopy(before)
        t,k=edit["target"],edit["capability"]
        row=expected["targets"][t]
        if eq(row["values"][k],edit["value"]):return False
        row["values"][k]=edit["value"]
        expected["revision"]+=1
        only=dict(target=t,identity=row["identity"],capability=k,before=before,after=expected)
        return plain(after) and plain(events) and eq(after,expected) and eq(events,[only])
    except (KeyError,ValueError,TypeError,RecursionError):return False

class _Store:
    def __init__(self,port):
        self.port=port
        self.lock=port.lock
    @property
    def revision(self):return self.port.read().get("revision")
    def plan(self,packet):
        before=self.port.read()
        view=validate(self.port.policy,before,packet["intent"],packet["draft"])
        if view["status"]!="preview":return view,None
        return view,dict(snapshot=before,packet=deepcopy(packet),history=self.port.history())
    def apply(self,bound):
        before,history=bound["snapshot"],bound["history"]
        edit=bound["packet"]["intent"]
        if not eq(history,self.port.history()):return stop("stale_history","conflict")
        try:
            accepted=self.port.conditional(before,deepcopy(edit))
            after=self.port.read()
            log=self.port.history()
            if accepted is False and eq(log,history):return stop("boundary_rejected","conflict")
            if (accepted is True and eq(log[:len(history)],history)
                and observe(before,after,edit,log[len(history):])):
                return dict(status="verified",writes=1,readback=after["targets"][edit["target"]]["values"][edit["capability"]])
        except (OSError,KeyError,TypeError,ValueError):
            pass
        return dict(status="unresolved",writes=None,reason="incomplete_or_unexpected_history")

class Session:
    """One pending approval. A new review replaces the old one."""
    def __init__(self,port):
        self._gate=Review(_Store(port))
    def preview(self,intent,draft):
        return self._gate.preview([dict(intent=intent,draft=draft)])
    def commit(self,displayed,response):
        try:
            compatible=plain(displayed)
        except RecursionError:
            compatible=False
        if not compatible:
            return self._gate.commit({},None)
        reply=self._gate.commit(displayed,response)
        if response=="CANCEL" and reply.get("reason")=="explicit_approval_required":
            return stop("cancelled","cancelled")
        return reply
