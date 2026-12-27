"""Generic in-memory conditional write port. All initialization comes from the caller."""
from copy import deepcopy
from threading import RLock
from .primitives import eq

class Memory:
    def __init__(self,policy,state):
        self.lock=RLock()
        self.policy=policy
        self._state=deepcopy(state)
        self._history=[]
    def read(self):
        with self.lock:return deepcopy(self._state)
    def history(self):
        with self.lock:return deepcopy(self._history)
    def replace(self,state):
        """Trusted host intervention. Never exposed as part of the proposal."""
        with self.lock:self._state=deepcopy(state)
    def boundary(self):
        """Subclass hook for a simulated change immediately before the conditional write."""
    def conditional(self,expected,edit):
        from .service import validate
        with self.lock:
            self.boundary()
            now=self.read()
            if not eq(now,expected):return False
            t,k=edit["target"],edit["capability"]
            row=now["targets"][t]
            binding={j:now[j] for j in ("actor","session","revision","authority")}
            packet=dict(edit,identity=row["identity"],**binding)
            if validate(self.policy,now,edit,packet)["status"]!="preview":return False
            self._state["targets"][t]["values"][k]=edit["value"]
            self._state["revision"]+=1
            self._history.append(dict(target=t,identity=row["identity"],capability=k,before=now,after=self.read()))
            return True
