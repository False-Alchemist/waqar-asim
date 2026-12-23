"""Validate the pinned M1 archive and align both instruments to the UTC minute."""
import csv
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

PAIRS = ["EURUSD", "GBPUSD"]
BO, BH, BL, BC, AO, AH, AL, AC = range(8)
COLUMNS = [s + f for s in ("Bid", "Ask") for f in ("Open", "High", "Low", "Close")]

def read(pair):
    chunks = []
    with open("data/quotes.csv") as file:
        for row in csv.DictReader(file):
            if row["status"] != "ok" or not row["file"].startswith(pair + "/"):
                continue
            path = Path("private/quotes") / row["file"]
            if hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
                raise ValueError(f"data changed: {path}")
            chunks.append(pd.read_csv(path))
    table = pd.concat(chunks, ignore_index=True)
    n = len(table)
    table.drop_duplicates(inplace=True)
    duplicates = n-len(table)
    table.index = pd.to_datetime(table.pop("DateTime"),format="%m/%d/%Y %H:%M:%S.%f")
    if not table.index.is_unique or not (table.index.floor("min")==table.index).all():
        raise ValueError("conflicting or unaligned timestamps")
    quotes = table[COLUMNS].sort_index()
    ticks = quotes.to_numpy()*100000
    if np.nanmax(abs(ticks-np.rint(ticks))) > 1e-5:
        raise ValueError("sub-tick precision")
    ticks = np.rint(ticks)
    good = np.isfinite(ticks).all(1) & (ticks>0).all(1) & (ticks[:,4:]>=ticks[:,:4]).all(1)
    for i in (0,4):
        good &= (ticks[:,i+1] == ticks[:,i:i+4].max(1)) & (ticks[:,i+2] == ticks[:,i:i+4].min(1))
    print(pair, n, "rows,", duplicates, "identical repeats,", (~good).sum(), "invalid")
    return pd.DataFrame(ticks[good],index=quotes.index[good]), dict(pair=pair,raw=n,repeats=duplicates,invalid=int((~good).sum()))

def load(cfg):
    days = pd.bdate_range(cfg["from"], cfg["through"])
    start = days[0]-pd.offsets.BDay()
    grid = pd.date_range(start,days[-1]+pd.Timedelta(days=1),freq="min",inclusive="left")
    book, audit, coverage = {}, [], []
    for pair in PAIRS:
        df, row = read(pair)
        audit.append(row)
        arr = df.reindex(grid).to_numpy().reshape(-1,1440,8)
        book[pair] = {day:arr[(day-start).days] for day in [start,*days]}
        for day in days:
            q = book[pair][day]
            valid = np.isfinite(q[:,BO])
            coverage.append(dict(pair=pair,date=str(day.date()),minutes_00_20=valid[:1200].sum(),
                                 minutes_06_16=valid[360:960].sum()))
    return days,book,pd.DataFrame(audit),pd.DataFrame(coverage)

if __name__=="__main__":
    import json
    _,_,audit,coverage=load(json.loads(Path("rules.json").read_text()))
    print(audit,coverage.describe())
