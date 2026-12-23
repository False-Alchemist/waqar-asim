"""Prepare local paired chart replays, keyed to PDF commentary, not to outcomes."""
from pathlib import Path
import csv
import json
import pandas as pd
from market import load, PAIRS

def export(book):
    result={}
    with open("data/claims.csv") as file:
        for c in csv.DictReader(file):
            h,m=map(int,c["commentary_utc"].split(":"))
            t=h*60+m
            windows={}
            for p in PAIRS:
                quotes=book[p][pd.Timestamp(c["date"])][t-90:t+30,:4]
                windows[p]=[[int(x) for x in row] if pd.notna(row[0]) else None for row in quotes]
            result[c["id"]]=windows
    Path("private/windows.json").write_text(json.dumps(result,separators=(",",":")))

if __name__=="__main__":
    export(load(json.loads(Path("rules.json").read_text()))[1])
