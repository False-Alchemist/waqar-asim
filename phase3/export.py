"""Private, offline evidence and execution ledger. No uploads."""
import base64
import csv
import hashlib
from html import escape
from pathlib import Path
import sqlite3
import pandas as pd
from phase3.model import candidate_stream, oriented, try_fill
from phase3.prices import load
from phase3.score import OUT,records,write

LOCAL=Path('private/phase3')

def levels():
    days,q=load(True)
    fills=records(OUT/'curve.csv')
    for i,date in enumerate(days[1:],1):
        if date.dayofweek>=5:
            continue
        j=i-1
        while days[j].dayofweek>=5:
            j-=1
        events=candidate_stream(date,q[i],q[j],881 if i==1 else 0,604 if i==len(days)-1 else 1440)
        orders={(r['pair'],r['side'],r['sweep'],r['signal']):r['_order'] for r in events if '_order' in r}
        for f in fills:
            if f['date']!=str(date.date()):
                continue
            pair,d,level,anchor,target,_,pivot=orders[f['pair'],f['side'],int(f['sweep']),int(f['signal'])]
            x=oriented(q[i,pair],d)
            entry=try_fill(x,f['style'],level,int(f['entry']))
            risk=int(f['risk_ticks'])
            assert max(30,entry-anchor)==risk
            for label,tick in [('fill',entry),('initial_stop',entry-risk),('partial_at',entry+3*risk),
                               ('final_at',entry+10*risk),('pool_price',target),('protect_above_or_below',pivot)]:
                f[label]=f'{d*tick/100000:.5f}'
    assert all('fill' in r for r in fills)
    with open(LOCAL/'trades.csv','w') as f:
        w=csv.DictWriter(f,fieldnames=fills[0].keys(),lineterminator='\n')
        w.writeheader()
        w.writerows(fills)
    return fills

def build():
    fills=levels()
    db=sqlite3.connect(LOCAL/'phase3.sqlite')
    for path in [*OUT.glob("*.csv"),Path('phase3/video_notes.csv'),Path('phase3/sources.csv'),LOCAL/'trades.csv']:
        pd.read_csv(path).to_sql(path.stem,db,index=False,if_exists='replace')
    db.executescript("DROP TABLE IF EXISTS frames; CREATE TABLE frames(id TEXT, second INTEGER, jpeg BLOB, PRIMARY KEY(id,second));")
    cards=[]
    for v in records("phase3/video_notes.csv"):
        key=v['video_id']
        t=int(v['frame_second'])
        path=LOCAL/f'{key}_{t}.jpg'
        if not path.exists():
            continue
        jpg=path.read_bytes()
        assert hashlib.sha256(jpg).hexdigest()==v['frame_sha256']
        db.execute('INSERT INTO frames VALUES(?,?,?)',(key,t,jpg))
        src=base64.b64encode(jpg).decode()
        cards.append(f'<details><summary>{t//60:02}:{t%60:02} · {escape(v["title"])}</summary><img src="data:image/jpeg;base64,{src}" alt="YouTube sample"><p>{escape(v["visible"])} {escape(v["application"])}</p><a href="{v["url"]}">Open at this time on YouTube</a></details>')
    db.commit()
    assert db.execute('pragma integrity_check').fetchone()[0]=='ok'
    db.close()
    cells=[]
    for r in records(OUT/'case_audit.csv'):
        matched=r["matched"]=="1"
        color='hit' if matched else 'miss'
        reason=' · '.join(x for x in (r['diagnosis'],r['route'],r['style']) if x)
        cells.append(f"""<tr class="{color} {r['group']}"><td>#{r['id']}</td><td>{r['date']}<br>{r['pair']} {r['side']}</td><td>{r['post_utc']}</td><td>{r['entry_utc'] or '—'}<br>{r['at_post'] if matched else ''}</td><td><details><summary>{escape(reason)}</summary><p>PDF p. {r['printed_page']} · {escape(r['reason_reported'])}</p>{escape(r['uncertainty'])}<p>Earlier model entries on this pair · {r['earlier_entry_times'] or 'none'}</p></details></td></tr>""")
    tape=[]
    for r in fills:
        values=[r['date'],r['pair'],r['side'],r['entry_utc'],r['fill'],r['initial_stop'],r['route'],r['exit_utc'],r['why'],f"{float(r['net_r']):+.2f}"]
        tape.append('<tr>'+''.join('<td>'+v+'</td>' for v in values)+'</tr>')
    a=[0]+[float(r['cumulative_r']) for r in fills]
    y=lambda n: 18+180*(max(a)-n)/(max(a)-min(a))
    points=" ".join(f"{70+820*i/(len(a)-1):.2f},{y(v):.2f}" for i,v in enumerate(a))
    axes="".join(f'<text x="4" y="{y(v)+4:.2f}">{v}R</text><path d="M65 {y(v):.2f}H900" stroke="#d9e3e4"/>' for v in range(-30,21,10) if min(a)<v<=max(a))
    page=Path('phase3/report.html').read_text()
    for k,v in dict(CASES=''.join(cells),TAPE=''.join(tape),FRAMES=''.join(cards),POINTS=points,AXES=axes).items():
        page=page.replace('<!--'+k+'-->',v)
    (LOCAL/'report.html').write_text(page)
if __name__=='__main__':
    build()
