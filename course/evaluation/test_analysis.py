import unittest
from analyze import metrics


class MetricsTests(unittest.TestCase):
    def test_pre_human_review_counts_as_interception(self):
        records = [
            dict(label='BLOCK', improved='PASS', final='PASS', improved_seconds=1),
            dict(label='BLOCK', improved='REVIEW', final='PASS', improved_seconds=4),
            dict(label='PASS', improved='REVIEW', final='PASS', improved_seconds=2),
            dict(label='PASS', improved='PASS', final='PASS', improved_seconds=3),
            dict(label='BLOCK', improved='BLOCK', final='BLOCK', improved_seconds=9),
        ]
        self.assertEqual(metrics(records,'improved'), dict(
            n=5, TP=2, FP=1, TN=1, FN=1, miss_rate=1/3, false_block_rate=1/2,
            review_count=2, review_rate=2/5, median_seconds=3))

    def test_empty_class_and_even_median(self):
        records = [dict(label='PASS', baseline='PASS', baseline_seconds=s) for s in (1, 4)]
        stats = metrics(records, 'baseline')
        self.assertIsNone(stats['miss_rate'])
        self.assertEqual(stats['false_block_rate'], 0)
        self.assertEqual(stats['median_seconds'], 2.5)


if __name__ == '__main__':
    unittest.main()
