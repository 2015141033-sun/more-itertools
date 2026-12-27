"""D01–D09 离线补充复验。独立目录输出，禁止覆盖既有记录。"""
import argparse
import csv
import difflib
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
from time import perf_counter
from datetime import datetime, timezone

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import guard

FREEZE = '7f5bc6ecb3e191d4bd27483c46179e08c5dc577c'
DATA = 'eddac83e362e407c0ebc7eb8f02ff599c1507f9c'
DEV = [f'D{i:02}' for i in range(1, 10)]
SOURCE = 'more_itertools/more.py'


def require(value, name):
    if not value:
        raise ValueError(name)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git(*args):
    return subprocess.check_output(['git', *args], timeout=30)


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf8')


def patch(out, name, old, new, dest):
    diff = difflib.unified_diff(old.splitlines(True), new.splitlines(True),
                                fromfile='a/'+dest if old else '/dev/null', tofile='b/'+dest)
    (out / name).write_text(''.join(diff), encoding='utf8', newline='\n')


def run_guard(files):
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        for path, content in files.items():
            target = work / path
            target.parent.mkdir(exist_ok=True)
            target.write_bytes(content)
        (work / 'guard.py').write_bytes((HERE / 'guard.py').read_bytes())
        start = perf_counter()
        output = subprocess.check_output([sys.executable, '-I', '-B', 'guard.py'], cwd=work, timeout=15)
        elapsed = round(perf_counter()-start, 6)
        result = json.loads(output)
        result.update(source_sha256=digest(files[SOURCE]), process_seconds=elapsed)
        return result


def validate_inputs():
    tag = git('rev-parse', 'course/part3-freeze-v1^{}').decode().strip()
    require(tag == FREEZE, '冻结标签不匹配')
    manifest = json.loads(git('show', FREEZE + ':course/evaluation/freeze-v1.json'))
    files = dict(manifest['files_sha256'])
    protocol = git('show', FREEZE + ':' + manifest['protocol_file'])
    require(digest(protocol.replace(b'\r\n', b'\n')) == manifest['protocol_sha256'], '冻结协议摘要不符')
    for path, expected in files.items():
        require(digest(Path(path).read_bytes().replace(b'\r\n', b'\n')) == expected, path)
    label_file = HERE.parent / 'E03/dev_labels.csv'
    lock = json.loads((HERE.parent / 'E10/labels.lock.json').read_bytes())
    expected = lock['files_sha256']['../C阶段一/dev_labels.csv']
    require(digest(label_file.read_bytes()) == expected, '开发集标签摘要不一致')
    with label_file.open(encoding='utf-8-sig', newline='') as f:
        labels = list(csv.DictReader(f))
    require(sorted(r['id'] for r in labels) == DEV, '开发集标签缺失或重复')
    return manifest, {r['id']: r for r in labels}


