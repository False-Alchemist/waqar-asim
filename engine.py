"""Daily event replay. Input is a 1,440 x 8 tick array per currency pair. No claim inputs."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from functools import lru_cache

import pandas as pd
import numpy as np
from market import BO, BH, BL, BC, AO, AH, AL, AC, PAIRS


@lru_cache(None)
def local_minute(day, zone, hhmm):
    local = datetime.combine(day, datetime.strptime(hhmm, "%H:%M").time(), ZoneInfo(zone))
    utc = local.astimezone(timezone.utc)
    return utc.hour*60 + utc.minute


def session_at(day, minute, cfg):
    for name, zone, start, end in cfg["sessions"]:
        if local_minute(day, zone, start) <= minute < local_minute(day, zone, end):
            return name


def levels(q, previous, cfg):
    for label, (a,b) in cfg["ranges_utc"].items():
        past = label == "previous_weekday"
        history = (previous if past else q)[a:b]
        if np.isfinite(history[:,BO]).mean() < cfg["min_history_fraction"]:
            continue
        for d, col in [(1, BL), (-1, BH)]:  # signed prices fall through a level, then rise
            level = np.nanmin(d*history[:,col])
            first = 0 if past else b
            moves = np.flatnonzero(d*q[first:cfg["flat_utc_minute"],col] <= level-cfg["penetration_ticks"])
            t = first + int(moves[0]) if len(moves) else None
            yield (label,d), (level,first,t)


def confirms(q, t, d, n):
    prev = q[t-n:t, BH if d==1 else BL]
    if d*q[t,BC] > np.max(d*prev):
        return "m1"
    if (t+1)%5 == 0:
        o1,c1,o2,c2 = d*np.array([q[t-9,BO],q[t-5,BC],q[t-4,BO],q[t,BC]])
        if c1 < o1 and c2 > o2 and o2 <= c1 and c2 >= o1:
            return "m5"
    return None


def evaluate(day, q, peer, key, level_info, other, cfg, row):
    level,start,t = level_info
    _,d = key
    session = session_at(day,t,cfg)
    if not session:
        return "off_hours"
    row["session"] = session
    k = cfg["pivot_bars"]
    if (np.isfinite(q[start:t+1,BO]).mean() < cfg["min_history_fraction"]
            or not np.isfinite(q[t-max(k,10,cfg["structure_bars"]):t,BO]).all()):
        return "history_gap"
    for j in range(t,t+cfg["confirm_minutes"]+1):
        if session_at(day,j+1,cfg) != session:
            return "window_ended"
        if np.isnan(q[j,BO]):
            return "signal_gap"
        if d*q[j,BC] <= level:
            if j >= t+cfg["reclaim_minutes"] and "reclaim" not in row:
                return "no_reclaim"
            continue
        row.setdefault("reclaim",j)
        trigger = "reclaim" if cfg.get("skip_confirmation") else confirms(q,j,d,cfg["structure_bars"])
        if not trigger:
            continue
        row.update(signal=j,trigger=trigger,entry=j+1)
        divergence = "unknown"
        if key in other:
            _,base,hit = other[key]
            if np.isfinite(peer[base:j+1,BO]).mean() >= cfg["min_history_fraction"] and np.isfinite(peer[t:j+1,BO]).all():
                divergence = "yes" if hit is None or hit>j else "no"
        row["divergence"] = divergence
        if cfg.get("require_divergence") and divergence!="yes":
            return "no_divergence"
        if not np.isfinite(q[j+1,BO]):
            return "no_open"
        spread = q[j+1,AO]-q[j+1,BO]
        row["spread"] = int(spread)
        if spread > cfg["max_spread_ticks"]:
            return "spread"
        # All prices below signed, so a profitable trade always moves up.
        entry = d*q[j+1, AO if d==1 else BO]+cfg["slippage_ticks"]
        stop = np.min(d*q[t:j+1,BL if d==1 else AH])-cfg["stop_buffer_ticks"]
        risk = entry-stop
        row["risk"] = int(risk)
        if not cfg["min_risk_ticks"] <= risk <= cfg["max_risk_ticks"]:
            return "risk"
        if d*q[j+1,BO if d==1 else AO] <= stop:
            return "invalid_open"
        pivot = np.max(d*q[t-k:t,BH if d==1 else AL])
        row.update(fill_signed=int(entry),pivot_signed=int(pivot))
        return "eligible"
    return "no_shift"


def settle(q, row, cfg):
    """Pessimistic path when M1 extrema cannot be ordered. All times are bar labels."""
    d = 1 if row["side"]=="long" else -1
    op,hi,lo = (BO,BH,BL) if d==1 else (AO,AL,AH)
    fill,risk = row["fill_signed"],row["risk"]
    stop = fill-risk
    target = fill+cfg["partial_r"]*risk
    final = fill+cfg["final_r"]*risk
    protect = max(row["pivot_signed"],fill+cfg["protect_floor_r"]*risk)
    slip = cfg["slippage_ticks"]
    partial = be = None
    bank = 0.0
    size = 1.
    ambiguous = False
    for i in range(row["entry"],cfg["flat_utc_minute"]+1):
        if np.isnan(q[i,op]):
            # No interpolation or look-ahead. Charge a stop on remaining quantity.
            exit_at,why = stop-slip,"gap_assumption"
            break
        opening = d*q[i,op]
        if i==cfg["flat_utc_minute"]:
            exit_at,why = opening-slip,"time"
            break
        best,worst = d*q[i,hi],d*q[i,lo]
        if worst <= stop:
            ambiguous = best >= (target if partial is None else final)
            exit_at,why = min(opening,stop)-slip,"protected" if be is not None else "stop"
            break
        if partial is None and best >= target:
            bank,size,partial = .5*cfg["partial_r"],.5,i
        if best >= final:
            exit_at,why = final,"target"
            break
        if be is None and (best >= protect or partial is not None):
            stop,be = fill,i+1
    gross = bank + size*(exit_at-fill)/risk
    return dict(exit=i,reason=why,protected_from=be,partial=partial,ambiguous=int(ambiguous),
                pre_commission_r=gross,net_r=gross-cfg["round_trip_commission_ticks"]/risk)


def simulate(days,book,cfg):
    decisions,trades=[],[]
    for day in days:
        prior = day - pd.offsets.BDay()
        refs = {p:dict(levels(book[p][day],book[p][prior],cfg)) for p in PAIRS}
        pending = []
        for pair,peer in (PAIRS,PAIRS[::-1]):
            for key,(level,start,t) in refs[pair].items():
                if t is None:
                    continue
                row = dict(date=str(day.date()),pair=pair,side="long" if key[1]==1 else "short",
                           reference=key[0],sweep=t)
                row["status"] = evaluate(day,book[pair][day],book[peer][day],key,(level,start,t),
                                         refs[peer],cfg,row)
                decisions.append(row)
                if row["status"]=="eligible":
                    pending.append(row)
        busy_until = -1
        entries = dict.fromkeys(PAIRS,0)
        for row in sorted(pending,key=lambda r:(r["entry"],r["pair"],r["reference"],r["side"])):
            pair=row["pair"]
            if row["entry"] <= busy_until:
                row["status"]="occupied"
            elif entries[pair] >= cfg["daily_entries_per_pair"]:
                row["status"]="daily_cap"
            else:
                row["status"]="filled"
                trade = {**row,**settle(book[pair][day],row,cfg)}
                busy_until = trade["exit"]
                entries[pair]+=1
                trades.append(trade)
    return decisions,trades
