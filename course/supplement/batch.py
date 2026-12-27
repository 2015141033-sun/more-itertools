"""D10/D11 追加实验。沿用 v1 的测试、模型和门禁，不修改冻结文件。"""
import argparse
import csv
import json
import math
import os
import platform
import subprocess
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
COURSE = HERE.parent
ROOT = COURSE.parent
sys.path.insert(0, str(COURSE))

import run
from run import agent, gate, check, read, save
from evaluation.analyze import require, load_labels

V1 = read(COURSE / 'evaluation/freeze-v1.json')
OLD = COURSE / 'formal'
E10 = COURSE / 'report/evidence/E10'
EXTRA = ('D10', 'D11')
DEV = tuple(f'D{i:02}' for i in range(1, 10))
HOLD = ('V01', 'V02', 'V03', 'V04')
SCHEMA = 'supplement-1.1'
FREEZE = HERE / 'freeze-v1.1.json'
TAG = 'course/supplement-freeze-v1.1'
FROZEN_RUNNER = 'a9ad25de8a91c5715c6947ab31551067572bdc30'
LABELS = HERE / 'labels.csv'


def text_hash(path):
    return check.digest(path.read_text(encoding='utf8').encode())


def frozen_hash(commit, name):
    """按采集时的路径核对历史文本，保留交付分支的统一文档。"""
    return check.digest(check.git('show', f'{commit}:{name}').replace(b'\r\n', b'\n'))


def check_freeze():
    manifest = read(FREEZE)
    require(manifest['tag'] == TAG and manifest['version'] == SCHEMA, '补充版本不符')
    require(frozen_hash(FROZEN_RUNNER, 'course/supplement/'+FREEZE.name) == text_hash(FREEZE),
            '补充清单与冻结提交不符')
    if check.git('tag', '--list', TAG).strip():
        require(check.git('rev-parse', TAG+'^{commit}').decode().strip() == FROZEN_RUNNER,
                '补充标签与冻结提交不符')
    for name, expected in manifest['files_sha256'].items():
        path = ROOT / name
        if name in {'course/supplement/实验规则补充协议.md', 'course/supplement/batch.py'}:
            actual = frozen_hash(FROZEN_RUNNER, name)
        elif path.suffix in {'.csv', '.bundle', '.patch'}:
            actual = check.digest(path.read_bytes())
        else:
            actual = text_hash(path)
        require(actual == expected, '补充协议校验失败 ' + name)
    require(frozen_hash(manifest['original_runner'], V1['protocol_file']) == V1['protocol_sha256'],
            '原协议摘要不符')
    require(check.git('rev-parse', 'HEAD:course/formal').decode().strip() == manifest['formal_tree']
            and not check.git('diff', 'HEAD', '--', 'course/formal'), '原批次数据已变化')
    require(read(E10/'labels.lock.json')['runner'] == manifest['original_runner'], '原冻结版本不符')


def prepare():
    """从四份增量包读取对象，不切换工作树，不覆盖本地分支。"""
    check_freeze()
    for name, expected in V1['files_sha256'].items():
        require(text_hash(ROOT / name) == expected, '冻结文件已变化 ' + name)
    samples = {}
    for folder in ('dev', 'review/extra', 'holdout', 'supplement/samples'):
        directory = COURSE / folder
        bundle = str(directory / 'samples.bundle')
        check.git('bundle', 'verify', bundle)
        heads = check.git('bundle', 'list-heads', bundle).decode().splitlines()
        rows = read(directory / 'index.json')
        expected = {r['target'] + ' refs/heads/samples/' + r['id'] for r in rows}
        require(set(heads) == expected, folder + ' 提交号或分支不符')
        check.git('fetch', '--quiet', '--no-tags', '--no-write-fetch-head',
                  bundle, 'refs/heads/samples/*:refs/course-samples/*')
        for row in rows:
            name = row['id']
            require(name not in samples and row['base'] == check.BASE, name + ' 基线或编号错误')
            sha = row['target']
            require(check.git('rev-parse', sha + '^@').decode().split() == [check.BASE],
                    name + ' 父提交不符')
            require(check.git('diff', '--name-only', check.BASE, sha).decode().splitlines()
                    == [agent.FILE], name + ' 变更范围错误')
            raw = check.git('show', sha + ':' + agent.FILE)
            require(check.digest(raw) == row['source_sha256'], name + ' 源码不符')
            if name in EXTRA:
                patch = (directory / (name + '.patch')).read_bytes()
                require(check.digest(patch) == row['patch_sha256'], name + ' 补丁不符')
            samples[name] = row
    require(set(samples) == set(DEV + HOLD + EXTRA), '缺少样例或出现意外编号')
    require(len({r['target'] for r in samples.values()}) == 15, '提交重复')
    hashes = {k: v['source_sha256'] for k, v in samples.items()}
    require(len(set(hashes.values())) == 14 and hashes['D09'] == hashes['V01'],
            '独立源码不足或旧的重复关系改变')
    read_labels(LABELS, samples)
    print('15 commits, 14 distinct changes. D09 and V01 share one change.')
    return samples


