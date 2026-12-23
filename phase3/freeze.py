"""Lock ledger membership and the scoring protocol without writing outcomes."""
import csv,hashlib,json
from pathlib import Path
src=Path("data/claims.csv")
rows=list(csv.DictReader(src.open()))
assert len(rows)==105 and rows[52]["date"]<rows[53]["date"]
plan={"as_of_utc":"2026-12-23T10:04:00Z","source_sha256":hashlib.sha256(src.read_bytes()).hexdigest(),
"design_ids":[1,53],"evaluation_ids":[54,105],"split_date":rows[53]["date"],
"last_post":"2026-11-18T14:40:00Z","forward_first_eligible_minute":"2026-11-18T14:41:00Z",
"primary":"One unique model fill on the same date, pair and side, -30 through +5 minutes from the selected commentary. Maximize count then minimize total absolute timing error. No reuse.",
"secondary":"Also score ±5 and ±30. Count all other fills on those dates. Compare to a same-month covered weekday shuffle with 5000 draws using seed 812.",
"disclosure":"All 105 previously reviewed in v1.1. Retrospective chronological holdout for this rule build only. Split after 53 keeps May 20 intact. No fitting after scores.",
"forward":"No carry-in. Only new setups after cutoff. Report coverage, costs, trade list, net R, hit rate, profit factor and drawdown through latest available data up to as_of_utc. No performance-based selection."}
for name,group in [('design',rows[:53]),('evaluation',rows[53:])]:
 plan[name+'_sha256']=hashlib.sha256(json.dumps(group,sort_keys=True).encode()).hexdigest()
Path("phase3/protocol.json").write_text(json.dumps(plan,indent=2)+'\n')
