"""Private offline report and queryable study. No media or raw prices in git."""
import base64
import csv
import json
import sqlite3
import subprocess
from pathlib import Path
import pandas as pd
from alex.data import ROOT, OUT, PAIRS


def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def frame_file(r):
    return ROOT/'frames'/f"{r['id']}-{r['second']}.jpg"


def extract():
    offsets = {r["id"]:int(r["clip_start_s"]) for r in rows(Path("alex/sources.csv")) if r["clip_start_s"]}
    (ROOT/'frames').mkdir(exist_ok=True,parents=True)
    for r in rows(Path('alex/frames.csv')):
        file = frame_file(r)
        clip = ROOT/(r['id']+'.mp4')
        if file.exists() or not clip.exists():
            continue
        subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-ss',str(int(r['second'])-offsets[r['id']]),
                        '-i',str(clip),'-frames:v','1','-vf','scale=1280:-2','-q:v','2',str(file)],check=True)


def publish():
    extract()
    frames = rows(Path("alex/frames.csv"))
    for r in frames:
        p = frame_file(r)
        r["url"] = f"https://youtu.be/{r['id']}?t={r['second']}"
        r["image"] = base64.b64encode(p.read_bytes()).decode() if p.exists() else ""
    base = pd.read_csv(ROOT/'decisions.csv')
    extra = [pd.read_csv(ROOT/f'{p}_{v}.csv') for p in PAIRS for v in ['NY_M15','H4_rejection']]
    decisions = pd.concat([base,*extra],ignore_index=True)
    orders = pd.concat([pd.read_csv(ROOT/f) for f in ['orders.csv','follow_orders.csv']],ignore_index=True)
    for c in ['entry','stop','target','exit_price','center']:
        orders[c] = orders[c]/orders.pair.map(lambda p:1000 if p.endswith('JPY') else 100000)
    for c in ["stop","center"]:
        decisions[c] = decisions[c]/decisions.pair.map(lambda p:1000 if p.endswith('JPY') else 100000)
    orders.to_csv(ROOT/'trades.csv',index=False)
    decisions.to_csv(ROOT/'decisions_prices.csv',index=False)
    scores = pd.read_csv(OUT/'performance.csv').query("pair=='all'")
    scores = pd.concat([scores,pd.read_csv(OUT/'follow.csv')],ignore_index=True)
    db = sqlite3.connect(ROOT/'study.sqlite')
    with db:
        for name,table in dict(orders=orders,decisions=decisions,frames=pd.DataFrame(frames),
                               **{key:pd.read_csv(Path(f'alex/{key}.csv')) for key in ['lessons','sources']},
                               **{key:pd.read_csv(OUT/(key+'.csv')) for key in ['filters','performance','follow','coverage','gaps','yearly']}).items():
            table.to_sql(name,db,index=False,if_exists='replace')
        db.execute("create unique index order_key on orders(variant,pair,entered)")
        db.execute("create index decision_key on decisions(variant,pair,shift_at)")
        db.execute("create unique index frame_key on frames(id,second)")
        assert db.execute('pragma integrity_check').fetchone()[0]=='ok'
    db.close()
    data = dict(frames=frames,stats=scores.to_dict('records'),trades=orders.sort_values(['exited','pair']).to_dict('records'))
    for k in ['stats','trades']:
        data[k] = json.loads(pd.DataFrame(data[k]).to_json(orient='records',double_precision=8))
    template = Path('alex/view.html').read_text()
    (ROOT/'report.html').write_text(template.replace('/*DATA*/null',json.dumps(data,separators=(',',':'),allow_nan=False)))
    print(len(orders),'orders across all variants,',len(decisions),'decisions,',sum(bool(r["image"]) for r in frames),'images')


if __name__=='__main__':
    publish()
