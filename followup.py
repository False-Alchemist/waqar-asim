"""Exploratory hypotheses after seeing v1. Reuse the exact v1 settlement policy."""
import json
import hashlib
from pathlib import Path
import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view
from engine import session_at, settle, local_minute
from market import PAIRS, BO, BH, BL, BC, AO, AH, AL, load
from run import compare, stats, save, LOCAL


def first_reactions(q,d,cfg):
    # Mark fresh extremes, then retain the first close through the preceding N bars.
    n,w=cfg["structure_bars"],cfg["context"]
    low,high=d*q[:,BL if d==1 else BH],d*q[:,BH if d==1 else BL]
    threshold=sliding_window_view(high,n).max(1)[:-1]
    shifts=np.r_[np.zeros(n,dtype=bool),d*q[n:,BC]>threshold]
    first=np.flatnonzero(low[w:] < sliding_window_view(low,w).min(1)[:-1])+w
    found={}
    for i in first:
        for j in range(i,min(i+cfg["first_shift_limit"]+1,len(q))):
            if not np.isfinite(low[j]) or low[j]<low[i]:
                break
            if shifts[j]:
                found[int(i)]=int(j)
                break
    return found,low,shifts


def patterns(q,peer,d,cfg):
    reactions,low,shifts=first_reactions(q,d,cfg)
    other,lo2,_=first_reactions(peer,d,cfg)
    held=cfg.get("use_held_pair")
    for i,j in reactions.items():
        if i<240 or i>990:
            continue
        limit=min(i+cfg["second_run_limit"]+1,len(q))
        if held:
            # Allow v1 style reaction on both pairs, then wait for one to hold.
            lag=cfg["paired_lag"]
            choices=[k for k in range(i-lag,i+lag+1) if k in other]
            if not choices:
                continue
            k=min(choices,key=lambda k:(other[k],k))  # first confirmed, never wait for a better fit
            start=max(j,other[k])+1
            for t in range(start,limit):
                if not lo2[t]<lo2[k]:
                    continue
                end=t+cfg["paired_wait"]-1
                if (end<limit and np.all(low[j+1:end+1]>low[i])
                    and np.isfinite(lo2[k:end+1]).all() and np.all(lo2[other[k]+1:t]>=lo2[k])
                    and d*q[end,BC] > d*q[end-1,BC] and d*peer[end,BC]>lo2[k]):
                    yield i,j,t,end
                break
        else:
            for t in range(j+1,limit):
                if not low[t]<low[i]:
                    continue
                for end in range(t,min(t+cfg["confirm_minutes"]+1,len(q))):
                    if shifts[end] and d*q[end,BC]>low[i] and np.isfinite(low[i:end+1]).all():
                        yield i,j,t,end
                        break
                break


def replay(days,book,cfg):
    trades,events=[],[]
    for day in days:
        pending=[]
        for p,p2 in (PAIRS,PAIRS[::-1]):
            q=book[p][day]
            for d in (1,-1):
                for i,j,t,end in patterns(q,book[p2][day],d,cfg):
                    a=end+1
                    session=session_at(day,a,cfg)
                    if not session or session_at(day,t,cfg)!=session:
                        continue
                    if cfg.get("london_only") and session!="London":
                        continue
                    # Avoid using any bar beyond the M1 confirmation except executable opens.
                    row=dict(date=str(day.date()),pair=p,side="long" if d==1 else "short",
                             reference="held_pair" if cfg.get("use_held_pair") else "second_run",
                             first=i,reaction=j,sweep=t,signal=end,entry=a,session=session)
                    events.append(row)
                    if not np.isfinite(q[i:a+1,BO]).all():
                        row["status"]="gap"
                        continue
                    spread=q[a,AO]-q[a,BO]
                    entry=d*q[a,AO if d==1 else BO]+cfg["slippage_ticks"]
                    stop=np.min(d*q[i:a,BL if d==1 else AH])-cfg["stop_buffer_ticks"]
                    risk=entry-stop
                    pivot=np.max(d*q[i:t,BH if d==1 else AL])
                    row.update(spread=int(spread),risk=int(risk),fill_signed=int(entry),pivot_signed=int(pivot))
                    if spread>cfg["max_spread_ticks"]:
                        row["status"]="spread"
                    elif not cfg["min_risk_ticks"]<=risk<=cfg["max_risk_ticks"]:
                        row["status"]="risk"
                    else:
                        pending.append(row)
        busy=-1
        count=dict.fromkeys(PAIRS,0)
        for r in sorted(pending,key=lambda x:(x["entry"],x["pair"],-x["first"],x["side"])):
            p=r["pair"]
            if r["entry"]<=busy:
                r["status"]="occupied"
            elif count[p]>=cfg["daily_entries_per_pair"]:
                r["status"]="daily_cap"
            else:
                r["status"]="filled"
                end=local_minute(day,"Europe/London",cfg["flat_london"]) if cfg.get("london_only") else cfg["flat_utc_minute"]
                trade={**r,**settle(book[p][day],r,{**cfg,"flat_utc_minute":end})}
                trades.append(trade)
                busy=trade["exit"]
                count[p]+=1
    return pd.DataFrame(trades),pd.DataFrame(events)


def main():
    cfg={**json.loads(Path("rules.json").read_text()),**json.loads(Path("followup.json").read_text())}
    days,book,_,_=load(cfg)
    summary=[]
    for name,changes in cfg["experiments"].items():
        t,e=replay(days,book,{**cfg,**changes})
        print(name,len(t),flush=True)
        save(e,"events_"+name,LOCAL)
        if not len(t):
            continue
        save(t,"trades_"+name,LOCAL)
        save(t.drop(columns=["fill_signed","pivot_signed"]),"trades_"+name)
        match=compare(pd.read_csv("data/claims.csv"),t,book,e)
        save(match,"alignment_"+name)
        for period,sub in [("early",t[t.date<cfg["split"]]),("later",t[t.date>=cfg["split"]]),("all",t)]:
            if len(sub):
                summary.append(dict(model=name,period=period,**stats(sub,cfg),matches_all=match.matched.sum() if period=="all" else None))
    save(pd.DataFrame(summary),"followup")
    hashes={p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in ["followup.json","followup.py","rules.json"]}
    Path("reports/followup_hashes.json").write_text(json.dumps(hashes,indent=2)+"\n")


if __name__=="__main__":
    main()
