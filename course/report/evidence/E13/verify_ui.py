"""离线核验终端输出、摘要命令与复核记录绑定。仅使用开发样例。"""
import argparse
import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
DATA = 'eddac83e362e407c0ebc7eb8f02ff599c1507f9c'
FREEZE = '7f5bc6ecb3e191d4bd27483c46179e08c5dc577c'
SUITE = 'tests.test_more.NumericRangeTests'


def expect(value, message):
    if not value:
        raise ValueError(message)


def git(*args):
    return subprocess.check_output(['git', *args], timeout=30)


def read(path):
    return json.loads(path.read_bytes())


def save(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False)+'\n', encoding='utf8')


def main(repo, out, work):
    os.chdir(repo)
    expect(git('rev-parse', 'course/part3-freeze-v1^{}').decode().strip() == FREEZE, '冻结标签不匹配')
    manifest = json.loads(git('show', FREEZE+':course/evaluation/freeze-v1.json'))
    for p, h in manifest['files_sha256'].items():
        expect(sha256(Path(p).read_bytes().replace(b'\r\n', b'\n')).hexdigest() == h, p)
    out.mkdir(parents=True, exist_ok=False)
    env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1', NO_COLOR='1')
    for k in ('GITHUB_STEP_SUMMARY', 'GITHUB_RUN_ID', 'GITHUB_RUN_ATTEMPT','DEEPSEEK_API_KEY'):
        env.pop(k, None)
    steps = []

    def run(name, args, expected, cwd=repo):
        cmd = ['-B', *map(str,args)]
        proc = subprocess.run([sys.executable, *cmd], cwd=cwd, env=env, encoding='utf8',
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
        text = proc.stdout.replace(str(work), '<TEMP>').replace(str(repo), '<REPO>')
        (out/(name+'.log')).write_text(text,encoding='utf8')
        steps.append(dict(name=name, command=['python', *[t.replace(str(work),'<TEMP>') for t in cmd]],
                          cwd='repository' if cwd == repo else 'isolated '+cwd.name,
                          exit_code=proc.returncode))
        print(name, proc.returncode, flush=True)
        expect(proc.returncode == expected, (name, text[-400:]))
        return text

    formal = Path('course/formal')
    ids = ('D01','D02','D03')
    items = {}
    for code in ids:
        for p in (formal/(code+'.json'), formal/'receipts'/(code+'.json')):
            expect(read(p) == json.loads(git('show', f'{DATA}:{p.as_posix()}')), str(p))
        live = read(formal/(code+'.json'))
        target = live['binding']['target']
        expect(live['runner'] == FREEZE and live['id'] == code and live['mode']=='live', code)
        # 原生 unittest 呈现同一组测试方法的标准输出，不使用改进组的摘要渲染器。
        folder = work/code
        for p, h in live['baseline']['upstream']['hashes'].items():
            payload = git('show', f'{target}:{p}')
            expect(sha256(payload).hexdigest() == h, p)
            file = folder/p
            file.parent.mkdir(parents=True,exist_ok=True)
            file.write_bytes(payload)
        base = run(code+'-unittest', ['-m','unittest', SUITE], int(live['baseline']['raw']=='BLOCK'), folder)
        expect('Ran 19 tests' in base, code)
        dest = work/(code+'-replay')
        cmd = ['course/run.py',code,'--provider','codex','--replay','course/formal/receipts','--frozen','--out',dest]
        summary = run(code+'-replay',cmd,int(live['improved']['raw']!='PASS'))
        replay = read(dest/(code+'.json'))
        improved = replay['improved']
        expect(replay['binding']==live['binding'] and improved['agent_valid']
               and improved['agent']==live['improved']['agent']
               and improved['raw']==live['improved']['raw']==improved['final']
               and replay['baseline']['raw']==live['baseline']['raw']
               and improved['regression']['cases']==live['improved']['regression']['cases']
               and improved['upstream']['failures']==live['improved']['upstream']['failures'], code)
        items[code]=dict(target=target, baseline=replay['baseline']['raw'], raw=improved['raw'],
                         final=improved['final'], review_sha256=improved['review_sha256'],
                         upstream=improved['upstream']['passed'],regression=improved['regression']['passed'])
        if code != 'D01':
            test = ['course/run.py','--test','regression','--sha',target]
            expect('python -B '+' '.join(test) in summary, code+' 命令不匹配')
            result = json.loads(run(code+'-regression',test,1))
            expect(result['target']==target and result['cases']==improved['regression']['cases'],code)
            items[code]['failures']=[r['id'] for r in result['cases'] if not r['passed']]
        if code == 'D02':
            template = read(dest/'pending/D02.json')
            expect(template==read(formal/'pending/D02.json'),'模板不匹配')
            save(out/'pending-D02.json',template)

    with (HERE.parent/'E10/人工复核决定汇总.csv').open(encoding='utf-8-sig',newline='') as f:
        row, = [r for r in csv.DictReader(f) if r['样例']=='D02']
    decision = dict(target=row['目标提交'],review_sha256=row['回执摘要'],reviewer=row['复核人'],
                    at=row['登记时间'],decision=row['人工决定'],reason=row['复核依据'])
    for key in ('target','review_sha256'):
        expect(decision[key]==items['D02'][key]==template[key],key)
    # 错配样本只修改临时副本中的一个字段，不保存为人工决定。
    for key in ('matched','target','review_sha256'):
        name='D02-'+key
        data=decision.copy()
        if key!='matched':
            data[key]=items['D03'][key]
            expect(data[key]!=decision[key], key)
        save(work/'input.json',data)
        dest=work/name
        run(name,['course/run.py','D02','--provider','codex','--replay','course/formal/receipts',
                  '--frozen','--human',work/'input.json','--out',dest],1 if key=='matched' else 2)
        report=read(dest/'D02.json')
        if key=='matched':
            expect(report['improved']['human']==decision and report['improved']['final']=='BLOCK',name)
        else:
            expect(report['status']=='ERROR' and '与当前审查不符' in report['error'],name)
    # 同一 D01 在有效回执和误选回执下对照，隔离测试失败的影响。
    wrong = work/'wrong'
    wrong.mkdir()
    (wrong/'D01.json').write_bytes((formal/'receipts/D02.json').read_bytes())
    run('D01-wrong-receipt',['course/run.py','D01','--provider','codex','--replay',wrong,
                             '--frozen','--out',work/'invalid'],1)
    bad=read(work/'invalid/D01.json')['improved']
    expect(not bad['agent_valid'] and bad['raw']==bad['final']=='REVIEW'
           and bad['upstream']['passed']==19 and bad['regression']['passed']==20, '无效回执未拦截')
    save(out/'checks.json',dict(checked_utc=datetime.now(timezone.utc).isoformat(),python=platform.python_version(),
        runner=git('rev-parse','HEAD').decode().strip(), data=DATA, freeze=FREEZE, mode='offline-ui-checks',
        original_cases=items, controls=dict(D02_matched='BLOCK',D02_target='ERROR',
        D02_review_sha256='ERROR',D01_wrong_receipt=dict(agent_valid=False,raw=bad['raw'],scored=False)),
        steps=steps, sha256={p.name:sha256(p.read_bytes()).hexdigest() for p in sorted(out.iterdir())}))


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--repo',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    a=parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        main(a.repo.resolve(),a.out.resolve(),Path(temp))