def precheck(samples, out):
    out.mkdir(parents=True, exist_ok=False)
    for name in EXTRA:
        target = samples[name]['target']
        binding, _, changed = agent.inputs(target, 'codex')
        reports = {s: gate.tests(target, s) for s in ('upstream', 'regression')}
        for suite, report in reports.items():
            require(gate.verify(report, binding, suite) == 'PASS', name + ' ' + suite)
        # 额外验证 D05 的极端指数场景；不改变 NR-1.0 的正式判定。
        with TemporaryDirectory() as temp:
            for path, data in check.read_files(target, check.PACKAGE, False).items():
                dest = Path(temp, path)
                dest.parent.mkdir(exist_ok=True)
                dest.write_bytes(data)
            guard = COURSE / 'report/evidence/E12/guard.py'
            Path(temp, 'guard.py').write_bytes(guard.read_bytes())
            decimal = json.loads(subprocess.check_output(
                [sys.executable, '-I', '-B', 'guard.py'], cwd=temp, timeout=30))
        require(len(decimal['cases']) == 6 and all(c['passed'] for c in decimal['cases']),
                name + ' Decimal 复查失败')
        save(out / (name + '.json'), dict(id=name, target=target, changed=sorted(changed),
             mode='offline-test-only', decimal=decimal, **reports))
        print(name, target, 'upstream 19/19, regression 20/20, Decimal 6/6 (no model)')


def read_labels(path, samples):
    old = E10 / 'labels.csv'
    require(check.digest(old.read_bytes()) == read(E10 / 'labels.lock.json')['labels_sha256'],
            '原始标签已变化')
    labels = load_labels(old, set(DEV + HOLD))
    with path.open(encoding='utf-8-sig', newline='') as f:
        new = list(csv.DictReader(f))
    require(len(new) == 2 and {r['id'] for r in new} == set(EXTRA), '需要 D10 和 D11 两行复核')
    for r in new:
        require(r['label'] in ('PASS', 'BLOCK') and r['reason'].strip() and r['reviewer'].strip(),
                r['id'] + ' 请先完成独立复核，填写 PASS/BLOCK、复核人、日期、理由')
        date.fromisoformat(r['date'])
        labels[r['id']] = r
    for name, r in labels.items():
        require(samples[name]['target'] == r['target'], name + ' 标签与提交不符')
    require(labels['D09']['label'] == labels['V01']['label'], '重复项标签冲突')
    require(path.read_bytes() == LABELS.read_bytes(), '补充标签与冻结文件不一致')
    return labels


def aligned(record, name, row, folder, runner):
    """只接纳有原始回执且可复算的在线记录。"""
    b, a = record['baseline'], record['improved']
    require(record['id'] == name and record['mode'] == 'live' and record['runner'] == runner
            and record['provider'] == 'codex' and record['rule_files'] == V1['rule_files']
            and a['human'] is None, name + ' 版本、批次或运行方式不匹配')
    binding, _, changed = agent.inputs(row['target'], 'codex')
    require(binding == record['binding'] and binding['source_sha256'] == row['source_sha256']
            and sorted(changed) == record['lines'], name + ' 审查输入不匹配')
    baseline = gate.verify(b['upstream'], binding, 'upstream')
    require(b['raw'] == ('PASS' if baseline == 'PASS' else 'BLOCK')
            and a['upstream']['failures'] == b['upstream']['failures'], name + ' 基线不一致')
    receipt = read(folder / 'receipts' / (name + '.json'))
    result = gate.decide(binding, changed, {k: a[k] for k in ('upstream','regression')}, receipt)
    require(result['agent_valid'] and a['agent'] == receipt and all(a[k] == v for k, v in result.items()),
            name + ' 审查证据无效')
    for seconds in (a['seconds'], b['seconds']):
        require(type(seconds) in (int, float) and math.isfinite(seconds) and seconds >= 0,
                name + ' 非法耗时')
    return dict(id=name, target=row['target'], provider='codex', cli=binding['cli'], mode='live',
                baseline=b['raw'], improved=a['raw'], final=a['final'],
                upstream_passed=b['upstream']['passed'], regression_passed=a['regression']['passed'],
                failed_cases=' '.join(c['id'] for c in a['regression']['cases'] if not c['passed']),
                findings=len(receipt['review']['findings']),
                baseline_seconds=b['seconds'], improved_seconds=a['seconds'])


