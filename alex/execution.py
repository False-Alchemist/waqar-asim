"""Event simulation on M1. Input levels and internal prices in tenths of a pip."""
import numpy as np
import pandas as pd
from alex.data import END, gap_indices

SPLITS = [("development", "2020-01-01", "2024-01-01"),
          ("validation", "2024-01-01", "2025-01-01"),
          ("test", "2025-01-01", str(END.date()))]


def simulate(path, side, entry, stop, target):
    """Only the liquidation side can trigger a fill. Never improve a target on gaps."""
    offset = 0 if side == 1 else 4
    o,h,l,c = path[:,offset:offset+4].T
    adverse, favorable = (l,h) if side == 1 else (h,l)
    loss = side*(adverse-stop) <= 0
    win = side*(favorable-target) >= 0
    hit = np.flatnonzero(loss|win)
    if not len(hit):
        return len(path)-1, int(c[-1]), 'mark', False
    j = hit[0]
    if side*(o[j]-target) >= 0:
        return j, target, 'target', False
    if loss[j]:
        gap = side*(o[j]-stop) < 0
        return j, int(o[j]) if gap else stop, 'stop', bool(win[j] and not gap)
    return j, target, 'target', False


class Tape:
    def __init__(self, q):
        self.t = q.index
        self.v = q.to_numpy()
        self.gaps = np.r_[gap_indices(self.t),len(self.t)]

        # Daily turns confirmed at 22 UTC. Reset at the same holes as the signal model.
        days = (self.t.asi8+pd.Timedelta(hours=2).value)//pd.Timedelta(days=1).value
        self.levels = []
        for start,stop in zip(np.r_[0,self.gaps[:-1]],self.gaps):
            daily = days[start:stop]
            ids = start+np.r_[np.flatnonzero(np.diff(daily)),len(daily)-1]
            closes = self.v[ids,3]
            pivot = ((closes[1:-1]>closes[:-2])&(closes[1:-1]>=closes[2:])) | (
                (closes[1:-1]<closes[:-2])&(closes[1:-1]<=closes[2:]))
            levels = np.full(len(ids),np.nan)
            levels[2:] = np.where(pivot,closes[1:-1],np.nan)
            self.levels.append((days[ids]+1,levels))

    def next_level(self, i, side, entry, length):
        ends,levels = self.levels[self.gaps.searchsorted(i,side="right")]
        day = (self.t[i]+pd.Timedelta(hours=2)).value//pd.Timedelta(days=1).value
        n = ends.searchsorted(day,side='right')
        distances = side*(levels[max(0,n-length):n]-entry)
        ahead = distances[distances>0]
        return int(ahead.min())-10 if len(ahead) else 0

    def trade(self, ts, side, stop, end, cfg, structural=False):
        i = self.t.searchsorted(ts)
        if i == len(self.t) or self.t[i] != ts:
            return None, "no_next_open"
        b,a = (int(self.v[i,k]) for k in (0,4))
        entry = a if side == 1 else b
        risk = side*(entry-stop)
        if risk < cfg["min_pips"]*10 or risk > cfg["max_pips"]*10:
            return None, "stop_distance"
        if (a-b) > min(cfg["max_spread_pips"]*10,cfg["max_spread_r"]*risk):
            return None, "spread"
        distance = cfg["reward"]*risk
        if structural:
            room = self.next_level(i,side,entry,cfg["zone_bars"])
            if room < distance:
                return None, "insufficient_room"
            distance = room
        target = entry + side*distance
        gap = self.gaps[self.gaps.searchsorted(i, side="right")]
        horizon = ts+pd.Timedelta(days=cfg["days"])
        bound = min(horizon,end)
        n = self.t.searchsorted(bound)
        tail = min(n,gap)
        j,price,kind,both = simulate(self.v[i:tail],side,entry,stop,target)
        last = self.t[i+j]
        if kind == 'mark':
            if gap<=n and gap<len(self.t) and self.t[gap]>last+pd.Timedelta(hours=6):
                kind = 'gap_mark'
            else:
                kind = 'time' if horizon < end else 'end_mark'
        nights = (last.normalize()-ts.normalize()).days
        charge = cfg["commission_pips"]+2*cfg["slip_pips"]+nights*cfg["carry_pips"]
        gross = side*(price-entry)/risk
        return dict(entered=ts,exited=last,direction=side,entry=entry,stop=stop,
                    target=target,exit_price=price,outcome=kind,ambiguous=both,
                    risk_pips=risk/10,spread_pips=(a-b)/10,nights=nights,
                    spread_only_r=gross,net_r=gross-charge*10/risk,
                    stress_r=gross-2*charge*10/risk), "filled"
