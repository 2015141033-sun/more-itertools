"""Build the development-only review sheet from Git, without model outputs or labels."""
import csv
import hashlib
import json
import subprocess
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
COURSE = HERE.parent
BASE = '1806a75b836b9eff4a7885a96ece6183f5fb6409'
FILE = 'more_itertools/more.py'
FIELDS = '编号,共同基线,目标提交,独立结论,见证输入及理由,复核人,日期,分歧处理及最终结论'.split(',')


def git(*args):
    return subprocess.check_output(['git', *args], cwd=COURSE.parent)


def prepare(out):
    data = []
    for folder in [COURSE / 'dev', COURSE / 'review' / 'extra']:
        for row in json.loads((folder / 'index.json').read_text('utf8')):
            name, sha = row['id'], row['target']
            patch = (folder / (name + '.patch')).read_bytes()
            if (row['base'] != BASE or git('rev-parse', sha + '^@').decode().split() != [BASE]
                    or git('diff', '--name-only', BASE, sha).decode().splitlines() != [FILE]
                    or hashlib.sha256(patch).hexdigest() != row['patch_sha256']
                    or hashlib.sha256(git('show', sha + ':' + FILE)).hexdigest() != row['source_sha256']):
                raise ValueError(name + ' 提交、文件或补丁不符')
            data.append(dict(id=name, target=sha, diff=patch.decode()))
    if [r['id'] for r in data] != [f'D{i:02d}' for i in range(1, 10)]:
        raise ValueError('开发集不完整')
    source = git('show', BASE + ':' + FILE).decode().splitlines()
    start = source.index('class numeric_range(Sequence):')
    end = next(i for i in range(start+1,len(source)) if source[i].startswith(('class ', 'def ')))
    code = '\n'.join(f'{i+1:4}  {source[i]}' for i in range(start, end))
    payload = dict(base=BASE, fields=FIELDS, code=code, rows=data,
                   license=git('show', BASE + ':LICENSE').decode())
    page = (HERE / 'sheet.html').read_text('utf8').replace('/*DATA*/null', json.dumps(payload).replace('<',r'\u003c'))
    out.mkdir(exist_ok=True, parents=True)
    with (out/'开发集独立复核表_空白.csv').open('x',encoding='utf-8-sig',newline='') as f:
        writer = csv.writer(f)
        writer.writerow(FIELDS)
        writer.writerows([r['id'], BASE, r['target'], '', '', '', '', ''] for r in data)
    (out/'开发集独立复核.html').write_text(page,encoding='utf8')


if __name__ == '__main__':
    prepare(Path(sys.argv[1]))
