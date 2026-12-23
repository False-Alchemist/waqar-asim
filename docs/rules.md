# From observations to executable rules

The PDF describes a trap, a trading window, lower-timeframe confirmation, risk at invalidation, then protection and targets. That sequence leaves room for judgment. Numeric thresholds and session boundaries below are research assumptions unless specifically attributed. No claim label enters the signal generator.

## Base model

1. Use M1 bid candles in UTC. Define the Asian range from 00:00 to 06:00, the morning range from 06:00 to 11:00, and the previous Monday–Friday date from 00:00 to 20:00. Endpoints are excluded. The previous weekday proxy omits rollover. Require at least 98% minute coverage per reference.
2. After the range closes, monitor the first run of at least one tick beyond its high for a short or below its low for a long. For the previous weekday start at midnight. An early run consumes the level even outside the window. Missing references and untouched levels create no event row.
3. Require the run and first possible entry inside the same session. London uses 07:30–12:00 Europe/London and New York uses 07:30–11:00 America/New_York. Local time handles daylight saving. The first listed session wins during overlap. Require 98% coverage since monitoring began and continuous history for the pivot.
4. For shorts require a bid close below the reference within five minutes of the run. For longs require a close above. Within ten minutes of the run, including its own close, take the first qualifying close back on the correct side. It must break the extreme of the prior three M1 candles in the intended direction or form a closed five-minute body engulfing the preceding opposite body. The M1 test takes priority. Unfinished M5 candles never count.
5. Record divergence when the other pair has yet to sweep its corresponding range by the confirming close. Insufficient peer data is unknown. This early definition differs from the paired-pivot lesson. Only the divergence-only variant makes it mandatory.
6. Enter at the next executable minute open with the filters below. A wide spread, invalid risk or busy portfolio rejects that signal. The first signal exhausts the opportunity.

The four variants require divergence, remove the confirmation test after reclaim, delay protection to 3R, or raise execution costs. See [rules.json](../rules.json).

## Exploratory models

After the first results, video review suggested two distinct mechanisms. The [trap lesson at 16:25](https://www.youtube.com/watch?v=47r8zX2Tk2I&t=985s) shows a reaction failing. The [pair comparison at 10:09](https://www.youtube.com/watch?v=yQvXwQfYZho&t=609s) describes buying the pair holding a low while the other trades lower. These models use [followup.json](../followup.json) over the base settings. The short is the mirror of the long.

**Shared setup.** Mark a new low below the lowest bid low of the previous 30 minutes. Require a close above the prior three highs no later than eight minutes afterward, without a deeper low before confirmation. A new low restarts consideration. First extremes are scanned between 04:00 and 16:30 UTC inclusive. Secondary action and entry must both be in the same London 07:00–10:30 or New York 09:30–11:00 local window. The initial reaction may precede that window.

- **Second run.** Within 35 minutes of the first low, wait for the first subsequent lower low after the initial shift. On this candle or within ten minutes require a close above the first low and above the previous three highs. Enter next open. For increased-cost sensitivity rerun this selection with the higher friction settings.
- **Held pair.** Each instrument must produce the shared setup with first lows within three minutes. Use the earliest confirmed peer reaction, then the earliest pivot in a tie. After both initial shifts, wait for the peer to break its low for the first time. The traded pair must hold strictly above its own low after its initial shift through the next candle. On that next candle the peer must close back above its low and the traded pair must close higher than the previous close. Both candles must fall inside the 35-minute limit. Enter the holding pair next open. No second structure break is required.
- **London 3–5.** Limit second runs to London with 30–50 ticks of initial price risk and close at London noon. The [London lesson at 00:19](https://www.youtube.com/watch?v=vZ7gGHwBfB4&t=19s) motivates the stop range. This tests one component of a broader example. It does not require a particular Asian consolidation, Frankfurt sequence, higher-timeframe trend, imbalance or supply zone.

Each paired test uses only completed bars through the decision. Multiple historical pivots can qualify. Signals are sorted by entry minute and then pair alphabetically. Base ties use reference then side. Follow-up ties prefer the latest first extreme then side. No overlapping positions across instruments, no new position on an exit bar, and at most two fills per pair per UTC date.

## Execution and accounting

- One tick is 0.00001. Ten ticks equal one pip for both pairs. Use the quoted ask open to buy and bid open to sell. Subtract one tick of advantage on market entry. Skip spreads over 15 ticks and initial price risk outside 20–160 ticks unless overridden.
- Long invalidation is three ticks below the lowest bid low. Short invalidation is three ticks above the highest ask high. Use the range from the first relevant sweep through confirmation, inclusive. Risk is the distance from slipped fill to initial stop. The nominal 1% risk is context for sizing. The research ledger measures returns in R without compounding.
- Check longs against bid and shorts against ask, including the entry minute. A stop has priority when both an active stop and a target are in the same minute. Use the worse of stop and opening quote, then subtract one tick of slippage. Profit limits fill at the target without improvement. On touching 3R, close half. Close the balance at 10R. Both can fill on the same bar if the active stop survived.
- For longs the protection pivot is the highest bid high of the 15 minutes before the sweep. For shorts use the lowest ask low. Follow-up models use the interval from the initial extreme to just before the second run instead. Move the stop to the fill from the **next minute** after price clears both pivot and 1R, or after the first partial, whichever comes first. Slippage and commission make a scratch slightly negative. The published examples vary substantially here.
- Close at 20:00 UTC at the executable open with adverse slippage unless overridden. If an open position encounters a missing minute, charge the current stop plus slippage and flag the assumption. Unobserved gap risk can be worse. Deduct seven ticks divided by risk once per full original position for round-trip commission. Higher costs use three ticks of slippage and ten of commission.
- Net R equals the sum of closed fractions times signed price change divided by initial price risk, less commission in R. Net positive fraction includes scratches in the denominator. Drawdown is peak-to-trough cumulative net R including an initial zero and closed positions only.

## What remains discretionary

Selecting higher-timeframe supply and demand, classifying inducement size, choosing which session controls direction, distinguishing continuation from reversal, selecting a market versus stop or limit entry, trading into a trap, news, optional hedges, order splitting and discretionary risk reductions remain unresolved. Some published trades last overnight. The simulator flattens daily. The creator’s optional 10% trend runner is excluded. These choices materially affect timing and returns.
