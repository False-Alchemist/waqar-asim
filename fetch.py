"""Cache sample bid/ask quotes locally. FXCM permits personal use only."""
import argparse
import csv
import gzip
import hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import sleep
import requests

ROOT = Path("private/quotes")
URL = "https://candledata.fxcorporate.com/m1/"
PAIRS = ("EURUSD", "GBPUSD")

def fetch(key):
    path = ROOT / key
    path.parent.mkdir(parents=True, exist_ok=True)
    for i in range(3):
        try:
            if path.exists():
                data = path.read_bytes()
            else:
                with requests.get(URL + key, timeout=35) as response:
                    response.raise_for_status()
                    data = response.content
            body = gzip.decompress(data)
            if b"BidOpen" not in body[:160] or not body.count(b"\n"):
                raise ValueError("unexpected data")
            if not path.exists():
                path.write_bytes(data)
            return key, hashlib.sha256(data).hexdigest(), "ok"
        except Exception as exc:
            message = str(exc)
            if isinstance(exc, requests.HTTPError) and exc.response.status_code in (403,404):
                break
            sleep(2**i)
    print(key, message, flush=True)
    return key, "", message

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh",action="store_true",help="rebuild inventory including new weeks in the study range")
    args = parser.parse_args()
    lock = Path("data/quotes.csv")
    pinned = lock.exists() and not args.refresh
    if pinned:
        with lock.open() as f:
            expected = {r['file']:r['sha256'] for r in csv.DictReader(f) if r["status"]=="ok"}
        keys = list(expected)
    else:
        keys = [f"{pair}/{year}/{week}.csv.gz" for year in range(2023,2027)
                for week in range(44 if year==2023 else 1,48 if year==2026 else 54) for pair in PAIRS]
    with ThreadPoolExecutor(5) as pool:
        rows = list(pool.map(fetch, keys))
    if pinned:
        mismatch = [k for k,h,_ in rows if h!=expected[k]]
        if mismatch:
            raise SystemExit(f"Changed or missing data: {mismatch}")
    else:
        with lock.open("w") as f:
            writer = csv.writer(f,lineterminator="\n")
            writer.writerow(["file","sha256","status"])
            writer.writerows(rows)
    print(sum(s=="ok" for _,_,s in rows), "files verified out of",len(rows))
