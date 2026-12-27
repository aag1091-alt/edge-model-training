"""Typed planning 1.0.0. Pure data in, a single proposed delta or filtered identifiers out."""
import json
import sys

VERSION = "planning/1"


class Withhold(Exception):
    pass


def require(condition, status="unverified"):
    if not condition:
        raise Withhold(status)


def keys(value, names):
    return type(value) is dict and value.keys() == set(names.split())


def token(value):
    return type(value) is str and value.isascii() and value.isprintable() and value and " " not in value


def generation(value):
    return type(value) is int and value >= 0


def request(intent):
    require(type(intent) is dict and intent.get("op") in ("set", "read"), "unsupported")
    op = intent["op"]
    names = ("target", "capability", "unit", "value") if op == "set" else ("target", "capability", "scope")
    require(set(intent) <= {"op", *names}, "unsupported")
    require(all(n in intent for n in names), "clarify")
    require(token(intent["target"]) and token(intent["capability"]), "clarify")
    if op == "read":
        require(intent["scope"] == "mine", "unsupported")
    else:
        require(type(intent["value"]) is int and token(intent["unit"]), "unsupported")
    return op


def resolve(targets, label):
    # Establish uniqueness on the entire authoritative roster before comparing the grant.
    require(type(targets) is list)
    identities = set()
    selected = []
    for entry in targets:
        require(keys(entry, "target identity values"))
        require(token(entry["identity"]) and token(entry["target"]) and type(entry["values"]) is dict)
        require(entry["identity"] not in identities)
        identities.add(entry["identity"])
        if entry["target"] == label:
            selected.append(entry)
    require(selected, "unsupported")
    require(len(selected) == 1, "clarify")
    return selected[0]


def rule_for(capabilities, revision, identity, field, op):
    require(keys(capabilities, "revision items") and generation(capabilities["revision"]))
    require(capabilities["revision"] == revision and type(capabilities["items"]) is list)
    rules = {}
    for item in capabilities["items"]:
        require(type(item) is dict and token(item.get("identity")) and token(item.get("capability")))
        key = (item["identity"], item["capability"])
        require(key not in rules)
        rules[key] = item
    rule = rules.get((identity, field))
    require(rule is not None and rule.get("op") == op, "unsupported")
    return rule


def scalar(intent, rule, old, binding):
    require(keys(rule, "identity capability op type unit min max step"))
    require(rule["type"] == "int" and token(rule["unit"]))
    lo, hi, step = rule["min"], rule["max"], rule["step"]
    require(all(type(n) is int for n in (lo, hi, step)) and lo <= hi and step > 0)

    def valid(n):
        return type(n) is int and lo <= n <= hi and (n - lo) % step == 0

    require(valid(old))
    new = intent["value"]
    require(intent["unit"] == rule["unit"] and valid(new), "unsupported")
    if old == new:
        return {"status": "keep", "changes": []}
    change = dict(target=intent["target"], capability=intent["capability"], unit=rule["unit"], old=old, new=new)
    return {"status": "edit", "binding": binding, "changes": [change]}


def personal(rule, collection, actor, revision):
    require(keys(rule, "identity capability op type scope"))
    require(rule["type"] == "ordered_ids" and rule["scope"] == "mine", "unsupported")
    require(keys(collection, "count rows") and generation(collection["count"]))
    rows = collection["rows"]
    require(type(rows) is list and len(rows) == collection["count"])
    seen, result = set(), []
    for row in rows:
        require(keys(row, "id owner") and token(row["id"]) and row["id"] not in seen)
        seen.add(row["id"])
        require(row["owner"] is None or token(row["owner"]))
        if row["owner"] == actor:
            result.append(row["id"])
    return {"status": "answer", "revision": revision, "ids": result}


def plan(intent, capabilities, state, permission):
    """Assumes stable plain JSON data. No adapter, draft, effect sink or approval token."""
    try:
        op = request(intent)
        require(keys(permission, "actor session revision authority identity op capability allowed")
                and permission["allowed"] is True, "denied")
        require(keys(state, "actor session revision authority complete targets") and state["complete"] is True)
        require(token(state["actor"]) and token(state["session"]))
        require(generation(state["revision"]) and generation(state["authority"]))
        binding = {k: state[k] for k in ("actor", "session", "revision", "authority")}
        require(all(type(permission[k]) is type(v) and permission[k] == v for k, v in binding.items()), "denied")
        field = intent["capability"]
        require(permission["op"] == op and permission["capability"] == field, "denied")
        record = resolve(state["targets"], intent["target"])
        identity = record["identity"]
        require(identity == permission["identity"], "denied")
        rule = rule_for(capabilities, state["revision"], identity, field, op)
        require(field in record["values"])
        value = record["values"][field]
        if op == "read":
            return personal(rule, value, state["actor"], state["revision"])
        return scalar(intent, rule, value, dict(binding, identity=identity))
    except Withhold as stop:
        return {"status": str(stop)}
    except (KeyError, TypeError, ValueError, RecursionError, OverflowError):
        return {"status": "unverified"}


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs))
    return obj


def invalid(_):
    raise Withhold("unverified")


def from_line(raw):
    try:
        require(raw.endswith(b"\n"))
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=invalid, parse_float=invalid)
        if keys(data, "intent capabilities state"):
            return {"status": "denied"}
        if not keys(data, "intent capabilities state permission"):
            return {"status": "unsupported"}
        return plan(**data)
    except (Withhold, ValueError, RecursionError, OverflowError):
        return {"status": "unverified"}


if __name__ == "__main__":
    if len(sys.argv) != 1:
        raise SystemExit(2)
    for line in sys.stdin.buffer:
        result = from_line(line)
        sys.stdout.buffer.write(json.dumps(result, sort_keys=True, separators=(",", ":")).encode("ascii") + b"\n")
        sys.stdout.buffer.flush()
