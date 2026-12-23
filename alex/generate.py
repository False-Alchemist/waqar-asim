"""Generate signal decisions separately from P&L."""
import json
from pathlib import Path
import sys
import pandas as pd
from alex.data import PAIRS, ROOT
from alex.signals import candidates

CFG = json.loads(Path('alex/config.json').read_text())


def generate(pair):
    q = pd.read_pickle(ROOT/(pair+'.pkl'))
    for minutes in (15,30):
        print('scanning',pair,minutes,flush=True)
        x = candidates(q,CFG|{"minutes":minutes})
        x.to_pickle(ROOT / f'{pair}_{minutes}.pkl')
        print('done',pair,minutes,flush=True)


if __name__ == '__main__':
    for pair in sys.argv[1:] or PAIRS:
        generate(pair)
