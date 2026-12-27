"""Unmodified primitive validators extracted from the local shared schema and prior observer."""
import json

TYPES = {"bool": bool, "str": str, "int": int}

def valid(rule, value):
    if type(value) is not TYPES[rule["type"]]:
        return False
    if type(value) is str and (not value.isprintable() or len(value) > rule.get("max_length", 256)):
        return False
    if "min" in rule and not rule["min"] <= value <= rule["max"]:
        return False
    return value not in rule.get("exclude", ()) and ("choices" not in rule or value in rule["choices"])

def wire(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)

def eq(a,b):return wire(a)==wire(b)
