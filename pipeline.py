"""Replay the entire published study on the pinned input files."""
from functools import lru_cache
from pathlib import Path
import json

import controls
import followup
import market
import run
import windows

if __name__=="__main__":
    market.read=lru_cache(maxsize=2)(market.read)
    cfg=json.loads(Path("rules.json").read_text())
    run.main(cfg)
    followup.main()
    controls.main()
    windows.export(market.load(cfg)[1])
