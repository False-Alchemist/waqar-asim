"""Replay the frozen scaffold and paired controls. Run from the repository root."""
import numpy as np
import pandas as pd
from alex.data import ROOT, OUT, PAIRS
from alex.generate import CFG
from alex.execution import Tape, SPLITS


def session(times):
    active = np.zeros(len(times),dtype=bool)
    for tz in ("Europe/London","America/New_York"):
        local = times.dt.tz_localize("UTC").dt.tz_convert(tz)
        active |= (local.dt.hour>=8)&(local.dt.hour<17)&(local.dt.weekday<5)
    return active


def replay(tape, raw, pair, variant, splits=SPLITS):
    records, audits = [], []
    for split,start,end in splits:
        start,end = pd.Timestamp(start),pd.Timestamp(end)
        # Attribute a set-up by the shift. Never carry a pending order across a split.
        x = raw[(raw.shift_at>=start)&(raw.shift_at<end)].copy().reset_index(drop=True)
        aligned = x.reason!="direction_or_warmup"
        if variant!="no_zone":
            x.loc[aligned&(x.zone==""),"reason"]="no_zone"
        for passed,label in [(x.signal<end,"split_boundary"),(session(x.signal),"session"),
                              (x.unanimous if variant=="unanimous" else pd.Series(True,index=x.index),"not_unanimous"),
                              (x.ema_ok if variant=="EMA50" else pd.Series(True,index=x.index),"ema_side")]:
            x.loc[(x.reason=="ready")&~passed,"reason"]=label
        flat = pd.Timestamp.min
        for r in x[x.reason=="ready"].sort_values('signal').itertuples():
            if r.signal<=flat:
                x.at[r.Index,"reason"]="already_in"
                continue
            fill,reason = tape.trade(r.signal,r.side,int(r.stop),end,CFG,structural=variant=="daily_target")
            x.at[r.Index,"reason"]=reason
            if fill:
                flat = fill['exited']
                records.append(dict(pair=pair,variant=variant,split=split,shift_at=r.shift_at,
                                    W=r.W,D=r.D,H4=r.H4,zone=r.zone,center=r.center,
                                    touch_at=r.touch_at,ema_ok=r.ema_ok,unanimous=r.unanimous,**fill))
        audits.append(x.assign(pair=pair,split=split,variant=variant))
    return records,pd.concat(audits,ignore_index=True)


def summary(f):
    x = f.sort_values(['exited','pair'])
    y = x.net_r.to_numpy()
    curve = np.r_[0,np.cumsum(y)]
    return dict(trades=len(x),winners=int((y>0).sum()),win_pct=100*(y>0).mean() if len(y) else np.nan,
                spread_only_r=x.spread_only_r.sum(),net_r=y.sum(),mean_r=y.mean() if len(y) else np.nan,
                pf=y[y>0].sum()/-y[y<0].sum() if any(y<0) else np.nan,
                drawdown_r=max(np.maximum.accumulate(curve)-curve),stress_r=x.stress_r.sum(),
                marked=int(x.outcome.str.endswith('mark').sum()),ambiguous=int(x.ambiguous.sum()))


def bootstrap(f,start,end):
    # Resample whole calendar months jointly across pairs, including months without fills.
    ix = pd.period_range(start,pd.Timestamp(end)-pd.Timedelta(seconds=1),freq="M")
    group = f.groupby(f.entered.dt.to_period('M')).net_r.agg(['sum','size']).reindex(ix,fill_value=0)
    draws = np.random.default_rng(2412).integers(len(ix),size=(10000,len(ix)))
    rr,n = group.to_numpy()[draws].sum(axis=1).T
    return np.percentile(rr[n>0]/n[n>0],[2.5,97.5]) if n.any() else [np.nan,np.nan]


def save(name,table,path=OUT):
    table.to_csv(path/(name+'.csv'),index=False,float_format='%.6f')


def main():
    rows,audits = [],[]
    variants = [CFG["primary"],*CFG["comparisons"]]
    for p in PAIRS:
        tape = Tape(pd.read_pickle(ROOT/(p+".pkl")))
        data = {m:pd.read_pickle(ROOT/f"{p}_{m}.pkl") for m in (15,30)}
        for v in variants:
            records,audit = replay(tape,data[30 if v=="M30" else 15],p,v)
            rows.extend(records)
            audits.append(audit)
        print("replayed",p,flush=True)
    trades = pd.DataFrame(rows).sort_values(['entered','pair','variant'])
    audit = pd.concat(audits,ignore_index=True)
    save('decisions',audit[audit.variant.isin(['M15','M30'])],ROOT)
    save('orders',trades,ROOT)
    save('fills',trades.drop(columns=['entry','stop','target','exit_price','center']))
    save('filters',audit.groupby(['variant','split','pair','reason']).size().reset_index(name='count'))
    stats = []
    for v in variants:
        group = trades[trades.variant==v]
        for split,start,end in SPLITS+[("all",SPLITS[0][1],SPLITS[-1][2])]:
            sample = group if split=="all" else group[group.split==split]
            lo,hi = bootstrap(sample,start,end)
            stats.append(dict(variant=v,split=split,pair="all",**summary(sample),low=lo,high=hi))
            for p in PAIRS:
                stats.append(dict(variant=v,split=split,pair=p,**summary(sample[sample.pair==p])))
    frame = pd.DataFrame(stats)
    save("performance",frame)
    save("yearly",pd.DataFrame([dict(variant=v,year=year,**summary(sub)) for (v,year),sub in
            trades.groupby(['variant',trades.entered.dt.year])]))
    print(frame[(frame.pair=="all")&((frame.variant=="M15")|(frame.split=="test"))].round(3).to_string(index=False))


if __name__=="__main__":
    main()
