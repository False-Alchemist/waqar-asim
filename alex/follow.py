"""Exploratory robustness checks after the frozen test. No new holdout."""
import numpy as np
import pandas as pd
from alex.bars import context, pieces
from alex.data import PAIRS, ROOT
from alex.execution import Tape, SPLITS
from alex.generate import CFG
from alex.run import replay, summary, save, bootstrap
from alex.signals import zones, engulf, scan
from concurrent.futures import ProcessPoolExecutor


def ny_clock(q):
    """Map to a synthetic clock with a 22:00 session roll throughout, equal to NY + 5."""
    idx = q.index.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    out = q.set_axis(idx+pd.Timedelta(hours=5))
    if not out.index.is_monotonic_increasing or not out.index.is_unique:
        raise ValueError("overlapping synthetic times")
    return out


def utc(x):
    return (x-pd.Timedelta(hours=5)).dt.tz_localize('America/New_York').dt.tz_convert('UTC').dt.tz_localize(None)


def reject(m, higher, cfg):
    """H4 rejection from a known area followed by the first M30 engulf."""
    h4 = higher["H4"]
    levels = {k:zones(higher[k],cfg) for k in ("D","W")}
    at = {k:higher[k].index.searchsorted(h4.index-pd.Timedelta(hours=4),side='right')-1 for k in levels}
    tol = cfg["zone_width_pips"]*5
    t = m.index
    b = m.bias.to_numpy()
    trig = engulf(m.o.to_numpy(),m.c.to_numpy())
    ok = m.complete.to_numpy()
    for i,r in enumerate(h4.itertuples()):
        j = t.searchsorted(r.Index)
        if j<8 or j>=len(t) or t[j]!=r.Index or t[j]-t[j-8]!=pd.Timedelta(hours=4) or not ok[j-7:j+1].all():
            continue
        side = b[j-8]
        if side==0 or b[j]!=side or side*(r.c-r.o)<=0:
            continue
        wick = r.o-r.l if side==1 else r.h-r.o
        if wick<abs(r.c-r.o):
            continue
        for k in ("D","W"):
            ix = at[k][i]
            if ix<0:
                continue
            d,centers = levels[k][ix]
            if d!=side or not len(centers):
                continue
            valid = centers[(side*(r.o-centers)>0)&(side*(r.c-centers)>tol)&
                            (r.l<=centers+tol)&(r.h>=centers-tol)]
            if len(valid):
                center = valid[np.argmin(abs(valid-r.o))]
                break
        else:
            continue
        row = dict(shift_at=t[j],side=side,W=m.W.iloc[j],D=m.D.iloc[j],H4=m.H4.iloc[j],
                   zone=k,touch_at=t[j],signal=pd.NaT,stop=np.nan,center=center,
                   unanimous=False,ema_ok=False,reason="no_trigger")
        for u in range(j+1,min(len(t),j+9)):
            if not ok[u] or b[u]!=side or t[u]-t[j]!=pd.Timedelta(minutes=30*(u-j)):
                break
            if (side==1 and m.l.iloc[u]<r.l) or (side==-1 and m.h.iloc[u]>r.h):
                break
            if trig[u]==side and side*(m.c.iloc[u]-center)>0:
                stop = r.l if side==1 else max(r.ah,m.ah.iloc[j+1:u+1].max())
                row.update(signal=t[u],stop=int(stop-side*cfg["buffer_pips"]*10),reason="ready",
                           unanimous=bool(m.W.iloc[u]==m.D.iloc[u]==m.H4.iloc[u]==side),
                           ema_ok=bool(side*(m.c.iloc[u]-m.ema.iloc[u])>0))
                break
        yield row


def process(pair):
    q = pd.read_pickle(ROOT/(pair+".pkl"))
    tape = Tape(q)
    results = []
    for v,minutes,fn in [('NY_M15',15,scan),('H4_rejection',30,reject)]:
        cfg = CFG|dict(minutes=minutes)
        rows = []
        for part in pieces(q):
            if len(part)<2:
                continue
            m,h = context(ny_clock(part),cfg)
            rows.extend(fn(m,h,cfg))
        x = pd.DataFrame(rows)
        if x.empty:
            continue
        for key in ['signal','touch_at','shift_at']:
            x[key] = utc(x[key])
        fills,decisions = replay(tape,x,pair,v)
        save(pair+'_'+v,decisions,ROOT)
        results.extend(fills)
    print(pair,'finished',flush=True)
    return results


if __name__=="__main__":
    with ProcessPoolExecutor(2) as pool:
        trades = pd.DataFrame([r for part in pool.map(process,PAIRS) for r in part]).sort_values(["entered","pair","variant"])
    save("follow_orders",trades,ROOT)
    save("follow_fills",trades.drop(columns=['entry','stop','target','exit_price','center']))
    rows = []
    for v in ['NY_M15','H4_rejection']:
        group = trades[trades.variant==v]
        for split,start,end in SPLITS+[('all',SPLITS[0][1],SPLITS[-1][2])]:
            f = group if split=='all' else group[group.split==split]
            lo,hi = bootstrap(f,start,end)
            rows.append(dict(variant=v,split=split,**summary(f),low=lo,high=hi))
    save("follow",pd.DataFrame(rows))
    print(pd.DataFrame(rows).round(3).to_string(index=False))
