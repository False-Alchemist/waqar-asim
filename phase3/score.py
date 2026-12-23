"""One-to-one matching and date controls. Only this stage sees call labels."""
from collections import defaultdict,Counter
from functools import lru_cache
from pathlib import Path
import random,csv,hashlib,json
import numpy as np
import pandas as pd
from phase3.replay import write,OUT
from phase3.model import windows

def records(path):
    with open(path) as f:
        return list(csv.DictReader(f))

def minute(s):
    h,m=map(int,s.split(":")[:2])
    return 60*h+m

def clock(n):
    return f"{int(n)//60:02}:{int(n)%60:02}"

def matching(calls,fills,lo=-30,hi=5):
    """Max-cardinality then min deviation. Sorted arrivals admit noncrossing matches."""
    c=sorted(calls,key=lambda x:x['time'])
    f=sorted(fills,key=lambda x:int(x['entry']))
    @lru_cache(None)
    def best(i,j):
        if i==len(c) or j==len(f):
            return 0,0,()
        vals=[best(i+1,j),best(i,j+1)]
        delta=int(f[j]['entry'])-c[i]['time']
        if lo<=delta<=hi:
            n,score,pairs=best(i+1,j+1)
            vals.append((n+1,score-abs(delta),((i,j),)+pairs))
        return max(vals,key=lambda x:x[:2])
    return {c[i]['id']:f[j] for i,j in best(0,0)[2]}

def bykey(rows):
    out=defaultdict(list)
    for r in rows:
        out[(r['date'],r['pair'],r['side'])].append(r)
    return out

def assignments(calls,fills,lo=-30,hi=5):
    return {k:v for key,g in bykey(calls).items() for k,v in matching(g,fills.get(key,[]),lo,hi).items()}

def diagnose(row,events,matched=None,lo=-30,hi=5):
    t=row['time']
    key=(row['date'],row['pair'],row['side'])
    if matched:
        return 'matched',matched
    if not any(a<=t+hi and b>t+lo for _,a,b in windows(pd.Timestamp(row['date']))):
        return 'outside model hours',{}
    subset=events.get(key,[])
    def tick(e):
        return int(e.get('entry') or e.get('signal') or e['sweep'])
    pool=[e for e in subset if lo-10<=int(e['sweep'])-t<=hi and lo-5<=tick(e)-t<=hi]
    if not pool:
        return 'no nearby qualifying sweep',{}
    stages=['history','context','trap','confirmation','destination','order','filled']
    e=max(pool,key=lambda e:(stages.index(e['stage']),-abs(tick(e)-t)))
    if e['status']=='filled':
        return ('fill allocated elsewhere' if lo<=tick(e)-t<=hi else 'fill outside tolerance'),e
    return e['status'],e

def placebo(calls,fills,covered):
    # Assign distinct dates for each original date within month. A day with multiple
    # related messages is moved as a whole. Fixed points are allowed.
    g=bykey(calls)
    months=defaultdict(set)
    for d,_,_ in g:
        if d in covered:
            months[d[:7]].add(d)
    rng=random.Random(812)
    totals=np.zeros(5000,dtype=int)
    for month,days in sorted(months.items()):
        days=sorted(days)
        days2=sorted(d for d in covered if d[:7]==month)
        values=[[sum(len(matching(rows,fills.get((new,p,s),[]))) for (d,p,s),rows in g.items() if d==old)
                 for new in days2] for old in days]
        for k in range(len(totals)):
            idx=rng.sample(range(len(days2)),len(days))
            totals[k]+=sum(values[i][j] for i,j in enumerate(idx))
    observed=len(assignments([x for x in calls if x["date"] in covered],fills))
    return dict(covered_calls=sum(x["date"] in covered for x in calls),covered_hits=observed,
        control_mean=round(float(totals.mean()),3),control_low=int(np.quantile(totals,.025)),
        control_high=int(np.quantile(totals,.975)),control_ge=round((1+int(sum(totals>=observed)))/5001,4))

def score():
    protocol=json.load(open('phase3/protocol.json'))
    assert hashlib.sha256(Path('data/claims.csv').read_bytes()).hexdigest()==protocol['source_sha256']
    calls=records("data/claims.csv")
    for i,x in enumerate(calls):
        x.update(time=minute(x['commentary_utc']),group='design' if i<53 else 'evaluation')
    events=bykey(records(OUT/'proof_events.csv'))
    fills=records(OUT/'proof_fills.csv')
    for j,row in enumerate(fills,1):
        row['fill_id']=j
    groups=bykey(fills)
    hit=assignments(calls,groups)
    tight=assignments(calls,groups,-5,5)
    wide=assignments(calls,groups,-30,30)
    assert len({x['fill_id'] for x in hit.values()})==len(hit)
    masked={r['date'] for r in records(OUT/'proof_coverage.csv') if r['coverage']=='covered'}
    results=[]
    alts=[]
    earlier={x["id"]:x for x in records("reports/earlier.csv")}
    for x in calls:
        k=x['id']
        why,e=diagnose(x,events,hit.get(k))
        f=hit.get(k)
        key=(x["date"],x["pair"],x["side"])
        nearest=min(groups.get(key,[]),key=lambda r:abs(int(r['entry'])-x['time']),default=None)
        results.append(dict(id=k,group=x['group'],date=x['date'],pair=x['pair'],side=x['side'],post_utc=x['commentary_utc'],
            matched=int(k in hit),fill_id=f['fill_id'] if f else "",entry_utc=clock(f['entry']) if f else "",
            delta=int(f['entry'])-x['time'] if f else "",tight=int(k in tight),wide=int(k in wide),
            same_day_nearest=clock(nearest['entry']) if nearest else "",diagnosis=why,
            example_sweep=clock(e['sweep']) if e else "",route=e.get('route',''),style=e.get('style',''),
            pool=e.get('pool',''),destination=e.get('destination',''),divergence=e.get('divergence','')))
        a=earlier[k]
        if a['status']=='unlabelled':
            y=dict(x,time=minute(a['earlier_utc']))
            m=matching([y],groups.get(key,[]),-5,5).get(k)
            w,z=diagnose(y,events,m,-5,5)
            alts.append(dict(id=k,group=x['group'],pair=x['pair'],side=x['side'],date=x['date'],
                             cutoff=a["earlier_utc"],model_fill_near=int(m is not None),model_reason=w,human_choice="unknown"))
    write("replication",results)
    write("alternatives",alts)
    summaries=[]
    for name in ('design','evaluation','all'):
        sample=[r for r in calls if r['group']==name or name=='all']
        dates={r['date'] for r in sample}
        ids={r['id'] for r in sample}
        total=sum(r['date'] in dates for r in fills)
        n=len(ids&hit.keys())
        summaries.append(dict(group=name,calls=len(ids),matches=n,tight=len(ids&tight.keys()),wide=len(ids&wide.keys()),
            fills_on_call_days=total,other_fills=total-n,**placebo(sample,groups,masked)))
    write("replication_summary",summaries)
    print(summaries)
    print('model reasons',Counter(r['diagnosis'] for r in results))
    print('nearby unknown',Counter(r['model_reason'] for r in alts))
    print('matches',[r["id"] for r in results if r["matched"]])
    print('all fills',len(fills))
if __name__=='__main__':
    score()
