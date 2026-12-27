import csv
import sys
import tempfile
import unittest
from pathlib import Path

folder = Path(__file__).resolve().parent
sys.path[:0] = [str(folder), str(folder.parent)]
from stats import write_stats


def synthetic_rows():
    names = [f"D{i:02}" for i in range(1, 12)] + [f"V{i:02}" for i in range(1, 5)]
    return [
        dict(id=name, mode="live", label="BLOCK" if i % 2 else "PASS",
             baseline="PASS", improved="REVIEW" if name == "V01" else "PASS",
             final="PASS", baseline_seconds=i, improved_seconds=i + 1)
        for i, name in enumerate(names, 1)
    ]


def load(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


class SplitTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name)
        self.rows = synthetic_rows()
        for row in self.rows:
            if row["id"] in ("D09", "D10", "D11"):
                row["label"] = "PASS"

    def test_split_counts_and_retained_record(self):
        write_stats(self.rows[::-1], self.out)
        pairs = load(self.out / "pairs.csv")
        self.assertEqual(len(pairs), 15)
        self.assertEqual([r["id"] for r in pairs if r["in_distinct"] == "0"], ["D09"])
        self.assertEqual([r["id"] for r in pairs if r["in_unseen_holdout"] == "1"],
                         ["V02", "V03", "V04"])
        data = load(self.out / "metrics.csv")
        self.assertEqual(len(data), 12)
        stats = {r["split"]: r for r in data if r["group"] == "improved"}
        self.assertEqual([int(r["n"]) for r in stats.values()], [13, 2, 14, 10, 4, 3])
        self.assertEqual(stats["additional"]["miss_rate"], "")
        self.assertEqual(stats["distinct"]["FP"], "1")
        self.assertEqual(stats["distinct"]["median_seconds"], "8.5")
        self.assertEqual(stats["unseen_holdout"]["review_count"], "0")
        self.assertIn("D10、D11", (self.out / "summary.md").read_text(encoding="utf8"))

    def test_revised_label(self):
        self.rows[9]["label"] = "BLOCK"
        write_stats(self.rows, self.out)
        extra = [r for r in load(self.out / "metrics.csv") if r["split"] == "additional"]
        self.assertEqual([int(r["FN"]) for r in extra], [1, 1])

    def test_invalid_input(self):
        for rows in [self.rows[:-1], self.rows + self.rows[:1],
                     [dict(self.rows[0], mode="replay")] + self.rows[1:],
                     [dict(r, label="BLOCK") if r["id"] == "D09" else r for r in self.rows]]:
            with self.assertRaises(ValueError):
                write_stats(rows, self.out)
        self.assertEqual(list(self.out.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
