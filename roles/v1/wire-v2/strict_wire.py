"""Wire v2 preflight 1.0.0. No tensor construction, prediction or scoring."""
import hashlib
import json
import re
from pathlib import Path

VERSION = 'wire2-preflight-1.0.0'
CORE = '63d998981060e8f0fad2c2e3e76cb9d021c201610bd03d29d0c01161359e01f7'
CLASSES = ('target', 'protected', 'neutral')
RESERVED = set('and or then instead both either'.split())
ATOM = r'[a-z0-9][a-z0-9_/-]*'


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def object_only(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), 'duplicate key')
    return obj


def parse(raw):
    require(type(raw) is bytes, 'bytes required')
    return json.loads(raw.decode('utf-8'), object_pairs_hook=object_only)


def keys(obj, names):
    require(type(obj) is dict and set(obj) == set(names.split()), 'schema')


def adapter(device):
    require(device in ('switch', 'camera'), 'device')
    return dict(device=device, codec='ascii', classes=list(CLASSES), vocab=256,
                limit=128, slots=2, width=128, blocks=5)


def pin(obj):
    return digest(json.dumps(obj, sort_keys=True, separators=(',', ':'),
                             allow_nan=False).encode())


def syntax(device, request, names):
    # Validate public clause structure only. No role inference or label selection.
    require(not re.search(r'\b(?:or|either)\b', request), 'alternative')
    for part in re.split(r'; *|\. +| (?:and|then) ', request.strip().removesuffix('.')):
        part = part.strip()
        if part in ('cancel', 'cancel the change', 'cancel the request', 'no change',
                    'protect both', 'keep both unchanged'):
            continue
        noun = 'port' if device == 'switch' else 'photo'
        lock = re.fullmatch(r'keep '+noun+r' (.+) unchanged|protect '+noun+r' (.+)', part)
        if not lock and device == 'camera':
            lock = re.fullmatch(r'protect the (.+) photo', part)
        if lock:
            ref = next(x for x in lock.groups() if x)
        elif device == 'switch':
            edit = re.fullmatch(r'(?:instead |do not )?(?:set|change) port (.+) (?:access|voice) vlan to ([1-9][0-9]{0,3})', part)
            require(edit and int(edit[2]) <= 4094, 'switch clause')
            ref = edit[1]
        else:
            edit = re.fullmatch(r'(?:instead |do not )?(?:add|include) (?:the (.+) photo|photo (.+)) to album', part)
            require(edit, 'camera clause')
            ref = edit[1] or edit[2]
        require(ref in names, 'reference')


def positions(device, raw):
    adapter(device)
    require(type(raw) is bytes and 1 <= len(raw) <= 128, 'length')
    require(all(32 <= b <= 126 for b in raw), 'printable')
    require(raw.count(b'|') == 2, 'layout')
    left, right, query = raw.decode('ascii').lower().split('|')
    names = set()
    for entry in (left, right):
        for j, name in enumerate(entry.split(',')):
            pattern = ATOM + ('(?: '+ATOM+')*' if j else '')
            require(re.fullmatch(pattern, name) and not RESERVED.intersection(name.split()), 'inventory')
            require(name not in names, 'collision')
            names.add(name)
    syntax(device, query, names)
    return [0, raw.index(b'|') + 1]


def validate(device, split, document, visible, commitment):
    """All-or-nothing. Caller independently pins the ordered public lines."""
    spec = adapter(device)
    require(split in ('train', 'roster'), 'split')
    require(type(visible) is bytes and digest(visible) == commitment, 'visible pin')
    require(visible.endswith(b'\n'), 'framing')
    lines = [line.removesuffix(b'\r') for line in visible[:-1].split(b'\n')]
    doc = parse(document)
    keys(doc, 'device split adapter records')
    require((doc['device'], doc['split'], doc['adapter']) == (device, split, pin(spec)), 'identity')
    rows = doc['records']
    require(type(rows) is list and len(rows) == len(lines), 'count')
    seen = set()
    ids = set()
    for row, wire in zip(rows, lines):
        keys(row, 'device group id input positions'+(' labels' if split == 'train' else ''))
        require(row['device'] == device, 'device')
        for k in ('id', 'group'):
            v = row[k]
            require(type(v) is str and re.fullmatch(r'[A-Za-z0-9._-]{1,96}', v) and v not in ('.','..'), 'name')
        require(row['id'] not in ids and wire not in seen, 'duplicate')
        ids.add(row['id'])
        seen.add(wire)
        text = row['input']
        require(type(text) is str and text.isascii() and text.encode('ascii') == wire, 'byte mismatch')
        expected = positions(device, wire)
        offsets = row['positions']
        require(type(offsets) is list and all(type(i) is int for i in offsets)
                and offsets == expected, 'offset')
        if split == 'train':
            y = row['labels']
            require(type(y) is list and len(y) == 2 and all(k in CLASSES for k in y)
                    and y.count('target') <= 1, 'roles')
    return doc


def prepare(core, device, train_args, roster_args, plan):
    """Trusted pinned R138 module in a clean process. Return preparation only."""
    require(core.CORE == CORE and digest(Path(core.__file__).read_bytes()) == CORE, 'core')
    train = validate(device, 'train', *train_args)
    roster = validate(device, 'roster', *roster_args)
    return core.prepare(adapter(device), train, roster, plan)


if __name__ == '__main__':
    import sys
    _, dev, kind, manifest, stream, expected = sys.argv
    checked = validate(dev, kind, Path(manifest).read_bytes(), Path(stream).read_bytes(), expected)
    print(json.dumps(dict(version=VERSION, device=dev, split=kind, count=len(checked['records']),
                          manifest=pin(checked), visible=expected, adapter=checked['adapter'])))

