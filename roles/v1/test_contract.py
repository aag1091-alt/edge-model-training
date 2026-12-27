"""Verify preparation without importing PyTorch or loading device data."""
import unittest
from copy import deepcopy
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "core"))
import train


class Contract(unittest.TestCase):
    def setUp(self):
        self.spec = dict(device="toy", codec="ascii", classes=["x", "y"],
                         vocab=128, limit=6, slots=2, width=8, blocks=1)
        self.fit = dict(device="toy", split="train", records=[
            dict(id=f"r{i}", group="fit", device="toy", input=s,
                 positions=[0, 2], labels=["x", "y"])
            for i, s in enumerate(["a-b", "b-c", "c-a"])])
        self.roster = dict(device="toy", split="roster", records=[
            dict(id="q", group="new", device="toy", input="d-e", positions=[0, 2])])

    def build(self, **changes):
        for doc in self.fit, self.roster:
            doc["adapter"] = train.H(self.spec)
        plan = dict(version=train.VERSION, core=train.CORE, device="toy",
                    run="check", producer="test", seed=81, fresh=True,
                    parent=None, batch=2, epochs=2, lr=0.001,
                    adapter=train.H(self.spec), train=train.H(self.fit),
                    roster=train.H(self.roster))
        plan.update(changes)
        return train.prepare(self.spec, self.fit, self.roster, plan)

    def test_formats_and_batches(self):
        _, batches, roster, _ = self.build()
        self.assertEqual([len(b) for b in batches], [2, 1, 2, 1])
        self.assertEqual(roster[0]["x"], [100, 45, 101, 0, 0, 0])
        self.assertNotIn("y", roster[0])
        self.spec["codec"] = "ids"
        for doc in self.fit, self.roster:
            for row in doc["records"]:
                row["input"] = list(row["input"].encode("ascii"))
        self.assertEqual(self.build()[1:3], (batches, roster))

    def test_manifest_and_isolation(self):
        for change in [dict(core="wrong"), dict(device="other"), dict(train="stale"),
                       dict(parent="previous"), dict(fresh=False), dict(epochs=0)]:
            with self.subTest(fields=change), self.assertRaises(ValueError):
                self.build(**change)

    def test_roster(self):
        original = deepcopy(self.roster)
        for change in [dict(group="fit"), dict(id="r0"), dict(input="a-b"),
                       dict(labels=["x","y"]), dict(positions=[1,1]),
                       dict(positions=[0,3]), dict(input="1234567")]:
            self.roster = deepcopy(original)
            self.roster["records"][0].update(change)
            with self.subTest(fields=change), self.assertRaises(ValueError):
                self.build()

    def test_class_order(self):
        self.fit["records"][0]["labels"] = ["x", "unknown"]
        with self.assertRaises(ValueError):
            self.build()


if __name__ == "__main__":
    unittest.main()
