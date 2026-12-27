"""测试模板拒收、真实历史回执与追加批次的离线逻辑，不调用模型。"""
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

    def test_label_change_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'labels.csv'
            path.write_bytes(batch.LABELS.read_bytes().replace(b',PASS,', b',BLOCK,', 1))
            with self.assertRaisesRegex(ValueError, '冻结文件'):
                batch.read_labels(path, self.samples)

    def test_skip_valid_first_and_limit_retry(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(batch, 'aligned') as validate:
            out = Path(tmp)
            batch.save(out/'D10.json', {'improved': {'agent_valid': True, 'raw': 'REVIEW'}})
            batch.save(out/'failures/D11.json', {'id': 'D11', 'error': 'timeout'})
            retry = out/'retry/D11'
            plan = batch.retry_plan(self.samples, out, 'test', 'timeout resolved')
            self.assertEqual(plan, [('D11', retry)])
            self.assertEqual(validate.call_args.args[1], 'D10')
            self.assertEqual(batch.source_for(out, 'D10'), out)
            self.assertEqual(batch.source_for(out, 'D11'), retry)
            with self.assertRaises(FileExistsError):
                batch.source_for(out, 'D11', 'second retry')
            with self.assertRaises(FileNotFoundError):
                batch.retry_plan(self.samples, out, 'test', 'second retry')

    def test_resume_in_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            batch.save(out/'failures/D10.json', {'id': 'D10', 'error': 'timeout'})
            self.assertEqual(batch.retry_plan(self.samples, out, 'test', 'resolved'),
                             [('D10', out/'retry/D10'), ('D11', out)])
            (out/'failures/D10.json').write_text('{"id":"D10","error":"changed"}')
            with self.assertRaisesRegex(ValueError, '依据不匹配'):
                batch.source_for(out, 'D10')

    def test_valid_record_cannot_be_replaced(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            batch.save(out/'failures/D10.json', {'id': 'D10', 'error': 'invalid'})
            batch.save(out/'D10.json', {'improved': {'agent_valid': True, 'raw': 'BLOCK'}})
            with self.assertRaisesRegex(ValueError, '有效首轮'):
                batch.retry_plan(self.samples, out, 'test', 'unexpected')
            self.assertFalse((out/'retry').exists())


if __name__ == '__main__':
    unittest.main()
