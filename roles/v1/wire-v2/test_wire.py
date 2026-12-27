"""Fictional wire checks only. No fitting, model imports or device fixtures."""
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent


def load(name, path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise RuntimeError("Unexpected source digest")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


wire = load("wire", HERE / "strict_wire.py",
            "b24ed90d0a0426de6d80b4a9d6ab80a6233082dfb7aa4c23a061b00d49933a2a")
core = load("trainer", HERE.parent / "core/train.py", wire.CORE)


def fixture(device, split):
    # The expected stream is fixed separately from the document.
    if split == "train":
        stream = b"ax|by|cancel\ncu|dv|no change\r\n"
        texts = ["ax|by|cancel", "cu|dv|no change"]
    else:
        stream = b"ef|gh|cancel\n"
        texts = ["ef|gh|cancel"]
    rows = []
    for i, text in enumerate(texts):
        row = dict(device=device, group=split, id=split + str(i),
                   input=text, positions=[0, 3])
        if split == "train":
            row["labels"] = ["neutral", "neutral"]
        rows.append(row)
    doc = dict(device=device, split=split, adapter=core.H(wire.adapter(device)), records=rows)
    return doc, stream, hashlib.sha256(stream).hexdigest()


def args(item):
    doc, stream, digest = item
    return core.pack(doc), stream, digest


class Contract(unittest.TestCase):
    def test_prepare(self):
        for dev in ("switch", "camera"):
            train, roster = (fixture(dev, k) for k in ("train", "roster"))
            plan = dict(version=core.VERSION, core=wire.CORE, device=dev, run="toy",
                        producer="toy", adapter=train[0]["adapter"], train=core.H(train[0]),
                        roster=core.H(roster[0]), seed=0, fresh=True, parent=None,
                        batch=2, epochs=1, lr=0.001)
            info, batches, held, _ = wire.prepare(core, dev, args(train), args(roster), plan)
            self.assertEqual((info["n"], len(batches[0])), (1, 2))
            self.assertNotIn("y", held[0])
            roster[0]["records"][0]["group"] = "train"
            plan["roster"] = core.H(roster[0])
            with self.assertRaisesRegex(ValueError, "parent overlap"):
                wire.prepare(core, dev, args(train), args(roster), plan)
            roster[0]["records"][0]["group"] = "roster"
            plan["roster"] = core.H(roster[0])
            train[0]["records"][-1]["positions"] = [0, 1]
            plan["train"] = core.H(train[0])
            # R138 alone accepts distinct in-range offsets away from entry starts.
            core.prepare(wire.adapter(dev), train[0], roster[0], plan)
            with self.assertRaisesRegex(ValueError, "offset"):
                wire.prepare(core, dev, args(train), args(roster), plan)

    def test_reject_before_prepare(self):
        for dev in ("switch", "camera"):
            for split, key, bad in [
                ("train", "positions", [False, 3]), ("train", "positions", [0, 3.0]),
                ("train", "labels", ["target", "target"]), ("train", "id", "train0"),
                ("roster", "labels", ["neutral", "neutral"]), ("roster", "input", "xx"),
            ]:
                pair = {k: fixture(dev, k) for k in ("train", "roster")}
                pair[split][0]["records"][-1][key] = bad
                with self.subTest(dev=dev, key=key, value=bad), patch.object(core, "prepare") as call:
                    with self.assertRaises(ValueError):
                        wire.prepare(core, dev, args(pair["train"]), args(pair["roster"]), {})
                    call.assert_not_called()

    def test_integrity(self):
        for dev in ("switch", "camera"):
            doc, stream, digest = args(fixture(dev, "train"))
            duplicate = b'{"split":"train",' + doc[1:]
            for payload, raw, pin in [(doc, stream, "0"*64), (duplicate, stream, digest),
                                      (doc, stream[:-1], wire.digest(stream[:-1])),
                                      (doc, stream[::-1], digest)]:
                with self.assertRaises(ValueError):
                    wire.validate(dev, "train", payload, raw, pin)

    def test_wire(self):
        for dev in ("switch", "camera"):
            full = b"a"*119 + b"|b|cancel"
            self.assertEqual(wire.positions(dev, full), [0, 120])
            for raw in (b"x"+full, b"A|a|cancel", b"a|b|cancel\t", b"a|b|c|cancel",
                        b"a|either|cancel", b"a|b|unknown"):
                with self.assertRaises(ValueError):
                    wire.positions(dev, raw)


if __name__ == "__main__":
    unittest.main()
