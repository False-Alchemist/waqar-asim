# Popular FX Traders

Mechanical tests of discretionary forex lessons. Each study separates what the trader showed, the rules used to simulate it, and the results after costs.

| Trader | Study | Latest result |
|---|---|---|
| [FXAlexG · Alex Gonzalez](alex/README.md) | [Set and Forget](alex/PROTOCOL.md) across four pairs | 257 final-period trades, −50.17R. All seven comparisons also lost money. |
| [Waqar Asim](docs/replication.md) | [105 proof calls](reports/phase3/case_audit.csv) and a six-rule intraday model | 9 of 52 later calls inside the timing window, −22.96R after the proof. |

For the Alex research, use `make alex-report` or [test your own minute data](alex/README.md#run-it). Historical simulations are not evidence of any trader’s account results.

## Waqar Asim trading study

**v1.2 · Frozen six-rule model.** [Read the results and exact rules](docs/replication.md). Nine of 52 later calls matched the timing window and zero matched within five minutes. From November 18 through December 23, 2026 the system simulated 101 entries and lost 22.96R after costs including the final mark. The model entered too frequently. The evaluation is retrospective because prior work inspected every row.

[105 comparisons](reports/phase3/case_audit.csv) · [Five more videos](phase3/video_notes.csv) · [Post-proof fills](reports/phase3/curve.csv) · [Code](phase3/model.py). Run `make phase3` with the pinned dependencies to reproduce this study.

**v1.1 · Evidence and selection.** [Read the decision study](docs/selection.md). The private edition now includes 47 timestamped YouTube screenshots from ten excerpts across five videos. The [frame index](data/observations.csv) and [all 105 case notes](data/rationales.csv) separate what is visible, what the trader explains and what remains unknown. Two video episodes link to rows 22–24. These examples show why the first order, an add and the public post need separate clocks.

[33 alternative decisions and constraints](data/alternatives.csv) include a documented wait, a rejected order type and a withheld signal. The [84 earlier examples](reports/earlier.csv) without a nearby ledger entry have unknown decisions. They are prompts for blind chart review. The study has no reliable population of personal skips.

### Build the selection study without running a backtest

Use Python 3.12 with the dependencies in `requirements.txt`. On a fresh checkout, prepare the pinned personal-use quotes and chart windows first. A local copy of the original document and media is optional.

```bash
python -m pip install -r requirements.txt
python fetch.py
python windows.py
make study
make test
```

For a local archive with the existing windows and quotes, begin with `make study`. See [media import](docs/sources.md) for the private PDF and YouTube screenshots. Open `private/study.html` in a browser. The built copy supports frame zoom, chart review, note export and offline reading.

### Prior performance research · unchanged in this release

**Research result · reject the current mechanical models for live use.** All nine experiments lost money after modeled costs. None of the four timing comparisons separated the simulated entries from a simple date randomization. That finding applies to the rules here. The trader’s discretionary performance remains unverified.

The study asks two separate questions. Can a mechanical rule select the same situations? Would taking **all** such entries have earned a positive return?

| Model | Trades | Net R per trade | 95% weekly bootstrap interval | Calls near an entry | Other-date range |
|---|---:|---:|---:|---:|---:|
| First failed sweep | 1,009 | −0.175 | −0.273 to −0.076 | 3 / 105 | 1–8 |
| Second sweep after a false reaction | 2,240 | −0.256 | −0.326 to −0.183 | 11 / 105 | 3–13 |
| Buy the pair holding its low or sell its mirror | 668 | −0.262 | −0.371 to −0.148 | 2 / 105 | 0–6 |
| London second sweep with 3–5 pip risk | 1,176 | −0.297 | −0.388 to −0.201 | 2 / 105 | 0–7 |

R is initial price risk. A stopped trade can lose more than 1R after costs and gaps. The first model lost 40.12R before commission, including spreads and slippage, and 176.75R after commission. These are sums of risk units. No account balance or survival assumption is implied. [First experiments](reports/summary.csv) · [Follow-up experiments](reports/followup.csv) · [Timing control](reports/control.csv)

## One revealing example

On 9 September 2026 the PDF describes watching EURUSD at 13:42 UTC, entering short at 14:21, protecting at 15:05 and taking half at 15:10. It reports the second target the next day. The second-sweep rule identified a setup at 14:04, entered at 14:11 and stopped at 14:14 for −1.26R net. It therefore **counts as a timing match despite being out before the reported entry**. A subsequent candidate was blocked by the daily cap. Compare [row 80](data/claims.csv), [the decision timeline](data/decisions.csv), [the event comparison](reports/alignment_second_run.csv) and [the fills](reports/trades_second_run.csv).

## Reproduce the earlier backtests

Use Python 3.12 on Linux with system time zone data. Run in this directory.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
make test
make reproduce
make study
```

The tests use committed research outputs and synthetic examples. Two additional checks run when local research files exist. Reproduction downloads 280 pinned weekly files from FXCM for personal research, verifies every SHA-256, replays both pairs, runs timing controls and tests, and saves local chart windows. The full run can take several minutes. Changed or missing files stop the run. To compare outputs use `git diff -- reports`. Keep a separate branch for a new data inventory or rule change.

`make study` builds `private/study.html` and `private/study.sqlite`. To include the edition used here, run `make study PDF="/path/to/waqar asim proof.pdf"`. Local media is optional. [Source inventory and image instructions](docs/sources.md) explain the coverage and missing links. The HTML template in this repository needs the build step.

## Read the evidence

- [Mechanical rules](docs/rules.md) define information available at each decision, specific assumptions and execution order.
- [Evidence ledger](docs/sources.md) distinguishes PDF rows, commentary times, video time codes, X publication times and market bars.
- [Study design and results](docs/evaluation.md) describe gaps, sensitivities and what would justify another test.
- [Query examples](docs/database.md) cover the local SQLite tables, price units and chart replay.
- [YouTube observations](data/lessons.csv) include 33 time-coded notes across six lessons. [X observations](data/frames.csv) index 12 frames from five clips in three posts.

The supplied trade record has 105 entries on 71 dates. The transcription reconciles to 44 positive, 32 negative and 29 flat results, adding to **+103.45 percentage points**. These are selected public claims with different risks, occasional inferred outcomes and incomplete source links. There is no independently verified account return here. The simulations never use those returns to select or manage a trade.

The public repository contains the source code, parameters, factual annotations, links, data hashes and derived results. Original documents, frames, covers, replay windows, quotes, private journals and the built database stay local. No orders are sent.