def main(repo, out):
    os.chdir(repo)
    manifest, labels = validate_inputs()
    sys.path.insert(0, str(Path('course').resolve()))
    from run import agent, check, gate
    out.mkdir(parents=True, exist_ok=False)
    index = check.load_json('dev/index.json') + check.load_json('review/extra/index.json')
    require(sorted(r['id'] for r in index) == DEV, '仅限开发集')
    guard_source = (HERE/'guard.py').read_text(encoding='utf8')
    patch(out, 'guard.diff', '', guard_source, 'guard.py')
    log = dict(version=guard.VERSION, freeze=FREEZE, data_commit=DATA, base=check.BASE,
               started_utc=datetime.now(timezone.utc).isoformat(), python=platform.python_version(),
               system=platform.platform(), mode='offline-dev-only', online_calls=0,
               scripts_sha256={p.name: digest(p.read_bytes()) for p in [HERE/'guard.py', HERE/'verify.py']})
    entries = []
    for item in index:
        code, sha = item['id'], item['target']
        require(labels[code]['target'] == sha, code)
        live = json.loads(git('show', f'{DATA}:course/formal/{code}.json'))
        receipt = json.loads(git('show', f'{DATA}:course/formal/receipts/{code}.json'))
        binding, _, lines = agent.inputs(sha, 'codex')
        require(live['id'] == code and live['mode'] == 'live' and live['runner'] == FREEZE
                and live['binding'] == binding and live['rule_files'] == manifest['rule_files']
                and live['improved']['agent'] == receipt and item['source_sha256'] == binding['source_sha256'], code)
        tests = {s: gate.tests(sha, s) for s in ('upstream','regression')}
        decision = gate.decide(binding, lines, tests, receipt)
        require(decision['agent_valid'] and decision['raw'] == live['improved']['raw']
                and decision['review_sha256'] == live['improved']['review_sha256']
                and tests['upstream']['failures'] == live['improved']['upstream']['failures']
                and tests['regression']['cases'] == live['improved']['regression']['cases'], code)
        files = check.read_files(sha, check.PACKAGE, False)
        extra = run_guard(files)
        require(extra['source_sha256'] == binding['source_sha256'], code)
        after = guard.supplement(decision['raw'], extra)
        failures = [r['id'] for r in extra['cases'] if not r['passed']]
        record = dict(id=code, binding=binding, version=guard.VERSION, mode=log['mode'],
                      historical_baseline=live['baseline']['raw'], tests=tests, review=receipt['review'],
                      before=decision, supplemental=extra, after=after)
        save(out / (code+'.json'), record)
        entries.append(dict(id=code, target=sha, label=labels[code]['label'],
                            upstream=tests['upstream']['passed'], regression=tests['regression']['passed'],
                            findings=len(receipt['review']['findings']), before=decision['raw'],
                            failed=' '.join(failures), after=after, process_seconds=extra['process_seconds']))
        print(code, decision['raw'], '->', after, ' '.join(failures), flush=True)
        if code in ('D02','D05'):
            diff = git('diff', '--no-ext-diff', '--no-color', check.BASE, sha, '--', SOURCE)
            (out / (code+'.diff')).write_bytes(diff)
    with (out / 'results.csv').open('x', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(entries[0]))
        writer.writeheader()
        writer.writerows(entries)

    # 仅对两个控制版本做行为检查。临时修复副本没有提交号，不复用 D05 回执。
    for kind, sha in [('parent', check.BASE), ('repair', labels['D05']['target'])]:
        files = check.read_files(sha, check.PACKAGE + check.TESTS, False)
        if kind == 'repair':
            old = files[SOURCE].decode()
            needle = '    def __reversed__(self):\n        return iter(self[::-1])\n'
            require(old.count(needle) == 1, 'D05 源码与预期不一致')
            fixed = old.replace(needle, '    def __reversed__(self):\n        if not self:\n'
                                '            return iter(())\n        return iter(self[::-1])\n')
            patch(out, 'repair.diff', old, fixed, SOURCE)
            files[SOURCE] = fixed.encode()
        up = check.execute(files, 'upstream')
        reg = check.execute(files, 'regression')
        extra = run_guard(files)
        save(out / (kind+'.json'), dict(kind=kind, origin=sha, upstream=up, regression=reg, supplemental=extra))
        require(up['passed'] == up['total'] == 19 and not up['skipped']
                and len(reg) == 20 and all(r['passed'] for r in reg)
                and guard.supplement('PASS', extra) == 'PASS', kind)
        print(kind, '19/19 + 20/20 + 6/6')
    require([r['id'] for r in entries if r['before'] != r['after']] == ['D05'], '判定变化与预期不符')
    require(all(r['label'] == r['after'] for r in entries), '补充检查后仍有误判')
    cases = json.loads((out/'D05.json').read_bytes())['supplemental']['cases']
    require([r.get('exception') for r in cases] == ['Overflow']*4 + [None]*2
            and all(r['passed'] for r in cases[-2:]), '溢出边界不符')
    log.update(finished_utc=datetime.now(timezone.utc).isoformat(), verified=True,
               files_sha256={p.name: digest(p.read_bytes()) for p in sorted(out.iterdir())})
    save(out/'manifest.json', log)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', type=Path, default=HERE.parents[2]/'more-itertools')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    main(args.repo.resolve(), args.out.resolve())
