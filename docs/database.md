# Local study database

Open `private/study.html` in a browser. For each case, the initial view ends one minute before the selected commentary. Reveal adds 30 bars starting with that minute, the PDF chart and record panels, the selected text crop, and documented decision events where available. Time is UTC. Original images can already show subsequent prices. The viewer is an exercise in chart interpretation. The list has been selected because a call was reported.

Open `private/study.sqlite` in a SQLite client. Queries below work without additional extensions.

```sql
SELECT id, ledger_id, date, commentary_utc, pair, side, result_pp,
       base_match, second_match, held_match
FROM cases WHERE evidence_tags LIKE '%divergence%' ORDER BY id;

SELECT reported_utc, stage, observation, page
FROM decisions WHERE id = 80 ORDER BY reported_utc;

SELECT name, source_id, ms, sha256, length(jpeg) AS bytes
FROM images WHERE kind = 'x' ORDER BY source_id, ms;

SELECT pair, relative_minute, bid_close / 100000.0 AS close
FROM replay WHERE id = 80 AND relative_minute BETWEEN -10 AND -1
ORDER BY relative_minute, pair;

SELECT date, pair, side, first, sweep, signal, entry, exit, reason, net_r
FROM trades_second_run WHERE date = '2026-09-09' ORDER BY entry;
```

| Table | Key and meaning |
|---|---|
| cases | One row per printed trade, with original ledger ID and three match flags |
| claims | Source page, commentary UTC, side, nominal risk percent, reported contribution in percentage points, printed labels and interpreted pipe-separated tags |
| decisions | Four detailed cases with page references and reported UTC times |
| posts, frames | Additional X observations and clip samples. The asset suffix distinguishes the second clip in a post |
| youtube, lessons | Video IDs, publication date, source class and time in seconds from clip start |
| images | JPEG BLOBs keyed by name. PDF source ID is the printed trade number. X uses the asset key. Covers use video IDs |
| replay | M1 bid OHLC in integer ticks, from −90 through +29 relative to the commentary minute |
| alignment and variants | Call-level comparison and a compact description of candidates. V2 lists completed patterns only |
| trades and trades_MODEL | Public derived executions without original quote levels. Time fields are minutes after midnight UTC |
| local_events_MODEL, local_trades_MODEL | Local decisions and executions. Multiply signed prices by +1 for longs or −1 for shorts, then divide by 100000 |
| summary, followup, control | Model results, timing comparisons and scenario sensitivities |
| coverage, quality, rejections, breakdown | Input checks, base-model breakdowns and selection counts |

The HTML embeds its data. The local SQLite copy contains original media and price windows. Keep both files private. Quoted prices, UTC bar times, phone clocks, video offsets and X publication times have different meanings.
