# Why he took the trade

**The key distinction is between acting on an idea, adding risk and announcing it.** In one filmed example Asim saw a reason to buy before he was willing to make a public call. In another, a second order depended on protecting an earlier position. A rule that searches for a new setup at every tweet is likely to learn the wrong decision.

This release studies selection only. The trading engines and their performance reports are unchanged.

## What we can recover

I reviewed the supplied charts and selected commentary for all 105 rows, using OCR to help with the text. The [case register](../data/rationales.csv) has separate columns for reported reasoning, visible features and the unanswered question. Join to [claims](../data/claims.csv) by id for the PDF page, pair, direction and selected commentary time.

| Support | Rows | Definition |
|---|---:|---|
| Direct | 53 | A specific combination of setup conditions or a distinguishing trigger is stated. It can still lack a price or precise clock. |
| Partial | 38 | A directional idea, a single factor, a watch condition or a risk constraint is available, with substantial detail missing. |
| Missing | 14 | The selected material does not give a usable reason. This includes immediate calls promising later explanation. |

These are single-reviewer judgments informed by retrospective material. The groups measure explanation quality. They do not verify orders. A chart can show a feature without proving that Asim used it. Families give one primary description per row, while the original tags can overlap. A missing tag means unknown. The claims and screenshots include outcomes, so this is discovery work and cannot serve as a held-out evaluation.

Direct video-to-ledger links cover **three rows across two episodes**. [The episode register](../data/episodes.csv) states why. Remaining video examples are analogies. Keep the 105 contributions for reconciliation. Collapsing just the repeated #22/#23 chart leaves 104 records for studying setups, with dependence still possible across other retries and same-day positions.

## December 22, 2023 · #24

