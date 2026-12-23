"""Run the locked experiments, then compare entries to the separate claims ledger."""
from pathlib import Path
import hashlib
import json
import argparse

import pandas as pd
import numpy as np

from market import load, BO
from engine import simulate

OUT=Path("reports")
LOCAL=Path("private")


def save(df,name,folder=OUT):
    df.to_csv(folder/f"{name}.csv",index=False,float_format="%.8g")


def drawdown(x):
    eq=np.r_[0,np.cumsum(x)]
    return (np.maximum.accumulate(eq)-eq).max()


def stats(t,cfg):
    r=t.net_r.to_numpy()
    grouped=t.groupby(pd.to_datetime(t.date).dt.to_period("W")).net_r.agg(["sum","size"])
    idx=np.random.default_rng(cfg["bootstrap_seed"]).integers(len(grouped),size=(cfg["bootstrap_samples"],len(grouped)))
    means=grouped["sum"].to_numpy()[idx].sum(1)/grouped["size"].to_numpy()[idx].sum(1)
    return dict(trades=len(r),active_weeks=len(grouped),wins=int((r>0).sum()),positive_fraction=(r>0).mean(),
                total_r=r.sum(),mean_r=r.mean(),ci_low=np.quantile(means,.025),ci_high=np.quantile(means,.975),
                profit_factor=r[r>0].sum()/-r[r<0].sum() if (r<0).any() else None,
                drawdown_r=drawdown(r),pre_commission_r=t.pre_commission_r.sum(),partials=t.partial.count(),
                final_targets=(t.reason=="target").sum(),ambiguous=t.ambiguous.sum(),
                missing_exits=(t.reason=="gap_assumption").sum())


def compare(claims,t,book,events):
    # Maximum cardinality for fixed-width windows in ascending time within pair+side.
    used=set()
    matches=[]
    for c in claims.sort_values(["date","commentary_utc","id"]).itertuples():
        h,m=map(int,c.commentary_utc.split(":"))
        time=h*60+m
        bars=book[c.pair][pd.Timestamp(c.date)]
        valid=np.isfinite(bars[max(0,time-30):time+31,BO]).sum()
        ok=valid>=60
        same=t[(t.date==c.date)&(t.pair==c.pair)&(t.side==c.side)]
        nearby=same[(same.entry-time).abs()<=30]
        idx=[i for i in nearby.index if i not in used]
        selected=idx[0] if idx and ok else None
        gap=int(t.loc[selected,"entry"]-time) if selected is not None else None
        if selected is not None:
            used.add(selected)
        d=events[(events.date==c.date)&(events.pair==c.pair)&(events.side==c.side)]
        matches.append(dict(id=c.id,observed_minutes=valid,covered=int(ok),same_day=int(bool(len(same))),
                            matched=int(selected is not None),delta_minutes=gap,
                            same_direction_sweeps=" | ".join(f"{s.reference} {s.sweep//60:02}:{s.sweep%60:02} {s.status}" for s in d.itertuples())))
    return pd.DataFrame(matches).sort_values("id")


def main(cfg):
    OUT.mkdir(exist_ok=True)
    days,book,quality,coverage=load(cfg)
    save(quality,"quality")
    save(coverage,"coverage")
    summary,counts,more=[],[],[]
    for label,changes in cfg["experiments"].items():
        decisions,trades=simulate(days,book,{**cfg,**changes})
        d,t=pd.DataFrame(decisions),pd.DataFrame(trades)
        print(label,len(d),len(t),flush=True)
        save(d,f"events_{label}",LOCAL)
        save(t,f"trades_{label}",LOCAL)
        counts.extend(dict(model=label,status=k,count=v) for k,v in d.status.value_counts().items())
        for part,subset in [("early",t[t.date<cfg["split"]]),("later",t[t.date>=cfg["split"]]),("all",t)]:
            if len(subset):
                summary.append(dict(model=label,period=part,**stats(subset,cfg)))
        if label=="base":
            base,base_events=t,d
            for field in ("pair","session","reference","trigger","divergence","reason","year"):
                for val,sub in t.groupby(t.date.str[:4] if field=="year" else field):
                    more.append(dict(field=field,value=val,count=len(sub),sum_r=sub.net_r.sum(),mean_r=sub.net_r.mean()))
            export=t.drop(columns=["fill_signed","pivot_signed"]).copy()
            export["cumulative_r"]=t.net_r.cumsum()
            save(export,"trades")
    save(pd.DataFrame(summary),"summary")
    save(pd.DataFrame(counts),"rejections")
    save(pd.DataFrame(more),"breakdown")
    # No ledger read until all simulations have finished.
    c=pd.read_csv("data/claims.csv")
    check=compare(c,base,book,base_events)
    save(check,"alignment")
    pp=c.result_pp
    fields=dict(rows=len(pp),gains=int((pp>0).sum()),losses=int((pp<0).sum()),flat=int((pp==0).sum()),
                net_pp=round(pp.sum(),4),max_drawdown_pp=round(drawdown(pp),4),
                covered=int(check.covered.sum()),same_day_covered=int((check.same_day*check.covered).sum()),
                within_30m=int(check.matched.sum()))
    print(fields)
    (OUT/"claims.json").write_text(json.dumps(fields,indent=2)+"\n")
    hashes={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in
            ["data/claims.csv","data/quotes.csv","market.py","engine.py","run.py","requirements.txt"]}
    (OUT/"run.json").write_text(json.dumps(dict(settings=cfg,sha256=hashes),indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",default="rules.json")
    main(json.loads(Path(p.parse_args().config).read_text()))
