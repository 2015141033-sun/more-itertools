"""用经核对的两张 CSV 绘制报告图 3–5。依赖 Pillow、Microsoft YaHei。"""
import argparse
import csv
from decimal import Decimal as D, ROUND_HALF_UP
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

home = Path(__file__).resolve().parents[1] / 'evidence/E11'
S = 2
ink, muted, rule = '#142F45', '#4D6476', '#D7E2E8'
blue, teal, pale, amber = '#426396', '#007568', '#8DCEC1', '#A44D0C'
bg = '#F1F5F8'


def read(name):
    with (home / name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


@lru_cache(None)
def font(size, bold):
    return ImageFont.truetype(str(args.bold_font if bold else args.font), size*S)


def box(x, y, w, h, fill):
    draw.rectangle(tuple(round(z*S) for z in (x,y,x+w,y+h)), fill)


def txt(x, y, content, size=19, color=ink, bold=False, align='l'):
    draw.text((round(x*S),round(y*S)), str(content), font=font(size,bold), fill=color, anchor=align+'m')


def point(x,y,col,r=6):
    draw.ellipse([(x-r)*S,(y-r)*S,(x+r)*S,(y+r)*S],fill=col)


def init(height,title,sub):
    global im, draw
    im = Image.new('RGB',(1200*S,height*S),'white')
    draw = ImageDraw.Draw(im)
    box(36,29,7,32,teal)
    txt(59,43,title,30,ink,True)
    txt(36,91,sub,20,muted)


def finish(name,foot):
    bottom = im.height//S
    box(36,bottom-64,1128,1,rule)
    txt(36,bottom-33,foot,18,muted)
    im.save(out / (name+'.png'),dpi=(200,200))


def fmt(value):
    return str(D(value).quantize(D('0.01'),rounding=ROUND_HALF_UP))


def rate_chart():
    init(580,'两组在应阻断样例中的漏放率','横轴为漏放率，括号内为漏放数 / 应阻断数。右列为改进组相对基线组的降幅。')
    x0,w = 270,650
    for i in range(6):
        x = x0+i*w/5
        box(x,156,1,331,rule)
        txt(x,135,f'{i*20}%',18,muted,False,'m')
    txt(1086,135,'降低（百分点）',18,muted,False,'m')
    for i,(key,name) in enumerate([('all','总体'),('dev','开发集'),('holdout','留出集')]):
        y = 207+114*i
        a,b = [next(r for r in metrics if r['split']==key and r['group']==g) for g in ('baseline','improved')]
        txt(36,y-13,name,23,ink,True)
        txt(36,y+17,'n = '+a['n'],18,muted)
        if i: box(36,y-57,1128,1,rule)
        for j,(r,label,col) in enumerate([(a,'基线组',blue),(b,'改进组',teal)]):
            rate = float(r['miss_rate'])*100
            cy = y-20+40*j
            txt(246,cy,label,20,col,True,'r')
            length = w*rate/100
            if length:
                box(x0,cy-11,length,22,col)
            else:
                box(x0-1,cy-11,3,22,col)
            box(x0+length+6,cy-15,146,30,'white')
            txt(x0+length+12,cy,f"{rate:.2f}%  ({r['FN']}/{r['should_block']})",19,col,True)
        delta = 100*(D(a['miss_rate'])-D(b['miss_rate']))
        txt(1086,y,fmt(delta),26,teal,True,'m')
    finish('miss-rates','总体包含开发集和留出集。留出集仅有 2 个应阻断样例，其中 1 例的判断发生变化。')


def positions():
    for i,r in enumerate(cases):
        yield r, 188+i*43+(14 if i>=9 else 0)


def rowbase(r,y):
    if r['id']=='V01':
        box(36,y-29,1128,2,'#AEC5D1')
    txt(43,y,'开发集' if r['split']=='dev' else '留出集',18,muted)
    txt(167,y,r['id'],20,ink,True,'m')


def case_chart():
    init(821,'逐例判断与拦截依据','上游与回归两列为失败项数，AI 列为高风险提示数。两组均无 REVIEW。')
    xs = [167,288,424,555,676,787,912,1082]
    box(36,122,1128,42,ink)
    txt(43,142,'子集',19,'white',True)
    for x,t in zip(xs,['编号','行为标签','基线组','上游 / 19','回归 / 20','AI 提示','改进组','配对结果']):
        txt(x,142,t,19,'white',True,'m')
    for r,y in positions():
        changed = r['baseline'] != r['improved']
        missed = r['improved']!=r['label']
        color = amber if missed else teal if changed else ink
        if missed or changed:
            box(36,y-21,1128,42,'#FFF1DF' if missed else '#E4F5F0')
            box(36,y-21,4,42,color)
        rowbase(r,y)
        state = '仍漏放' if missed else '新增拦截' if changed else '均拦截' if r['label']=='BLOCK' else '均放行'
        data = ['应阻断' if r['label']=='BLOCK' else '应通过',r['baseline'],
                19-int(r['upstream_passed']),20-int(r['regression_passed']),int(r['findings']),r['improved'],state]
        for k,(x,t) in enumerate(zip(xs[1:],data)):
            txt(x,y,t,19,color if k>=5 else muted if t==0 else ink,k>=5 or isinstance(t,int) and t>0,'m')
        box(36,y+21,1128,0.5,rule)
    finish('paired-decisions','D09 与 V01 的代码变更相同。6 项 AI 提示均对应回归测试失败，人工复核决定均为 BLOCK。')


def time_chart():
    init(821,'逐例在线检查耗时','改进组的总耗时包含 AI 调用。图中横轴与右侧数值的单位均为秒。')
    for x,col,t in [(551,blue,'基线组'),(712,teal,'AI 调用'),(874,pale,'改进组其他环节')]:
        if col==blue: point(x,45,col,7)
        else: box(x-8,37,16,16,col)
        txt(x+18,44,t,19,ink,True)
    x0,w = 234,575
    for r,y in positions():
        if int(r['id'][1:])%2: box(36,y-21,1128,42,'#F6F9FB')
    for i in range(5):
        x = x0+w*i/4
        box(x,161,1,583,rule)
        txt(x,139,i*5,18,muted,False,'m')
    for x,t in zip([920,1034,1158],['基线组','改进组','其中 AI']):
        txt(x,139,t,19,ink,True,'r')
    txt(43,139,'子集',19,ink,True)
    txt(167,139,'编号',19,ink,True,'m')
    for r,y in positions():
        rowbase(r,y)
        b,m,a = [float(r[k+'_seconds']) for k in ('baseline','improved','agent')]
        box(x0,y-4,w*m/20,16,pale)
        box(x0,y-4,w*a/20,16,teal)
        point(x0+w*b/20,y-12,blue,6)
        for x,v,c in zip([920,1034,1158],[b,m,a],[blue,ink,teal]):
            txt(x,y,fmt(v),19,c,True,'r')
    finish('online-time','每个提交各有 1 次有效在线观测。基线组先执行，耗时均不含输入准备、人工等待、CI 排队与离线复验。')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True, help='输出到新目录')
    parser.add_argument('--font', type=Path, default=Path('C:/Windows/Fonts/msyh.ttc'))
    parser.add_argument('--bold-font', type=Path, default=Path('C:/Windows/Fonts/msyhbd.ttc'))
    args = parser.parse_args()
    if not args.font.is_file() or not args.bold_font.is_file():
        parser.error('请用 --font 和 --bold-font 指定常规与粗体中文字体路径')
    cases = read('逐例明细.csv')
    metrics = read('分组统计.csv')
    out = args.out
    out.mkdir(parents=True, exist_ok=False)
    rate_chart()
    case_chart()
    time_chart()