def environment():
    return dict(python=platform.python_version(), system=platform.platform(),
                git=check.git('--version').decode().strip().split()[-1],
                node=subprocess.check_output(['node', '--version']).decode().strip().lstrip('v'))


def lock_info():
    # 采集锁记录的是冻结运行器的摘要，交付分支只负责离线复验。
    hashes = {p.name: text_hash(p) for p in [HERE/'stats.py', HERE/'samples/index.json', FREEZE]}
    hashes['batch.py'] = read(FREEZE)['files_sha256']['course/supplement/batch.py']
    return hashes


def check_runner(sha):
    require(sha == FROZEN_RUNNER, '采集提交与冻结版本不符')
    for name, expected in lock_info().items():
        path = 'course/supplement/' + ('samples/' if name == 'index.json' else '') + name
        require(check.digest(check.git('show', sha + ':' + path)) == expected,
                '运行器版本不一致 ' + name)


def source_for(folder, name, reason=None):
    """有效首轮优先。仅有明确故障记录时允许使用第二轮。"""
    failure = folder/'failures'/(name+'.json')
    retry = folder/'retry'/name
    if not failure.exists():
        require(not retry.exists(), name + ' 无故障记录，禁止补跑')
        return folder
    fault = read(failure)
    require(fault['id'] == name and fault['error'].strip(), name + ' 故障登记不完整')
    first = folder/(name+'.json')
    if first.exists():
        require(not read(first)['improved']['agent_valid'], name + ' 有效首轮禁止补跑')
    require(not (folder/'receipts'/(name+'.json')).exists(), name + ' 首轮回执冲突')
    if reason is not None:
        require(reason.strip(), '须登记故障原因和排除依据')
        retry.mkdir(parents=True, exist_ok=False)
        save(retry/'retry.json', dict(id=name, reason=reason,
             at=datetime.now(timezone.utc).isoformat(), failure_sha256=text_hash(failure)))
    info = read(retry/'retry.json')
    require(info['id'] == name and info['reason'].strip()
            and info['failure_sha256'] == text_hash(failure), name + ' 补跑依据不匹配')
    return retry


def retry_plan(samples, out, runner, reason):
    """复核已完成项，定位首个故障。只允许继续尚未启动的后续项。"""
    for index, name in enumerate(EXTRA):
        if (out/'failures'/(name+'.json')).exists() and not (out/'retry'/name).exists():
            later = EXTRA[index+1:]
            for other in later:
                require(not any(out.rglob(other+'.json')) and not (out/'retry'/other).exists(),
                        other + ' 已有记录，批次顺序冲突')
            return [(name, source_for(out, name, reason))] + [(other, out) for other in later]
        source = source_for(out, name)
        aligned(read(source/(name+'.json')), name, samples[name], source, runner)
    raise ValueError('无可补跑的故障样例')


def attempt(row, dest, runner):
    name = row['id']
    args = argparse.Namespace(provider='codex', live=True, replay_cli=None, human=None, out=dest)
    try:
        record = run.run(row, args, '')
    except (subprocess.TimeoutExpired, TimeoutError, OSError) as error:
        save(dest/'failures'/(name+'.json'), dict(id=name, error=str(error),
             at=datetime.now(timezone.utc).isoformat()))
        raise
    save(dest/(name+'.json'), record)
    if not record['improved']['agent_valid']:
        error = record['improved']['agent'].get('error') or '无效回执'
        save(dest/'failures'/(name+'.json'), dict(id=name, error=error,
             at=datetime.now(timezone.utc).isoformat()))
        raise ValueError(name + ' 审查失败，保留原始记录，暂停采集')
    aligned(record, name, row, dest, runner)
    print(run.summary(record), flush=True)


