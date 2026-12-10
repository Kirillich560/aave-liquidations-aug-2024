# Aave V3 liquidations on 5 August 2024

How much of the liquidation wave hit within a single hour?

**60% of the day’s debt was repaid between 01:00 and 02:00 UTC.** Liquidators repaid $134.2M in that hour, out of $223.2M for the day. The previous 28 days added up to $22.3M on the same pool.

Independent retrospective by Kirill Sevastyanov. On-chain window: 8 July–5 August 2024 (UTC). Published 10 December 2026.

![Daily debt repaid on Aave V3 Ethereum Core. August 4 reached $14.1M, followed by $223.2M on August 5.](assets/daily-debt.png)

[Open the interactive chart](https://kirillich560.github.io/aave-liquidations-aug-2024/chart.html) · [Hourly SQL](analysis.sql) · [Underlying figures](data/summary.json) · [Four receipt checks](data/spot-checks.json)

## The four days before and during the spike

The last three days of the reference window, 2–4 August, accounted for 85% of its repaid debt. August 4 alone reached $14.1M. The next day’s total was nearly 16 times as high.

| Aave V3 Ethereum Core | 8 July–4 August | 5 August |
|---|---:|---:|
| Debt repaid | $22.3M | $223.2M |
| Collateral seized | $24.0M | $248.6M |
| Liquidation events | 413 | 1,830 |

I’d start the incident review at 01:00 UTC. The average event in that hour repaid about $253K, versus $68K across the rest of the day.

The hours starting at 01:00, 02:00 and 06:00 UTC accounted for 91% of the day’s repaid debt. The three largest borrower addresses accounted for 22%. WETH collateral against USDC or USDT debt made up 42%. I’d pull the oracle updates and borrower health factors for those hours first, then compare the affected positions with the full book before changing liquidation parameters.

## Counting and pricing

- One row per `LiquidationCall` log, keyed by transaction hash and log index. A transaction can contain several liquidation events. The sample covers one pool contract and includes empty days and hours. [Aave address book](https://github.com/aave-dao/aave-address-book)
- I valued debt and collateral separately with the last historical price timestamped at or before each event, up to two hours old. Both sides have prices for all 2,243 events. USD amounts are estimates. [DefiLlama price API](https://api-docs.defillama.com/)
- I matched four logs to Ethereum receipts, linked their Etherscan pages, and recomputed hourly counts and USD totals in SQLite. [Receipt checks](data/spot-checks.json)

Chaos Labs reported **$276.71M in collateral seized** across the markets it covered. This study puts the Ethereum Core pool at **$248.56M** from 00:00 up to 19:00 UTC, the report’s data cutoff. A reconciliation needs a common pool list, start time and price series. The start matters here. Moving it to 04:00 UTC would exclude $189.0M in repaid debt. [Chaos Labs report, 6 August 2024](https://governance.aave.com/t/chaos-labs-risk-report-insights-from-recent-market-events-06-08-24/18554)

The logs show executed liquidations. A pair’s share of repaid debt measures its contribution to the wave. To measure liquidation rates by pair, I’d need pre-event debt balances and a rule for allocating debt across positions with multiple collateral assets.

## Reproduce

1. Run `python build.py` with Python 3.11+. The included event and price snapshots regenerate the summary and interactive HTML. The build compares Python and SQLite results.
2. Install Pillow and run `python cover.py` to recreate the README figure. Open `chart.html` in a browser to explore the results offline.
3. Use Node.js 20+ and run `node fetch.mjs` to refresh the source snapshots and `node verify.mjs` to repeat the receipt checks. [DuneSQL extract](events.sql)
