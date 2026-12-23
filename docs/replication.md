# From chart decisions to orders · research v1.2

**Reject these rules for live use.** They selected 9 of the later 52 posts within the primary timing window, with 131 additional fills on those dates. No later match was within five minutes. The new post-proof simulation lost 22.96R including an open mark. The problem appears well before exit management. The model takes too many small reactions early in the session.

[All 105 decisions](../reports/phase3/case_audit.csv) · [Frozen protocol](../phase3/protocol.json) · [Rule code](../phase3/model.py) · [Five new video sources](../phase3/video_notes.csv) · [Execution results](../reports/phase3/performance.csv)

## How the test was separated

The [split commit](https://github.com/False-Alchemist/waqar-asim/commit/13d098b) keeps May 20, 2024 together. Rows 1–53 are the design sample. Rows 54–105 are reserved for the new comparison. The previous release had already studied the entire ledger. These are retrospective results and some educational material was published after some calls. This cannot simulate knowledge available in 2023. No trade labels, chart annotations, dates of individual calls or reported outcomes are read by the signal model.

The [rule commit](https://github.com/False-Alchemist/waqar-asim/commit/8ec8c8a) precedes scoring. The [replication commit](https://github.com/False-Alchemist/waqar-asim/commit/83b02d5) precedes the post-proof run. The last printed call is row 105 on November 18, 2026 at 14:40 UTC. The forward period begins flat at 14:41 with fresh sweeps only. Earlier prices supply context. It ends at the prespecified December 23, 2026 10:04 UTC cutoff, exclusive. No parameters were optimized against either score.

## Six decisions made executable

The PDF's page 20 gives the sequence. These are specific research interpretations. The distances, lookbacks, order priority and clock conversions below use assumptions wherever the videos leave room for judgment. Descriptions are for buying. Reverse highs, lows and comparisons for selling. Use EURUSD and GBPUSD M1 bid candles, 10 ticks per pip.

| Decision | Executable rule | Source and uncertainty |
|---|---|---|
| 1. Where is liquidity? | Define the Asian range at 00:00–06:00 UTC, the previous weekday at 00:00–20:00 UTC, the four fully completed clock hours and, for New York, the morning from 06:00 UTC to its window. Require a sweep in the lower half of the four-hour range. Take the nearest untouched high above the proposed order. Require 3R of room at fill. | [Checklist at 30:30](https://www.youtube.com/watch?v=R2ZUyc_LOr0&t=1830s), [premarket map](https://www.youtube.com/watch?v=JIL84taUxjE&t=453s), [shallow pullback](https://www.youtube.com/watch?v=TyY3vzpHfUI&t=1510s). Four hours approximate his impulse. Exact supply, demand and duration remain unresolved. |
| 2. Which run is a trap? | Watch the first penetration of each fixed session or prior-day low, a fresh low through the previous 15 bars, or a peer-only sweep. Require a close back above the reference within four bars including the run. A new lower low kills this watch and can create another. Wait at most ten more minutes after the sweep for confirmation. | [Liquidity cycles](https://www.youtube.com/watch?v=iv1H6QQ0cFQ&t=1041s) and [continuation](https://www.youtube.com/watch?v=A991NXao_Gw&t=1404s). A level overhead can be a destination. The rolling test is broader than the illustrated patterns. |
| 3. When can divergence replace a break? | On the sweep minute require one pair strictly below its own 15-bar low and the other strictly above its own. A later bullish candle closing above its prior close can confirm either the holding pair or the reclaiming pair without a full break. Both charts must have prior data. | [First personal entry](https://www.youtube.com/watch?v=yQvXwQfYZho&t=642s), PDF #21 and #24. Allowing both sides of the split is a broad hypothesis. The exact paired pivot is uncertain. |
| 4. Which order? | First prefer a two-leg pattern defined below. A three-candle imbalance gives a midpoint limit. Otherwise use a stop one tick over the confirming high. Next prefer a closed M5 or M3 body engulf, using a stop above the aggregate high. Otherwise buy next open on a bullish close through three prior highs, or the divergence exception. Pending orders expire after five minutes or at window end. | [Two-leg explanation](https://www.youtube.com/watch?v=R2ZUyc_LOr0&t=2047s) and PDF #79. Exact imbalance, priority and expiration are assumptions. |
| 5. When can risk be reused? | Admit one new risk unit if all open orders already have a protective stop at entry. Hold at most two simultaneous positions and take at most two entries per pair per UTC day. A pending order reserves the slot. | [Protected re-entry](https://www.youtube.com/watch?v=47r8zX2Tk2I&t=830s), PDF #46 and #49. The numerical cap is an assumption and a major source of misses. |
| 6. When is the setup invalid? | Only watch, confirm and fill in 07:30–09:00 Europe/London or 07:30–10:00 America/New_York, with daylight saving, end excluded. Reject opening spread over 1.5 pips, breached stop, reached target, missing setup bars, or insufficient room. Put the stop two ticks beyond the extreme on the liquidation side. Widen to 3 pips if tighter. Reject above 7 pips. | [Timing and stop range](https://www.youtube.com/watch?v=R2ZUyc_LOr0&t=1648s). The slide, narration and ledger do not establish a universal time zone or grace period. PDF #81 is an exception. |

The two-leg proxy requires a pullback close below the preceding close at least two minutes after the sweep, with lows from the pullback through confirmation above the sweep low. The bullish confirming bar must close above the highest high from the sweep through the bar preceding the pullback. The imbalance is a low strictly above the high two bars earlier. A body engulf requires a prior bearish body and current bullish body covering it. Only complete UTC-aligned bars qualify. Ties across orders prioritize the earliest confirmation, then divergence, then a named pool, pair name and most recent sweep.

Protect at entry on the next minute after a close through the highest high from five minutes before the sweep through confirmation or a 3R partial. Exit half at 3R and the remainder at 10R per the PDF convention. The video also teaches fixed 3R exits. The untouched pool is a room filter, not an exit order. Close remaining size at 20:00 UTC. Buy at ask, sell at bid. One tick adverse slippage applies to market and stop fills, time exits and the final mark. Limit fills receive the limit price. Commission is 0.7 pip round trip. An ambiguous stop takes precedence. Pending entry bars get favorable credit only through their close. Missing in-trade prices assume a stop. Protection can still lose after costs. Risk assumptions do not verify the size of any real account.

## Did the model take the same trades?

One fill can match a single call on the same date, pair and side, 30 minutes before through 5 minutes after the post. Within groups maximize count then minimize absolute timing differences. Tighter and wider windows are rematched independently. Calls can appear after entry. These are timing matches with no price or fill verification.

| Sample | Primary | ±5 min | ±30 min | Open at post | Other model fills on those dates | Random-date middle 95% |
|---|---:|---:|---:|---:|---:|---:|
| Design | 5/53 | 2 | 7 | 2 | 139 | 0–6 |
| Later half | 9/52 | 0 | 9 | 5 | 131 | 1–7 |
| All | 14/105 | 2 | 16 | 7 | 270 | 2–11 |

Design matches were #10, 14, 27, 31 and 36. Evaluation matches were #54, 56, 61, 76, 83, 96, 98, 102 and 104. All nine later matches were London trades. Six of the 14 closed before the post. One began five minutes later. Seven overlapped the publication minute, including #36 where the PDF mentions a limit and the model used a stop. #76 and #83 show stronger agreement on divergence, yet their entries are both 11 minutes early. None of these comparisons proves identical execution.

[Timing controls](../reports/phase3/replication_summary.csv) randomize each publication day as a block over distinct covered weekdays within its month, allowing the original date. On 5,000 draws, the later sample averaged 3.419 matches. The add-one fraction reaching nine was 0.0026. Timing appears informative under that control, even though exact selection is poor. Overlapping research, prior exposure to the sample, shared market conditions and a selected publication record limit inference. Of 788 weekdays, 673 had at least 98% of scheduled minutes on both pairs. All published dates met this check. Eligibility for the date control never gates orders.

### Misses and skips

The model generated 2,691 fills over the historical interval, 284 on the 71 call dates. Just 14 of those 284 matched. The printed ledger is incomplete, so the rest cannot be labelled false trades. The [case audit](../reports/phase3/case_audit.csv) assigns one nearby example at the furthest model stage reached. It is a diagnostic, not a causal attribution. The nearest sweep can be ten minutes earlier than the matching window and its decision five minutes earlier.

* 55 misses encountered the position cap. For 54 of them there were already two same-pair fills before publication. In [a separate isolated check](../reports/phase3/cap_check.csv), 45 rows including 20 in the later sample had a blocked order that could have filled under the other price tests. These hypothetical orders can conflict or duplicate each other. This is not 45 additional matches.
* 20 had no overlap with the model hours. The remaining 16 involved failed anchors, missing reclaim or confirmation, market location, available risk, lack of a nearby sweep or insufficient room.
* The [33 source observations](../reports/phase3/decisions.csv) distinguish withholding a signal from declining a method of execution. #79 withheld a later signal because the window had ended. The 15:54 explanation is outside model hours. It does not time the exact opportunity. His earlier choice of a stop was because he lacked an M1 imbalance. #80 waited for M5 engulfing and M1 confirmation. #81 accepted a trade outside his preferred window. A rigid time gate loses that flexibility.
* Of the [84 earlier comparison charts](../reports/phase3/alternatives.csv), five had a model fill within five minutes. The real trader's choice is unknown. His published reason cannot be inferred from a missing post.

## Post-proof simulation

| Metric | Result |
|---|---:|
| Entries across 26 UTC dates | 101 |
| Closed positions | 100, −25.596R |
| Remaining position, liquidation value at cutoff | +2.632R |
| Net including mark | −22.964R |
| Before commission, including spread and slippage | −2.388R |
| Mean net R per entry | −0.227 |
| Profit factor | 0.693 |
| Exit-order peak-to-trough drawdown | 37.255R |
| Positive after costs | 12/101 |
| 95% day-bootstrap interval for mean net R | −0.542 to +0.137 |

R is the planned entry-to-stop distance. Fixed risk units are summed in final exit order, including the last mark. Partial proceeds are recognized together with the remainder. Drawdown omits intratrade fluctuations. Ten thousand resamples of whole UTC dates use seed 812. Only 26 dates are available and the interval crosses zero. The rules hit four entries on 25 dates. Small local sweeps and the broad relative trigger consume risk early. The next research question is how to reject minor reactions before the first entry. No rule was adjusted after the score.

[Daily results](../reports/phase3/daily.csv) · [Order ledger](../reports/phase3/curve.csv) · [Results by session and route](../reports/phase3/performance.csv) · [Data coverage](../reports/phase3/forward_coverage.csv). FXCM M1 through December 18 and [GMO Click FX](https://forex-api.coin.z.com/public/v1/klines?symbol=EUR_USD&priceType=BID&interval=1min&date=20261222) M1 for December 21–23 supply both bid and ask. All eligible session minutes were present on both pairs. Feed differences can change signals. GMO hashes use time-truncated canonical bars without response metadata. Exact source URLs are in the [inventory](../phase3/sources.csv).

## Reproduce

Use the pinned Python dependencies from the repository root. Run `make phase3`. It prepares both price arrays, performs replication and the decision audit, then runs the post-proof simulation and isolated cap diagnostic. The exact signal implementation is in [model.py](../phase3/model.py). Large event logs regenerate locally. The offline report template contains the published run's text and numbers. Recheck the summary before using it for a different run. The new SQLite database includes all candidate rows, source references, matches and executions. Optional sample JPEGs in `private/phase3/VIDEO_ID_SECOND.jpg` enable the private gallery. The previous 47 frames, PDF crops and 105 paired chart replays are in the separate v1.1 viewer.