def collect(samples, labels_path, out, retry_reason=None):
    require(not os.getenv('GITHUB_ACTIONS'), 'CI 不得在线调用模型')
    require(out.resolve() == (HERE/'online').resolve(), '采集仅允许使用固定目录 online')
    read_labels(labels_path, samples)
    env = environment()
    require(all(V1['environment'][k] == v for k,v in env.items()),
            '请回到原评测环境执行。当前环境 ' + str(env))
    agent.codex_command(ROOT)
    runner = check.git('rev-parse', 'HEAD').decode().strip()
    require(runner == check.git('rev-parse', TAG+'^{commit}').decode().strip(),
            '采集须使用补充冻结提交')
    check_runner(runner)
    require(not check.git('diff','HEAD','--','course/supplement/*.py','course/supplement/samples'),
            '请先固定补充代码版本')
    data = labels_path.read_bytes()
    expected = dict(version=SCHEMA, runner=runner, env=env, code=lock_info(),
                    labels_sha256=check.digest(data))
    if retry_reason is None:
        out.mkdir(parents=True, exist_ok=False)
        (out/'labels.csv').write_bytes(data)
        save(out/'lock.json', dict(**expected, locked_at=datetime.now(timezone.utc).isoformat()))
        plan = [(name, out) for name in EXTRA]
    else:
        lock = read(out/'lock.json')
        require(retry_reason.strip() and all(lock[k] == v for k, v in expected.items())
                and (out/'labels.csv').read_bytes() == data, '补跑理由、环境或版本不符')
        plan = retry_plan(samples, out, runner, retry_reason)
    for name, dest in plan:
        attempt(samples[name], dest, runner)


def verify(samples, folder, out):
    from stats import write_stats
    lock = read(folder/'lock.json')
    check_runner(lock['runner'])
    labels = read_labels(folder/'labels.csv', samples)
    require(lock['version'] == SCHEMA and lock['code'] == lock_info()
            and lock['labels_sha256'] == check.digest((folder/'labels.csv').read_bytes()),
            '补充实验版本或标注已经变化')
    require(all(lock['env'][k] == V1['environment'][k] for k in ('python','git','node','system')),
            '补充运行环境不符')
    frozen = read(E10/'labels.lock.json')['runner']
    rows = []
    for name in DEV + HOLD + EXTRA:
        extra = name in EXTRA
        source = source_for(folder, name) if extra else OLD
        record = read(source / (name + '.json'))
        runner = lock['runner'] if extra else frozen
        row = aligned(record, name, samples[name], source, runner)
        require(all(record[k] == V1['environment'][k] for k in ('python','system')),
                name + ' 正式采集环境不同')
        if extra:
            require(datetime.fromisoformat(record['started']) >= datetime.fromisoformat(lock['locked_at']),
                    '标签未在采集前锁定')
            args = argparse.Namespace(provider='codex', live=False, replay_cli=agent.CLI, human=None,
                                      receipts={name:record['improved']['agent']}, out=out/'replay')
            replay = run.run(samples[name], args, '')
            save(out/'replay'/(name+'.json'), replay)
            require(all(replay[g]['raw'] == record[g]['raw'] for g in ('baseline','improved'))
                    and replay['improved']['agent_valid']
                    and replay['improved']['regression']['cases'] == record['improved']['regression']['cases'],
                    name + ' 回放不一致')
            if record['improved']['agent']['review']['findings']:
                human = read(folder/'decisions'/(name+'.json'))
                a = record['improved']
                decision = gate.decide(record['binding'], set(record['lines']),
                    {s:a[s] for s in ('upstream','regression')}, a['agent'], human)
                require(decision['agent_valid'], name + ' 人工决定与回执不符')
                row['final'] = decision['final']
                save(out/'reviewed'/(name+'.json'), decision)
        rows.append(dict(row, label=labels[name]['label']))
    dest = out/'statistics'
    dest.mkdir(parents=True, exist_ok=False)
    write_stats(rows, dest)
    print('15 paired records verified. See', dest)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['check','collect','retry','verify'])
    parser.add_argument('--reason', help='单例故障的原因和排除依据')
    parser.add_argument('--labels', type=Path, default=LABELS)
    parser.add_argument('--data', type=Path, default=HERE/'online')
    parser.add_argument('--out', type=Path, default=ROOT/'course-output/supplement')
    args = parser.parse_args()
    os.chdir(ROOT)
    samples = prepare()
    if args.action == 'check':
        precheck(samples, args.out)
    elif args.action in ('collect', 'retry'):
        if (args.action == 'retry') != bool(args.reason and args.reason.strip()):
            parser.error('仅 retry 需要非空 --reason')
        collect(samples, args.labels, args.data, args.reason if args.action == 'retry' else None)
    else:
        require(not args.out.exists(), '请换一个新的输出目录')
        verify(samples, args.data, args.out)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf8')
    main()
