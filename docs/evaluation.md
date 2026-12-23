# Evaluation protocol

## Data boundary

[FXCM sample data](https://github.com/fxcm/MarketData) provides indicative M1 bid and ask OHLC quotes in UTC. Use is subject to the provider’s personal-use terms. The public inputs are [paths, hashes and request status](../data/quotes.csv). The raw feed stays local. Inspect [daily coverage](../reports/coverage.csv) before drawing conclusions.

The inventory probes 326 pair-week paths from week 44 of 2023 through week 47 of 2026, including possible week 53 paths. 280 files were available. A failed path is not necessarily a missing trading week. Raw rows total 1,977,943. Exclude 19 EURUSD and seven GBPUSD invalid rows under the finite, positive, uncrossed and OHLC checks. There were no identical duplicates. A conflicting timestamp or price precision finer than one tick fails the run.

The study spans 1 November 2023 through 19 November 2026 inclusive. Of 797 weekdays, 114 have no 06:00–16:00 UTC data for either pair. 681 days per pair have at least 588 of 600 minutes in this window. Regular holidays are included in the weekday count. All 105 commentary windows have sufficient minute coverage for the alignment test. Missing dates do not become flat-return observations. No full-day completeness filter looks ahead before entering.

## Two separate tests

**Selection.** Match by date, pair and side within ±30 minutes of the selected UTC commentary, requiring at least 60 of the 61 minute bars on the claimed pair. For each ordered block, assign the earliest available qualifying execution and never reuse it. This maximizes count for fixed-width windows. It does not minimize time differences. The base model has 41 claims with some same-day entry in the same direction, of which only three match the tighter window. Same-day counts allow reuse. The timing test includes signals on either side of a post. Never interpret a timing match as identical execution.

**Negative control.** In each of 5,000 draws replace each block of same-day observations with a different date from that month having at least 98% coverage on both pairs between 06:00 and 16:00. Preserve pair, time, side and the block’s internal ordering. Sample independently across blocks with replacement. Matching is one-to-one within each block. This reference range is descriptive. It does not control for news, weekday, volatility or all cross-block dependence. Seed 843. [Control results](../reports/control.csv).

**Profitability.** Simulate every qualifying setup independently of the published times. Split at 1 January 2025. Early and later periods are chronological descriptions. The source ledger spans both and some lessons were published later. Neither period is a pristine forward test. Freeze the first configuration before the first simulation, keep all variants and mark subsequent research exploratory.

For uncertainty resample active Monday–Sunday weeks with replacement 5,000 times and divide sampled total R by sampled trade count in each draw. Report the 2.5th and 97.5th percentiles. Seed 417. This preserves within-week clustering. Dependence across weeks, missing periods, research selection and multiple testing are outside these intervals. Profit factor divides positive net R by the magnitude of negative net R.

## Findings

| Base period | Trades | Net R per trade | Positive after costs | Net profit factor |
|---|---:|---:|---:|---:|
| Through 2024 | 442 | −0.133 | 19.2% | 0.806 |
| 2025 onward | 567 | −0.208 | 18.2% | 0.716 |

The base rule identified 5,030 first-run events. 2,165 were outside the sessions, 789 never reclaimed in time and 622 lacked a confirming shift. See the [complete decision counts](../reports/rejections.csv). Of 1,009 fills, 176 reached the partial and 34 the final target. Three exits used the gap assumption and one bar had an ambiguous stop/target order. The summed net drawdown was 181.41R. That magnitude rules out interpreting the fixed-unit path as a solvent account risking a constant 1% of starting money.

The unconfirmed variant averaged −0.339R. Restricting to unswept peers averaged −0.172R. Later protection averaged −0.145R. Higher costs averaged −0.319R. Changing management also changes opportunity availability under one-position limits. No model reached positive mean net R. The four later experiments also lost money. The base and second-run frequencies far exceed the 105 selected claims. The decisions behind non-trades are a major missing input.

## What would change this conclusion

Collect the unflattened source ledger, original post IDs and edits, broker timestamps with timezone, and sessions where the trader considered a setup but skipped it. Code the supply or demand zone and invalidation using only visible candles before seeing the outcome. Have another reviewer label the same masked sample and measure agreement. Freeze any new rules and costs in a separate commit before collecting unseen dates. Evaluate timing against the matched-date control, then net expectancy and drawdown on every eligible opportunity. Preserve failed models.
