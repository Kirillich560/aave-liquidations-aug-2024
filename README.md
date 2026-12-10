# Aave liquidations, day by day

**Aave V3 Ethereum Core / Post-event risk review**  
Decision frame: 6 August 2024 · Independent reconstruction from public data · Kirill Sevastyanov

> **Decision:** Where should the risk team start its review of the August 5 liquidation wave?

On 5 August, liquidators repaid **$223.2M** of debt on Aave V3 Ethereum Core, ten times the **$22.3M** repaid over the previous 28 days combined. Pressure was already building. About **85%** of the prior four weeks’ volume came in their final three days.

![Daily debt repaid on Aave V3 Ethereum Core, 8 July to 5 August 2024. August 5 reached $223.2M, against $22.3M across the previous 28 days combined.](assets/cover.png)

[Open the interactive chart](https://kirillich560.github.io/aave-liquidations-aug-2024/chart.html) · [Hourly SQL](analysis.sql) · [Results and daily series](data/summary.json) · [Transaction checks](data/spot-checks.json)  
Select any day. The August 5 drilldown shows the largest transactions by hour, ranked by debt repaid or collateral seized. [Download the chart for offline use](chart.html).

## What changed on August 5

| Same pool, USD estimates | Jul 8–Aug 4 combined | Aug 5 |
|---|---:|---:|
| Debt repaid | $22.3M | **$223.2M** |
| Collateral seized | $23.9M | **$248.2M** |
| Liquidation events | 413 | **1,830** |

August 4 led the preceding four weeks at $14.1M. August 5 was nearly **16×** that day.

**Start the transaction review at 01:00 UTC.** By 01:59, liquidators had repaid $134.2M, about 60% of the day’s debt on 29% of its liquidation events. Average debt repaid per event was roughly $253K, versus $68K over the rest of the day. The hours starting at 01:00, 02:00, and 06:00 UTC accounted for 91.0% of repaid debt. The three largest borrower addresses accounted for 21.6%. That split makes timing the better first cut. For asset exposure, start with WETH collateral against USDC and USDT debt. The two pairs represented 42.1% of the day’s repaid debt.

## What I would pull next

For those hours and asset pairs, pull the pre-event distribution of borrower health factors and the oracle price updates that moved positions across the liquidation threshold. Use the outstanding debt by pair as the denominator to see whether WETH was hit disproportionately or simply made up a large share of the book. Then check time from eligibility to execution, residual debt, and collateral exit liquidity before proposing a parameter change. The event logs here capture completed liquidations. They leave the starting exposure and positions that never liquidated outside the sample.

## Scope and reconciliation

- **Market and window.** One contract, the [Aave V3 Ethereum Core Pool](https://github.com/aave-dao/aave-address-book). UTC event window: 8 July–5 August 2024 inclusive. The four-week baseline includes days and hours with zero events.
- **Event grain and pricing.** One `LiquidationCall` per transaction hash and log index. Debt repayment and collateral seizure are valued separately at the closest [DefiLlama](https://api-docs.defillama.com/) observation within one hour of the UTC hour boundary. Both sides have prices for all 1,830 events on August 5. USD figures are estimates from that price series.
- **Checks.** Four logs match their Ethereum transaction receipts. Their Etherscan pages show the event and signature. SQLite independently reproduces the Python hourly totals and counts.
- **External benchmark.** [Chaos Labs](https://governance.aave.com/t/chaos-labs-risk-report-insights-from-recent-market-events-06-08-24/18554) reported $276.71M in seized collateral across the markets it covered, using a 19:00 UTC data cut. This single-pool reconstruction puts seized collateral at $248.17M from 00:00 up to 19:00 UTC. A full reconciliation would need the same market list, start time, and pricing rules. Moving the start by four hours would remove about $189.0M in repaid debt from my sample. The time boundary is material.

## Reproduce

Run `python build.py` with Python 3.11+. The included event and price snapshots regenerate the summary and interactive brief. Use `node fetch.mjs` to refresh the source snapshots and `node verify.mjs` to repeat the receipt checks with Node.js 20+. The [DuneSQL extract](events.sql) provides an alternative query for the event logs. The local build runs on SQLite with no Dune account. `python cover.py` rebuilds the cover with Pillow.