The EURUSD long in the [replay](https://www.youtube.com/watch?v=yQvXwQfYZho&t=531s) is especially informative because he explains both the wait and the entry. Compare PDF p. 60. Links below point to video offsets. The left column uses market time.

| UTC | Observation | What changed |
|---|---|---|
| Around 07:00 | [The Asian floor gives way into demand](https://www.youtube.com/watch?v=yQvXwQfYZho&t=379s) near Frankfurt. Both pairs bounce. | Watch. An overhead area that originated the decline still holds. He explicitly [declines the first reaction](https://www.youtube.com/watch?v=yQvXwQfYZho&t=531s). |
| 07:17–07:18 | [The internal lows separate](https://www.youtube.com/watch?v=yQvXwQfYZho&t=615s). GBPUSD falls through its comparable low while EURUSD holds above its own. | He [waits another candle](https://www.youtube.com/watch?v=yQvXwQfYZho&t=635s). Compare the swings formed after the bounce, rather than two original session lows. |
| 07:19:22 | [First buy, displayed quantity 30](https://www.youtube.com/watch?v=yQvXwQfYZho&t=857s). | Divergence is enough for his private buy. He [explains withholding it](https://www.youtube.com/watch?v=yQvXwQfYZho&t=723s) pending a clearer break. |
| Between entries | [EURUSD breaks above supply then pulls back](https://www.youtube.com/watch?v=yQvXwQfYZho&t=752s). | Earlier selling pressure has failed. The replay panes are advanced separately. Only compare synchronized timestamps. |
| 07:41:54 | [Second buy, displayed quantity 10](https://www.youtube.com/watch?v=yQvXwQfYZho&t=857s). | He describes a fresh divergence and reducing the first stop to make room for this add. The [07:42 marker](https://www.youtube.com/watch?v=yQvXwQfYZho&t=802s) may contain later information. |
| 08:08 | [The public text and charts appear in the replay](https://www.youtube.com/watch?v=yQvXwQfYZho&t=832s). | The post names London, accumulation, the Asian low and pair divergence. Using 08:08:00 as a convention, it trails the second buy by 26m06s and the first by 48m38s. |

The on-screen journal specifies Asia/Dubai. Subtract four hours. The tweet's 12:08 PM display is consistent with the same offset and matches the PDF. The post only has minute precision. The journal is shown by the creator and cannot independently establish an execution. The screen measurement at [11:56](https://www.youtube.com/watch?v=yQvXwQfYZho&t=716s) reads 2.73 for a drawn reward-to-risk ratio. The speaker describes a 3R partial. A drawing cannot establish exact stop distance or realized R.

### Do the recorded prices support that reading?

Using FXCM bid lows and only candles closed before each entry minute, subtract the earlier low from the new low in pips. The windows are chosen by inspecting this example. They are a sensitivity check. All right endpoints are excluded.

| Cutoff | Prior lows | Test lows | EURUSD | GBPUSD | Interpretation |
|---|---|---|---:|---:|---|
| 07:19 | 07:07–07:14 | 07:15–07:19 | +1.0 | −1.6 | Clear split before entry |
| 07:41 | 07:24–07:30 | 07:37–07:41 | +2.7 | −1.1 | Split versus the nearer pivots |
| 07:41 | 07:15–07:30 | 07:37–07:41 | +4.6 | +0.9 | Both held versus the broader lows |
| 07:42 | 07:15–07:30 | 07:37–07:42 | +2.7 | −0.4 | Split visible after the fill minute closed |

[Reproduce the measurements](../reports/clock_check.csv). The choice of pivot changes the conclusion. M1 data cannot resolve which ticks were known at 07:41:54. Never use the completed 07:41 bar or the 07:42 screenshot to justify that fill.

## December 21, 2023 · #22 and #23

PDF pp. 58–59 contain identical chart crops, a shared 15:03 post and separate ledger IDs. In the [update visible at 13:50](https://www.youtube.com/watch?v=47r8zX2Tk2I&t=830s), Asim reports a second order after the first was protected, unchanged exposure and two partials. The [phone chart](https://www.youtube.com/watch?v=47r8zX2Tk2I&t=841s) has the same two upper excursions, break, protection line and partial as the PDF.

The [wide view](https://www.youtube.com/watch?v=47r8zX2Tk2I&t=955s) shows the earlier selling idea failing as price clears overhead liquidity. The [close-up](https://www.youtube.com/watch?v=47r8zX2Tk2I&t=1001s) locates a smaller false reaction inside the larger supply test. He describes two legs, a break, an imbalance entry and protection at the next low. His cursor rests at 14:35. The replay already shows the subsequent decline. Neither the cursor nor 15:03 is a verified order time. Which ledger number represents the add is inferred from the suffix.

## When an apparent setup was passed over

[33 decisions and qualifications](../data/alternatives.csv) preserve the difference between a refusal, a watch, a conditional order, a publication choice and a later correction. Times refer to the source statement unless a journal fill is specified.

| Cases | What the other choice was | Consequence for a mechanical system |
|---|---|---|
| 13–16 | GBPUSD looked cleaner, a later update found no qualifying add, and on a different day he wanted buys but could not approve any. | Record preference and side rejection. There is no clock for an individual rejected buy. |
| 48–49 | At 14:00 he expressed doubt on GBPUSD. At 14:08 he cited EURUSD risk protection and a closed M5 rejection. | Log open risk across both pairs and the new candle separately. |
| 53 | He liked EURUSD personally but did not want two official signals in succession. The ledger includes it. | A publication policy can hide a personal trade. |
| 61, 79 | An internal M1 break was preferable to a limit in #61. Missing M1 imbalance prevented a direct second-leg order in #79. A sell stop remained acceptable. | Separate order style from whether the idea qualified. |
| 65–66, 70–71, 90–91 | A loss or protected exit could lead to a retry when the original idea and new confirmation remained. | Reset order state separately from the directional thesis. |
| 79 | After a scratch, he explicitly withheld a later signal because the window had closed. The explanation was posted at 15:54 on p. 24. | Strongest explicit public pass. The actual candidate time and whether he personally traded it are unknown. |
| 80–81 | #80 moved from watch to entry over 39 minutes. #81 was accepted just beyond the key window. | Model a watch state. A hard cutoff requires an explanation for #81. |
| 94, 98 | A trap above was a long target. A trap at the Asian low was a short target. | Classify a level as destination or reversal area before assigning direction. |
| 99, 102 | A pair correction came five minutes later in #99. #102 was acknowledged late. | Separate the originally observable message from later interpretation. |

## What the next rules must explain

Use the following as an annotation protocol before any more trading tests. These are candidate distinctions inferred from examples. The precise numerical rules remain open.

1. **Map the session.** Record the prior-day and Asian highs and lows, nearest pre-existing supply or demand, the pool already taken, and the next potential destination. Tag reversal, continuation, pullback or unknown. A level still ahead may be a target. See #62–63, #82 and #98.
2. **Watch the reaction.** Log first run, first attempted break and whether the originating opposing zone remains defended. A timed sweep can leave the trade on watch. In #24 both pairs initially mirrored each other. In #22 the small first reaction was itself swept.
3. **Identify the confirmation route.** For a two-leg setup, record the intervening pivot, second run, first closed break and presence of an imbalance. For a relative setup, freeze corresponding local pivots on both pairs before the next test. Record which held and which ran. For an engulfing or rejection entry, record the exact bar timeframe, close, and order activation. #21 cautions against requiring a conventional M1 model for every order.
4. **Check risk and execution.** Track current stops, realized partials, exposure across the two pairs and any retry. Separate immediate, limit and stop instructions from an actual fill. Do not assign a new full risk allocation to every add.
5. **Record publication independently.** Use distinct fields for private choice, public decision, time first knowable, later correction and reason. Permit unknown for every field. Do not turn silence into an observed pass.

Vocabulary changes over time. In the selected tags, the first 77 rows mention divergence 12 times, M3 zero times and engulfing zero times. The last 28 mention them 16, 7 and 9 times respectively. This may reflect fuller posts, selection or changing technique. Do not apply a late teaching diagram retroactively as a universal rule.

## Two different comparisons

**Blind review.** The viewer includes seven documented pairs and 84 unlabelled pairs. In the latter, search cutoffs 60 to 31 minutes before the post. Require 30 complete closed bars on both pairs at both cutoffs. The last earlier candle must strictly exceed the preceding 15 highs and close back below for a reported short, or the mirror for a long. Exclude a same-pair ledger post within 15 minutes of that earlier cutoff. Select the latest eligible cutoff per row. This gives 198 candidate minutes across 84 rows, 19 with none, one shared chart and one pair correction excluded. See [the sampling ledger](../reports/earlier.csv).

The direction and day are known retrospectively. These are prompts for visual comparison, with unknown attention and unknown execution. The intervals are close in time and may share a developing setup. The strict sweep screen biases the controls toward a broken level. Do not use them to estimate how often levels hold. Randomized panes show only the preceding 30 closed candles. The PDF and reasons remain hidden until reveal. Saving reviews exports this session's choices in JSON. Each numbered comparison keeps its latest submitted vote. The file contains the pane order for auditing.

**Clock diagnostic.** For a separate descriptive check, compare each post with a fixed cutoff 45 minutes earlier, without screening for sweeps. Use the original pair and direction. Omit #23, #99 and #30, #66, #85 where an earlier comparison lies within 15 minutes of another same-pair post. Compare the last four complete minutes with the immediately preceding ten. For a long, count a higher low on the selected pair and a lower low on the peer. For a short, reverse highs. Ties are separate.

| Eligible sample | At the earlier clock | At publication |
|---|---:|---:|
| All 100 | 11 | 13 |
| 27 explicitly tagged for divergence | 5 | 6 |
| Remaining 73 | 6 | 7 |

[Inspect each classification](../reports/pivot_audit.csv). A fixed rolling comparison at the public clock misses most stated divergences. It can capture entirely different pivots by the time of publication. The sample is selected, overlapping and small. No inference about profitability or the true private skip rate follows.

## Evidence needed before another performance test

Collect continuous decision sequences with clocked candidates, including quiet periods, withdrawn orders and rejected ideas. Freeze one definition per route for pivots, imbalance, candle close, timing exceptions and risk reset. Have a second reviewer label masked charts without outcomes. Resolve disagreements using only information then available. Hold out later dates in whole session groups, keeping repeated posts and adds together. Evaluate agreement on direction, instrument, order type, timing and explicit refusals first. Report label coverage and every exclusion. With just one clear later signal withheld for timing, there is no credible estimate of specificity yet.
