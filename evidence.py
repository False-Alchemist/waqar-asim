"""Local research copy. All raw media stays outside version control."""
import argparse
import base64
import csv
import hashlib
import json
import sqlite3
from pathlib import Path

import fitz
import pandas as pd

from frames import capture
from screens import digest

LOCAL=Path("private")
PDF_SHA="d38150a87f50c7804541d8e91e03ee0bbfd3adb59b68b9eedd8b3f65a4920310"

def images(pdf):
    if hashlib.sha256(pdf.read_bytes()).hexdigest()!=PDF_SHA:
        raise ValueError("This ledger requires the edition and page layout specified in docs/sources.md")
    document=fitz.open(pdf)
    for i in range(1,106):
        page=document[35+i]
        # These pages insert a reconciliation note above the images.
        top={48:233,94:248,98:233,99:233,100:233,101:219,102:248}.get(i,137)
        for label,rect in [("chart",(65,top,297,573)),("panel",(316,top,548,573)),("notes",(64,578,550,705))]:
            name=f"{label}-{i}"
            path=LOCAL/"crops"/(name+("-v2" if top!=137 else "")+".jpg")
            if not path.exists():
                pix=page.get_pixmap(matrix=fitz.Matrix(3,3),clip=rect)
                path.write_bytes(pix.tobytes("jpg",jpg_quality=89))
            yield name,"pdf",str(i),None,path


def video_images(videos,lessons):
    # Optional media in the user's possession, named VIDEO_ID.mp4.
    for key in videos.video_id:
        cover=LOCAL/"covers"/(key+".jpg")
        if cover.exists():
            yield "cover-"+key,"cover",key,None,cover
        movie=LOCAL/"youtube"/(key+".mp4")
        if not movie.exists():
            continue
        sha=hashlib.sha256(movie.read_bytes()).hexdigest()
        for sec in lessons[lessons.video_id==key].second:
            name=f"yt-{key}-{sec}"
            path=LOCAL/"frames"/(name+"-"+sha[:16]+".jpg")
            if not path.exists():
                capture(movie,int(sec)*1000,path)
            yield name,"youtube",key,int(sec)*1000,path


