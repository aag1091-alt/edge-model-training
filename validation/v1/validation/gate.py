"""One pending review in one trusted, locked, local session."""
import json
from secrets import token_hex


def seal(obj):
    return json.dumps(obj, separators=(",", ":"), allow_nan=False).encode("ascii")


def stop(reason, status="refuse"):
    return {"status": status, "reason": reason, "writes": 0}


class Review:
    def __init__(self, store):
        self.store = store
        self._pending = None

    def preview(self, args):
        with self.store.lock:
            self._pending = None
            if len(args) != 1:
                return stop("one_request_required", "clarify")
            view, intent = self.store.plan(args[0])
            if intent is not None:
                view["approval"] = "APPROVE " + token_hex(8).upper()
                # The phrase is a one-use handle. Bind the full display and hidden
                # identifiers separately. Neither is taken from the later caller.
                self._pending = (self.store, seal(view), seal(intent))
            return view

    def commit(self, displayed, response):
        with self.store.lock:
            pending, self._pending = self._pending, None
            if pending is None:
                return stop("no_pending_review")
            store, frozen, bound = pending
            if self.store is not store:
                return stop("different_instance")
            try:
                if seal(displayed) != frozen:
                    return stop("changed_preview")
            except (TypeError, ValueError, RecursionError):
                return stop("changed_preview")
            saved = json.loads(frozen)
            phrase = saved.pop("approval")
            if type(response) is not str or response != phrase:
                return stop("explicit_approval_required")
            if store.revision != saved["revision"]:
                return stop("stale_approval", "conflict")
            actual, intent = store.plan(saved["request"])
            if intent is None:
                return actual
            if seal(actual) != seal(saved) or seal(intent) != bound:
                return stop("changed_context", "conflict")
            return store.apply(intent)


def interact(store, args, blocked):
    def emit(data):
        if blocked:
            raise RuntimeError("Offline guard triggered")
        print(json.dumps({"simulation_only": True, **data}, allow_nan=False,
                         indent=2 if sys.stdout.isatty() else None), flush=True)

    import sys
    gate = Review(store)
    offer = gate.preview(args)
    emit(offer)
    if "approval" not in offer:
        return
    if sys.stdout.isatty():
        print("Copy the whole APPROVE phrase to change memory only. Press Enter to decline.", flush=True)
    try:
        reply = input()
    except (EOFError, KeyboardInterrupt):
        reply = None
    emit(gate.commit(offer, reply))
