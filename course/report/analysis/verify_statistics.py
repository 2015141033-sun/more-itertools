"""从正式在线 JSON 独立复算，与冻结程序、标签锁、复核决定和课程 CI 核对。"""
import argparse
import csv
import json
from collections import Counter
from datetime import datetime
from decimal import Decimal as D
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from statistics import median

report = Path(__file__).resolve().parents[1]
evidence = report / 'evidence'
annotations = evidence / 'E10'
raw = report.parent / 'formal'
stats = evidence / 'E11'
ids = [f'D{i:02}' for i in range(1, 10)] + [f'V{i:02}' for i in range(1, 5)]
splits = {'all': '总体', 'dev': '开发集', 'holdout': '留出集'}
groups = {'baseline': '基线组', 'improved': '改进组'}


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'), parse_float=D)


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def check(value, context):
    if not value:
        raise ValueError(context)


def indexed(path, key):
    data = rows(path)
    check(sorted(x[key] for x in data) == ids, path)
    return {x[key]: x for x in data}


def save(path, data):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)


def digest(path, expected):
    data = path.read_bytes()
    lf = data.replace(b'\r\n', b'\n')
    check(expected in {sha256(v).hexdigest() for v in (data, lf, lf.replace(b'\n', b'\r\n'))}, path)


def verify():
    lock = read(annotations / 'labels.lock.json')
    archive = read(annotations / '归档校验.json')
    check(lock['runner'] == archive['runner'] == '7f5bc6ecb3e191d4bd27483c46179e08c5dc577c', 'runner')
    check(lock['labels_sha256'] == archive['labels_sha256'], 'labels')
    for name, hashed in lock['files_sha256'].items():
        # 锁定记录保留采集时的键名，按文件所属样例集定位交付副本。
        filename = Path(name).name
        if filename == 'labels.csv' or filename.startswith('V01-V04_'):
            path = annotations / filename
        else:
            path = evidence / 'E03' / filename
        digest(path, hashed)
    for name, hashed in archive['files_sha256'].items():
        digest(raw / name, hashed)
    labels = indexed(annotations / 'labels.csv', 'id')
    pairs = indexed(stats / 'pairs.csv', 'id')
    ci = indexed(annotations / '逐例核对.csv', '样例编号')
    reviews = annotations / 'decisions'
    data = []
    for code in ids:
        name = code + '.json'
        rec, lab, cloud = read(raw / name), labels[code], ci[code]
        b, m = rec['baseline'], rec['improved']
        a, reg = m['agent'], m['regression']
        target = lab['target']
        check(rec['id'] == code and rec['mode'] == 'live' and rec['runner'] == lock['runner'], code)
        check(datetime.fromisoformat(lock['locked_at']) < datetime.fromisoformat(rec['started']), code)
        check(rec['binding'] == a['binding'] and a == read(raw / 'receipts' / name) and m['agent_valid'], code)
        check(target == a['binding']['target'] == cloud['目标提交'] == reg['target']
              == b['upstream']['target'] == m['upstream']['target'], code)
        check(b['upstream']['failures'] == m['upstream']['failures'], code)
        check(b['raw'] == cloud['云端基线'] and m['raw'] == cloud['云端改进'], code)
        fs = a['review']['findings']
        failures = [x['id'] for x in reg['cases'] if not x['passed']]
        check(len(failures) + reg['passed'] == reg['total'] == 20 and b['upstream']['total'] == 19, code)
        check(0 < a['seconds'] <= m['seconds'] and b['seconds'] > 0, code)
        check(bool(fs) == (reviews / name).exists(), code)
        if fs:
            dec = read(reviews / name)
            check(dec['target'] == target and dec['review_sha256'] == m['review_sha256']
                  and dec['decision'] == 'BLOCK' and all(x['severity'] == 'high' for x in fs), code)
        row = dict(id=code, target=target, provider=rec['provider'], cli=a['binding']['cli'], mode=rec['mode'],
                   baseline=b['raw'], improved=m['raw'], final=m['final'], upstream_passed=b['upstream']['passed'],
                   regression_passed=reg['passed'], failed_cases=' '.join(failures), findings=len(fs),
                   label=lab['label'], baseline_seconds=b['seconds'], improved_seconds=m['seconds'])
        for key, value in row.items():
            got = pairs[code][key]
            check((D(got) == value if key.endswith('_seconds') else got == str(value)), (code, key))
        row.update(split='dev' if code.startswith('D') else 'holdout', agent_seconds=a['seconds'],
                   source_sha256=a['binding']['source_sha256'], human_decision=dec['decision'] if fs else '')
        data.append(row)
    check(len({r['target'] for r in data}) == 13, 'target')
    check(len({r['source_sha256'] for r in data}) == 12 and data[8]['source_sha256'] == data[9]['source_sha256'],
          'D09 / V01')
    return data


def summarize(data):
    supplied = rows(stats / 'metrics.csv')
    check(len(supplied) == 6, 'metrics')
    result = []
    for split in splits:
        part = [r for r in data if split == 'all' or split == r['split']]
        for g in groups:
            n = len(part)
            c = Counter(r[g] for r in part)
            matrix = Counter(('T' if (r[g] != 'PASS') == (r['label'] == 'BLOCK') else 'F')
                             + ('P' if r[g] != 'PASS' else 'N') for r in part)
            tp, fp, tn, fn = [matrix[k] for k in ('TP', 'FP', 'TN', 'FN')]
            check(set(c) <= {'PASS', 'BLOCK', 'REVIEW'}, g)
            vals = dict(n=n, TP=tp, FP=fp, TN=tn, FN=fn, miss_rate=D(fn)/(tp+fn), false_block_rate=D(fp)/(fp+tn),
                        review_count=c['REVIEW'], review_rate=D(c['REVIEW'])/n,
                        median_seconds=median(r[g+'_seconds'] for r in part))
            ref, = [x for x in supplied if x['split'] == split and x['group'] == g]
            for key, value in vals.items():
                check(abs(D(ref[key]) - value) < D('1e-12'), (split, g, key))
            result.append(dict(split=split, group=g, PASS=c['PASS'], BLOCK=c['BLOCK'], REVIEW=c['REVIEW'],
                               should_block=tp+fn, should_pass=fp+tn, **vals,
                               agent_median_seconds=median(r['agent_seconds'] for r in part) if g == 'improved' else ''))
    return result


def export(directory, data, summary):
    for name, records in [('逐例明细.csv', data), ('分组统计.csv', summary)]:
        result = directory / name
        save(result, records)
        check(rows(result) == rows(stats / name), name + ' 与归档不符')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, help='保留复算结果的新目录，默认只校验')
    args = parser.parse_args()
    data = verify()
    summary = summarize(data)
    if args.out is None:
        with TemporaryDirectory() as directory:
            export(Path(directory), data, summary)
    else:
        args.out.mkdir(parents=True, exist_ok=False)
        export(args.out, data, summary)
    print('13 pairs, 13 receipts, 26 CI decisions and 6 metric rows verified.')
    for r in summary:
        print(r['split'], r['group'], r['median_seconds'], r['agent_median_seconds'])
    print('Time totals (s)', [sum(r[k+'_seconds'] for r in data) for k in ('baseline','improved','agent')])
    print('Paired median delta (s)', median(r['improved_seconds']-r['baseline_seconds'] for r in data))
