"""Frame extraction from time-bounded private excerpts or licensed full files."""
from pathlib import Path
import csv
import hashlib
import argparse
from frames import capture

MEDIA = Path("private/screens")

def digest(path):
    with path.open("rb") as f:
        h=hashlib.sha256()
        for block in iter(lambda:f.read(1048576),b""):
            h.update(block)
    return h.hexdigest()

def extract(full=False):
    with open("data/excerpts.csv") as f:
        excerpts=list(csv.DictReader(f))
    if full:
        with open("data/observations.csv") as f:
            for row in csv.DictReader(f):
                if row["clip"]=="direct":
                    t=row["second"]
                    excerpts.append(dict(video_id=row["video_id"], samples=t, start=0, end=int(t)+1))
    for r in excerpts:
        key=r["video_id"]
        path=Path("private/youtube")/(key+".mp4") if full else MEDIA/f"source{r['clip']}.mp4"
        if not path.exists():
            continue
        if not full and digest(path)!=r["sha256"]:
            raise ValueError(f"Source changed at {path}")
        for t in map(int,r["samples"].split()):
            assert int(r["start"]) <= t < int(r["end"])
            output=MEDIA/f"{key}_{t}.jpg"
            if not output.exists():
                capture(path,1000*(t if full else t-int(r["start"])),output)
            print(output,flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full",action="store_true",help="Use full movies instead of excerpts")
    extract(parser.parse_args().full)
