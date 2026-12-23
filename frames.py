"""Extract samples from local video files with a source hash and millisecond time code."""
from pathlib import Path
import argparse
import hashlib
import subprocess
import csv


def capture(src, ms, dest):
    dest.parent.mkdir(parents=True,exist_ok=True)
    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-threads","3",
        "-ss",str(ms/1000),"-i",str(src),"-frames:v","1","-vf",
        "scale='min(1600,iw)':'min(1920,ih)':force_original_aspect_ratio=decrease",
        "-q:v","2",str(dest)],check=True)
    if not dest.exists():
        raise ValueError("Missing frame")


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("--index",default="data/frames.csv")
    args=p.parse_args()
    hashes={}
    with open(args.index) as f:
        for row in csv.DictReader(f):
            src=args.folder / (row["asset"]+".mp4")
            if src not in hashes:
                hashes[src]=hashlib.sha256(src.read_bytes()).hexdigest()
            if hashes[src]!=row["sha256"]:
                raise ValueError("Wrong source for "+row["asset"])
            ms=int(row["ms"])
            dest=Path("private/frames")/f"{src.stem}-{ms}.jpg"
            capture(src,ms,dest)
            print(dest,flush=True)
