"""Read a hash-pinned, private FXCM M1 archive. Integer units are 1/10 pip."""
import csv
import hashlib
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from market import COLUMNS

PAIRS = ("GBPJPY", "EURUSD", "GBPUSD", "USDCHF")
ROOT = Path("private/alex")
OUT = Path("alex/results")
END = pd.Timestamp("2026-12-19")
START = pd.Timestamp("2020-01-01")


def files():
    keys = {}
    for manifest in ["alex/earlier.csv", "data/quotes.csv", "phase3/sources.csv", "alex/quotes.csv", "alex/swiss.csv"]:
        with open(manifest) as f:
            for row in csv.DictReader(f):
                key = row["file"].removeprefix("quotes/")
                if row.get("status","ok") == "ok" and key.split("/")[0] in PAIRS:
                    if key in keys:
                        raise ValueError("duplicate key " + key)
                    keys[key] = row["sha256"]
    return keys


def verify(key, digest):
    path = Path("private/quotes") / key
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError("quotes changed " + key)
    return path


def acquire():
    from fetch import fetch
    from concurrent.futures import ThreadPoolExecutor
    keys = files()
    with ThreadPoolExecutor(5) as pool:
        for k,h,_ in pool.map(fetch,keys):
            if keys[k] != h:
                raise ValueError("mismatch " + k)


def prepare(pair):
    paths = [verify(k,h) for k,h in files().items() if k.startswith(pair+"/")]
    a = pd.concat([d for p in paths if not (d := pd.read_csv(p)).empty],ignore_index=True)
    q, n, repeats, invalid = clean(a,pair,START,END)
    q.to_pickle(ROOT / (pair+".pkl"))
    breaks = gap_indices(q.index)
    gaps = [dict(pair=pair,last=q.index[j-1],resumed=q.index[j]) for j in breaks]
    return dict(pair=pair,files=len(paths),raw=n,duplicates=repeats,invalid=invalid,
                used=len(q),start=q.index.min(),end=q.index.max(),breaks=len(breaks)), gaps


def clean(a,pair,start=None,end=None):
    n = len(a)
    a.drop_duplicates(inplace=True)
    repeats = n - len(a)
    a.index = pd.to_datetime(a.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
    if not a.index.is_unique or not (a.index == a.index.floor("min")).all():
        raise ValueError("conflicting or unaligned bars")
    if start is not None:
        a = a.loc[a.index >= start]
    if end is not None:
        a = a.loc[a.index < end]
    a = a[COLUMNS].sort_index()
    if not len(a):
        raise ValueError("No data in range")
    t = a.to_numpy() * (1000 if pair.endswith("JPY") else 100000)
    if np.nanmax(abs(t-np.rint(t))) > 1e-5:
        raise ValueError("price precision")
    t = np.rint(t)
    good = np.isfinite(t).all(1) & (t>0).all(1) & (t[:,4:]>=t[:,:4]).all(1)
    for i in (0,4):
        good &= (t[:,i+1]==t[:,i:i+4].max(1)) & (t[:,i+2]==t[:,i:i+4].min(1))
    q = pd.DataFrame(t[good].astype('int32'),index=a.index[good],columns=COLUMNS)
    if q.empty:
        raise ValueError("No valid quotes")
    return q,n,repeats,int((~good).sum())


def gap_indices(idx):
    # Missing >6 hours, except for the normal market weekend.
    j = np.flatnonzero(np.diff(idx.asi8) > pd.Timedelta(hours=6).value)+1
    weekend = (idx[j-1].dayofweek==4)&(idx[j].dayofweek==6)&(
        (idx[j]-idx[j-1])<=pd.Timedelta(hours=54))
    return j[~weekend]


if __name__ == "__main__":
    ROOT.mkdir(exist_ok=True,parents=True)
    OUT.mkdir(exist_ok=True,parents=True)
    if "--download" in sys.argv:
        acquire()
    audit, breaks = [], []
    for pair in PAIRS:
        row, gaps = prepare(pair)
        print(row, flush=True)
        audit.append(row)
        breaks.extend(gaps)
    pd.DataFrame(audit).to_csv(OUT/'coverage.csv',index=False)
    pd.DataFrame(breaks).to_csv(OUT/'gaps.csv',index=False)
