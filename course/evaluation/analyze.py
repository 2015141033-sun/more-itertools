"""Validate development replays or compute paired metrics on frozen live data."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import median
import sys

COURSE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(COURSE))
from run import agent, check, gate, read


def require(ok, message):
    if not ok:
        raise ValueError(message)


def export(path, rows):
    with path.open('x', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def metrics(rows, group):
    tp = fp = tn = fn = review = 0
    for r in rows:
        blocked = r[group] in ('BLOCK', 'REVIEW')
        review += r[group] == 'REVIEW'
        if r['label'] == 'BLOCK':
            tp += blocked
            fn += not blocked
        else:
            fp += blocked
            tn += not blocked
    return dict(n=len(rows), TP=tp, FP=fp, TN=tn, FN=fn,
                miss_rate=fn/(tp+fn) if tp+fn else None,
                false_block_rate=fp/(fp+tn) if fp+tn else None,
                review_count=review, review_rate=review/len(rows),
                median_seconds=median(r[group+'_seconds'] for r in rows))


def load_labels(path, names):
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    require(len(rows) == len(names) and {r['id'] for r in rows} == names, '人工标签缺少或重复')
    for r in rows:
        require(r['label'] in ('PASS','BLOCK') and all(r[k].strip() for k in
                ('target','reviewer','date','reason')), '须完成交叉复核并保留理由')
    for prefix, minimum in [('',6), ('V',2)]:
        for label in ('PASS','BLOCK'):
            require(sum(r['id'].startswith(prefix) and r['label']==label for r in rows)
                    >= minimum, '类别数量不满足要求，核对样本与标注，不得为配平改标签')
    return {r['id']:r for r in rows}


def evaluate(folder, out, labels=None):
    live = labels is not None
    groups = ['dev','review/extra'] + (['holdout'] if live else [])
    samples = [s for g in groups for s in check.load_json(g+'/index.json')]
    ids = {f'D{i:02}' for i in range(1,10)}
    if live:
        ids.update(f'V{i:02}' for i in range(1,5))
    require(len(samples)==len(ids)==len({s['target'] for s in samples})
            and {s['id'] for s in samples}==ids,'样例清单不完整或提交重复')
    require({p.stem for p in folder.glob('*.json')} == ids, '原始目录存在额外记录或缺失样例')
    truth = load_labels(labels,ids) if live else {}
    rows, settings = [], set()
    for sample in samples:
        name, target = sample['id'], sample['target']
        d = read(folder / (name+'.json'))
        require(d.get('id')==name and d.get('mode')==('live' if live else 'replay'),
                name+' 记录异常或模式错误，请单独保留故障轮次')
        b, a = d['baseline'], d['improved']
        provider = d['provider']
        replay_cli = None
        if provider == 'codex' and not live:
            replay_cli = agent.replay_version([d['binding'].get('cli')])
        binding, _, changed = agent.inputs(target,provider,replay_cli=replay_cli)
        require(d['binding']==binding and sample['base']==binding['base']
                and sample['source_sha256']==binding['source_sha256'],name+' 提交或审查输入不一致')
        settings.add((provider,binding.get('cli'),d['runner'],d['python'],d['system'],json.dumps(d['rule_files'],sort_keys=True)))
        require(gate.verify(b['upstream'],binding,'upstream') == ('PASS' if b['raw']=='PASS' else 'FAIL')
                and b['raw'] in ('PASS','BLOCK'),name+' 基线判断不一致')
        require(b['upstream']['failures']==a['upstream']['failures'],name+' 两次上游测试不一致')
        reports = {suite:a[suite] for suite in ('upstream','regression')}
        result = gate.decide(binding,changed,reports,a['agent'],a['human'])
        require(all(a[k]==v for k,v in result.items()) and result['agent_valid'],
                name+' 审查证据异常，须保留故障并排查，禁止生成正式指标')
        row = dict(id=name, target=target, provider=provider, cli=binding.get('cli',''), mode=d['mode'],
                   baseline=b['raw'], improved=a['raw'], final=a['final'],
                   upstream_passed=b['upstream']['passed'],
                   regression_passed=a['regression']['passed'],
                   failed_cases=' '.join(c['id'] for c in a['regression']['cases'] if not c['passed']),
                   findings=len(a['agent']['review']['findings']))
        if live:
            require(a['human'] is None and truth[name]['target']==target and
                    read(folder/'receipts'/(name+'.json'))==a['agent'],name+' 人工标签或原始记录不符')
            row.update(label=truth[name]['label'],baseline_seconds=b['seconds'],improved_seconds=a['seconds'])
            for s in (b['seconds'],a['seconds']):
                require(type(s) in (int,float) and math.isfinite(s) and s>=0,name+' 用时无效')
        rows.append(row)
    require(len(settings)==1,'禁止混用后端、环境、运行提交或规则版本')
    out.mkdir(parents=True,exist_ok=False)
    export(out / ('pairs.csv' if live else 'replay_only.csv'),rows)
    if live:
        stats = [dict(split=split,group=g,**metrics([r for r in rows if r['id'].startswith(prefix)],g))
                 for split,prefix in [('all',''),('dev','D'),('holdout','V')]
                 for g in ('baseline','improved')]
        export(out/'metrics.csv',stats)
    print('live' if live else 'replay',len(rows),'pairs verified')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--labels',type=Path,help='仅用于规则冻结后 13 例在线正式数据')
    args = p.parse_args()
    evaluate(args.folder,args.out,args.labels)
