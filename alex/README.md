# FXAlexG • Set and Forget

**Decision — reject this version for trading.** The rules produce executable signals. The primary 15-minute model lost money in development, validation and the final period. Results measure this interpretation of Alex Gonzalez's teaching. They do not establish his personal performance.

[Rules](PROTOCOL.md) · [Source videos](sources.csv) · [Lesson observations](lessons.csv) · [Frame index](frames.csv) · [Trade ledger](results/fills.csv) · [Rejections](results/filters.csv) · [All statistics](results/performance.csv) · [Data gaps](results/gaps.csv)

## What happened

| Period | Trades | Win rate | Net R | R per trade | Max drawdown R |
|---|---:|---:|---:|---:|---:|
| 2020–23 development | 844 | 31.6% | −113.46 | −0.134 | 120.21 |
| 2024 validation | 144 | 32.6% | −19.57 | −0.136 | 23.72 |
| 2025–Dec 18, 2026 test | 257 | 29.6% | −50.17 | −0.195 | 65.81 |
| Full period | 1,245 | 31.3% | −183.21 | −0.147 | 201.27 |

One R is the initial risk to the stop, before costs. These are sums of risk units, not percent returns. Up to four trades overlap. The final period includes a USDCHF gap mark of −0.36R. Excluding that mark leaves −49.82R on 256 trades. The month bootstrap interval for average test R is −0.358 to +0.004. Profit factor was 0.74. Twice the modeled non-spread costs yielded −69.75R. The loss was already 30.60R using only observed bid and ask. A clean +2R/−1R system requires a 33.3% win rate before costs. The observed win rate fell short even of that threshold.

### Each variation in the same test dates

| Change | Trades | Net R | R per trade |
|---|---:|---:|---:|
| M30 trigger | 149 | −27.98 | −0.188 |
| Require all three timeframes | 80 | −14.41 | −0.180 |
| Add H4 EMA50 direction | 230 | −45.88 | −0.199 |
| Require room to the next daily turn | 34 | −16.38 | −0.482 |
| Remove the area requirement | 900 | −209.74 | −0.233 |
| New York close, exploratory | 234 | −31.51 | −0.135 |
| H4 rejection with M30 entry, exploratory | 58 | −14.89 | −0.257 |

Commit `8c9a291` locked the original six runs before scoring in `4b533c2`. The [two follow-ups](FOLLOW.md) were defined after those results in `58596a8`. [Follow-up results](results/follow.csv) and [fills](results/follow_fills.csv) stay separate. All are historical. The 2026 example and previously inspected markets preclude a blind prospective claim.

### Why most signals did not enter

Across 12,203 test-period M15 shifts, 7,623 failed direction or warm-up checks, 3,267 failed the zone condition and 564 lacked the pullback trigger. The remaining exclusions were session (327), stop distance (109), existing trade (46) and spread (10). Each candidate has one primary reason. These are model decisions. A personal skip would require a statement or contemporaneous observation from the trader.

Zones reduced the number of trades and the observed loss per trade. They did not create positive expectancy. The only positive test pair, EURUSD, earned +0.40R on 68 trades and lost 5.21R under stress. GBPJPY lost 19.08R, GBPUSD lost 8.74R and USDCHF lost 22.76R. No profitable pair or year was promoted after the test.

## A check against his actual chart

In the [June 15, 2023 USDCHF example](https://www.youtube.com/watch?v=HYCdwPCLc8U&t=792s) the OANDA chart marks a sell near 0.90111 and a tight stop near 0.90352. He [illustrates a wider stop](https://www.youtube.com/watch?v=HYCdwPCLc8U&t=819s) and [lists eight confluences](https://www.youtube.com/watch?v=HYCdwPCLc8U&t=850s). The 30-minute FXCM replay recorded the same date and direction. Its entry was 4.6 pips lower and its stop 0.9 pip lower than the tight example. It filled at 11:00 UTC and hit the fixed target for +1.96R net. The M15 version filled at 09:15 UTC for +1.93R. Neither establishes an exact fill match.

The model labeled the weekly trend bullish. His chart said bearish. The model admitted the trade with daily and H4 agreement. He used discretion about the pattern, stop and exit. A single selected lesson provides no reliable replication rate. [One reason to wait](https://www.youtube.com/watch?v=urX1iWvHc5g&t=458s) is a first touch without a lower high. The trader describes price breaking through the level.

## Run it

From the repository root, use Python 3.12 and `python -m pip install -r requirements.txt`. Run `make alex-report` to download the pinned personal-use FXCM archive, validate files, replay the systems and create the private report and database. The simpler `make alex` runs the frozen six. The archive contains 342 weekly files per pair with 9,496,382 valid minute bars in total. Download gaps include May 1 to August 9, 2026. See [coverage](results/coverage.csv). The code stops on changed hashes. Private video files are optional. With no clips, follow the timestamped links. For offline images, place the exact [source windows](sources.csv) under `private/alex/VIDEO_ID.mp4` or put the indexed JPEGs in `private/alex/frames` before publishing locally.

Run a new interval on personal M1 data with the following command.

```sh
python -m alex.custom GBPJPY path/to/minutes.csv.gz --minutes 30 --start 2025-01-01 --end 2026-01-01
```

Provide one or more raw FXCM CSVs for the same pair, with columns `DateTime,BidOpen,BidHigh,BidLow,BidClose,AskOpen,AskHigh,AskLow,AskClose`. Use UTC minute-open timestamps like `01/13/2025 09:00:00.000`. Include earlier bars for warm-up. The end is exclusive. Use 15 or 30 minutes. Output goes to `private/alex/custom/PAIR/MINUTES/` with the minute folder named M15 or M30. Run again to replace those local results. This command simulates orders and never connects to a broker.

The personal edition includes a standalone HTML explorer, price-level orders and decisions, a SQLite database and 29 timestamped chart frames. The database's `orders` table covers all eight runs. `decisions` records individual candidate reasons for M15, M30 and both exploratory runs. `filters` contains aggregated counts for the six original systems. `frames.image` is base64 JPEG. Private material stays out of GitHub.
