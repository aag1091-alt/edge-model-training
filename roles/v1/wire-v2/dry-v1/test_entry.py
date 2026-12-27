"""Exercise the dry boundary with the public, fictional Wire v2 fixture."""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ENTRY = HERE / "entry.py"
CORE = HERE.parents[1] / "core/train.py"
WIRE = HERE.parent / "strict_wire.py"
toy = runpy.run_path(str(HERE.parent / "test_wire.py"))
entry = toy["load"]("dry_entry", ENTRY,
                    "91bc14948e6d2bf28d2c2dc57464e20f40f018c0a27e22cd817a61ebecddb2cd")
wire = toy["wire"]
pack = toy["core"].pack


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def example(root, device, fault=None):
    folder = root / "inputs"
    folder.mkdir()
    adapter = wire.adapter(device)
    train, visible, _ = toy["fixture"](device, "train")
    roster, other, _ = toy["fixture"](device, "roster")
    if fault == "offset":
        train["records"][-1]["positions"] = [0, 1]
    if fault == "overlap":
        roster["records"][0]["group"] = train["records"][0]["group"]
    plan = dict(version="roles-1.0.0", device=device, run="dry-" + device,
                producer="preflight", core=digest(CORE), adapter=wire.pin(adapter),
                train=wire.pin(train), roster=wire.pin(roster), seed=entry.SEEDS[device],
                fresh=True, parent=None, batch=32, epochs=1, lr=0.001)
    if fault == "plan":
        plan["epochs"] = 2
    for name, obj in [("adapter", adapter), ("train", train), ("roster", roster), ("plan", plan)]:
        (folder / (name + ".json")).write_bytes(pack(obj))
    (folder / "train.txt").write_bytes(visible)
    (folder / "roster.txt").write_bytes(other)
    # Self-generated commitments are suitable only for this fictional test.
    commit = root / "commit.json"
    commit.write_bytes(pack(dict(version=entry.VERSION, device=device, entry=digest(ENTRY),
                                 core=digest(CORE), validator=digest(WIRE),
                                 files={p.name: digest(p) for p in folder.iterdir()})))
    return device, folder, commit, digest(commit), CORE, WIRE


class DryTests(unittest.TestCase):
    def test_cli(self):
        for dev in entry.SEEDS:
            with tempfile.TemporaryDirectory() as tmp:
                args = example(Path(tmp), dev)
                cmd = [sys.executable, "-I", "-S", "-B", ENTRY, *args]
                raw = subprocess.check_output(cmd, cwd=tmp)
                self.assertEqual(raw, subprocess.check_output(cmd, cwd=tmp))
                receipt = json.loads(raw)
                self.assertIs(receipt["fit_allowed"], False)
                self.assertEqual(receipt["commit"], args[3])
                self.assertEqual((receipt["train"], receipt["roster"], receipt["batches"]), (2, 1, 1))
                cmd[-3] = "0" * 64
                rejected = subprocess.run(cmd, cwd=tmp, capture_output=True)
                self.assertNotEqual(rejected.returncode, 0)
                self.assertEqual(rejected.stdout, b"")
                self.assertIn(b"digest mismatch", rejected.stderr)

    def test_recommitted_errors(self):
        for fault, reason in [("offset", "offset"), ("overlap", "overlap group"), ("plan", "dry plan")]:
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as tmp:
                args = example(Path(tmp), "switch", fault)
                with self.assertRaisesRegex(ValueError, reason):
                    entry.dry(*args)

    def test_snapshot(self):
        for change in (False, True):
            with tempfile.TemporaryDirectory() as tmp:
                args = example(Path(tmp), "camera")
                original = entry.module
                checked = []
                calls = []

                def instrument(path, raw, pin):
                    module = original(path, raw, pin)
                    if path == WIRE:
                        validate = module.validate

                        def record(*values):
                            result = validate(*values)
                            checked.append(result)
                            return result

                        module.validate = record
                    else:
                        prepare = module.prepare

                        def observe(spec, train, roster, plan):
                            calls.append((train, roster))
                            return prepare(spec, train, roster, plan)

                        module.prepare = observe
                        if change:
                            (args[1] / "train.txt").write_bytes(b"changed")
                    return module

                with patch.object(entry, "module", instrument):
                    if change:
                        with self.assertRaisesRegex(ValueError, "digest mismatch"):
                            entry.dry(*args)
                        self.assertEqual(calls, [])
                    else:
                        self.assertIs(entry.dry(*args)["fit_allowed"], False)
                        self.assertEqual(len(calls), 1)
                        self.assertIs(calls[0][0], checked[0])
                        self.assertIs(calls[0][1], checked[1])
                self.assertEqual(len(checked), 2)
                self.assertNotIn("torch", sys.modules)


if __name__ == "__main__":
    unittest.main()