def build(pdf):
    (LOCAL/"crops").mkdir(exist_ok=True,parents=True)
    db=sqlite3.connect(LOCAL/"study.sqlite")
    data={}
    for folder,names in [("data","claims decisions frames ledger lessons youtube posts alternatives rationales observations episodes excerpts"),
                         ("reports","pivot_audit earlier clock_check alignment alignment_second_run alignment_held_pair alignment_london_3_5 summary followup control trades coverage quality breakdown rejections trades_held_pair trades_london_3_5 trades_second_run trades_second_run_cost")]:
        for name in names.split():
            table=pd.read_csv(f"{folder}/{name}.csv",dtype={"asset":str})
            table.to_sql(name,db,index=False,if_exists="replace")
            if name in "claims decisions frames ledger lessons youtube posts alternatives rationales observations episodes earlier clock_check alignment alignment_second_run alignment_held_pair summary followup control trades".split():
                data[name]=json.loads(table.to_json(orient="records"))
    for model in ["base","divergence_only","reclaim_only","higher_cost","late_protection","second_run","held_pair","london_3_5","second_run_cost"]:
        for category in ["events","trades"]:
            path=LOCAL/f"{category}_{model}.csv"
            if path.exists():
                pd.read_csv(path).to_sql("local_"+path.stem,db,index=False,if_exists="replace")
    db.executescript("""
    DROP TABLE IF EXISTS images;
    CREATE TABLE images(name TEXT PRIMARY KEY, kind TEXT, source_id TEXT, ms INTEGER, sha256 TEXT, jpeg BLOB);
    DROP TABLE IF EXISTS replay;
    CREATE TABLE replay(id INTEGER, pair TEXT, relative_minute INTEGER, bid_open INTEGER, bid_high INTEGER,
        bid_low INTEGER, bid_close INTEGER, PRIMARY KEY(id,pair,relative_minute));
    CREATE UNIQUE INDEX IF NOT EXISTS case_id ON claims(id);
    CREATE UNIQUE INDEX IF NOT EXISTS label ON ledger(ledger_id);
    DROP VIEW IF EXISTS cases;
    CREATE VIEW cases AS SELECT c.*,l.ledger_id,a.matched AS base_match,b.matched AS second_match,
        h.matched AS held_match FROM claims c JOIN ledger l USING(id) JOIN alignment a USING(id)
        JOIN alignment_second_run b USING(id) JOIN alignment_held_pair h USING(id);
    """)
    data["windows"]=json.loads((LOCAL/"windows.json").read_text())
    for key,series in data["windows"].items():
        for pair,bars in series.items():
            db.executemany("INSERT INTO replay VALUES(?,?,?,?,?,?,?)",
                [(int(key),pair,n-90,*(bar or [None]*4)) for n,bar in enumerate(bars)])
    data["compare"]=json.loads((LOCAL/"compare.json").read_text())
    db.executescript("""
    DROP TABLE IF EXISTS comparisons;
    CREATE TABLE comparisons(idx INTEGER PRIMARY KEY, id INTEGER, kind TEXT, a TEXT, b TEXT, explanation TEXT);
    DROP TABLE IF EXISTS snapshots;
    CREATE TABLE snapshots(idx INTEGER, pane TEXT, pair TEXT, relative_minute INTEGER,
        bid_open INTEGER, bid_high INTEGER, bid_low INTEGER, bid_close INTEGER,
        PRIMARY KEY(idx,pane,pair,relative_minute));
    CREATE UNIQUE INDEX IF NOT EXISTS rationale_id ON rationales(id);
    CREATE UNIQUE INDEX IF NOT EXISTS observation_time ON observations(video_id, second);
    DROP VIEW IF EXISTS evidence_map;
    CREATE VIEW evidence_map AS SELECT c.id,c.page,c.date,c.pair,c.side,c.commentary_utc,
        r.family,r.support,r.reported_logic,r.visible_chart,r.unresolved,e.episode,e.role
        FROM claims c JOIN rationales r USING(id) LEFT JOIN episodes e USING(id);
    """)
    for n, comparison in enumerate(data["compare"],start=1):
        db.execute("INSERT INTO comparisons VALUES(?,?,?,?,?,?)",
            (n,*(comparison[k] for k in ["id","kind","a","b","explanation"])))
        for pane in ("left","right"):
            for pair,bars in comparison[pane].items():
                db.executemany("INSERT INTO snapshots VALUES(?,?,?,?,?,?,?,?)",
                    [(n,pane,pair,j-30,*bar) for j,bar in enumerate(bars)])
    data["images"]={}
    def store(name,kind,key,ms,path):
        raw=path.read_bytes()
        db.execute("INSERT INTO images VALUES(?,?,?,?,?,?)",(name,kind,key,ms,hashlib.sha256(raw).hexdigest(),raw))
        data["images"][name]=base64.b64encode(raw).decode()
    if pdf:
        for record in images(pdf):
            store(*record)
    for r in data["frames"]:
        key=f"{r['asset']}-{r['ms']}"
        path=LOCAL/"frames"/(key+".jpg")
        if path.exists():
            store(key,"x",r["asset"],r["ms"],path)
    for record in video_images(pd.DataFrame(data["youtube"]),pd.DataFrame(data["lessons"])):
        store(*record)
    for r in data["observations"]:
        vid,t=r["video_id"],r["second"]
        path=LOCAL/"screens"/f"{vid}_{t}.jpg"
        if path.exists():
            if digest(path)!=r["frame_sha256"]:
                print("Review re-encoded image before relying on it",path)
            store(f"still-{vid}-{t}","youtube",vid,t*1000,path)
    db.commit()
    print(db.execute("SELECT kind, count(*) FROM images GROUP BY kind").fetchall())
    print(db.execute("PRAGMA integrity_check").fetchall())
    db.close()
    page=Path("viewer.html").read_text()
    (LOCAL/"study.html").write_text(page.replace("/*PAYLOAD*/null",json.dumps(data,separators=(",",":")).replace("</","<\\/")))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf",type=Path)
    build(parser.parse_args().pdf)
