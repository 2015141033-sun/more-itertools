"""测试模板拒收、真实历史回执与追加批次的离线逻辑，不调用模型。"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import batch


class SupplementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.samples = batch.prepare()

    def test_blank(self):
        with self.assertRaises(ValueError):
            batch.read_labels(batch.HERE/'review.csv', self.samples)

    def test_offline_forbidden(self):
        with patch.dict('os.environ', GITHUB_ACTIONS='true'):
            with self.assertRaisesRegex(ValueError, 'CI'):
                batch.collect(self.samples, None, None)

    def test_bindings(self):
        for name in batch.DEV + batch.HOLD:
            r = batch.read(batch.OLD/(name+'.json'))
            row = batch.aligned(r, name, self.samples[name], batch.OLD,
                                batch.read(batch.E10/'labels.lock.json')['runner'])
            self.assertEqual(row['improved'], r['improved']['raw'])
        r['mode'] = 'replay'
        with self.assertRaises(ValueError):
            batch.aligned(r, name, self.samples[name], batch.OLD, r['runner'])

    def test_mismatched_target(self):
        r = batch.read(batch.OLD/'D01.json')
        with self.assertRaises(ValueError):
            batch.aligned(r, 'D01', self.samples['D10'], batch.OLD, r['runner'])

    def test_incomplete_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                batch.verify(self.samples, Path(tmp), Path(tmp)/'out')


if __name__ == '__main__':
    unittest.main()
