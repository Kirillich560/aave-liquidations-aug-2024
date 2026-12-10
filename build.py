"""Reproduce the hourly Aave liquidation analysis and standalone HTML."""

import json
import re
import sqlite3
from bisect import bisect_right
from collections import defaultdict
from contextlib import closing
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent
POOL = "0x87870bca3f3fd6335c3f4ce8392d69350b4fa4e2"
TOPIC = "0xe413a321e8681d831f4dbccbca790d2952b56f977908e45be37335533e005286"
WETH = "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"
BASELINE = int(datetime(2024, 7, 8, tzinfo=timezone.utc).timestamp())
FOCUS = int(datetime(2024, 8, 5, tzinfo=timezone.utc).timestamp())
END = FOCUS + 86400


def load(name):
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"), parse_float=Decimal)


def price_index(pages):
    metadata, prices = {}, defaultdict(dict)
    for page in pages:
        for key, coin in page["coins"].items():
            token = key.split(":")[1].lower()
            if "decimals" in coin:
                token_meta = (coin["symbol"], coin["decimals"])
                if token in metadata and metadata[token] != token_meta:
                    raise ValueError(f"Inconsistent token metadata for {token}")
                metadata[token] = token_meta
            for point in coin["prices"]:
                if point["price"] > 0:
                    prices[token][point["timestamp"]] = Decimal(point["price"])
    order = {token: sorted(observations) for token, observations in prices.items()}
    return metadata, prices, order


def usd_at_event(token, raw, stamp, metadata, prices, order):
    observed_at = order.get(token, ())
    index = bisect_right(observed_at, stamp) - 1
    if token not in metadata or index < 0:
        return None
    last = observed_at[index]
    if stamp - last > 7200:
        return None
    return (Decimal(raw).scaleb(-metadata[token][1]) * prices[token][last]).quantize(Decimal("0.01"))


def decode(logs, metadata, prices, order):
    seen = set()
    result = []
    for log in logs:
        tx, index = log["transactionHash"].lower(), int(log["logIndex"], 16)
        stamp = int(log["timeStamp"], 16)
        identifier = (tx, index)
        if identifier in seen or not re.fullmatch(r"0x[0-9a-f]{64}", tx):
            raise ValueError(f"Duplicate or invalid log key: {identifier}")
        if not BASELINE <= stamp < END or not 20258074 <= int(log["blockNumber"], 16) <= 20465806:
            raise ValueError(f"Unexpected time or block for {identifier}")
        topics, raw = log["topics"], log["data"][2:]
        if log["address"].lower() != POOL or len(topics) != 4 or topics[0].lower() != TOPIC or len(raw) != 256:
            raise ValueError(f"Unexpected event structure: {identifier}")
        seen.add(identifier)
        collateral, debt, borrower = ("0x" + part[-40:].lower() for part in topics[1:])
        debt_raw, collateral_raw = int(raw[:64], 16), int(raw[64:128], 16)
        result.append({
            "time": stamp, "tx": tx, "log": index, "borrower": borrower,
            "collateral": collateral, "debt": debt,
            "debt_raw": str(debt_raw), "collateral_raw": str(collateral_raw),
            "debt_usd": usd_at_event(debt, debt_raw, stamp, metadata, prices, order),
            "collateral_usd": usd_at_event(collateral, collateral_raw, stamp, metadata, prices, order),
        })
    return sorted(result, key=lambda r: (r["time"], r["log"]))


def usd_sum(rows, key):
    return sum((row[key] for row in rows if row[key] is not None), Decimal(0))


def totals(rows):
    return {
        "events": len(rows),
        "borrowers": len({r["borrower"] for r in rows}),
        **{side + "_usd": usd_sum(rows, side + "_usd") for side in ("debt", "collateral")},
        **{side + "_priced": sum(r[side + "_usd"] is not None for r in rows)
           for side in ("debt", "collateral")},
    }


def breakdown(rows, key):
    groups = defaultdict(list)
    for row in rows:
        groups[key(row)].append(row)
    values = [{"group": label, **totals(group)} for label, group in groups.items()]
    return sorted(values, key=lambda r: (-r["debt_usd"], r["group"]))


def report_for(rows, metadata):
    before, focus = [r for r in rows if r["time"] < FOCUS], [r for r in rows if r["time"] >= FOCUS]
    symbol = lambda address: metadata.get(address, (address, 0))[0]
    by_hour = []
    for h in range(24):
        baseline_hours = [[r for r in before if r["time"] // 3600 == BASELINE // 3600 + day * 24 + h]
                          for day in range(28)]
        hour_rows = [r for r in focus if r["time"] // 3600 == FOCUS // 3600 + h]
        top = {}
        for side in ("debt", "collateral"):
            largest = sorted(hour_rows, key=lambda r: -(r[side + "_usd"] or Decimal(0)))[:5]
            top[side] = [{**r, "pair": symbol(r["collateral"]) + " / " + symbol(r["debt"])}
                         for r in largest]
        by_hour.append({
            "hour": h, **totals(hour_rows),
            "reference_usd": median(usd_sum(slice_, "debt_usd") for slice_ in baseline_hours),
            "reference_collateral_usd": median(usd_sum(slice_, "collateral_usd") for slice_ in baseline_hours),
            "top": top["debt"], "top_collateral": top["collateral"],
        })
    pair = lambda r: r["collateral"] + " / " + r["debt"]
    pairs = breakdown(focus, pair)
    for row in pairs:
        row["label"] = " / ".join(symbol(token) for token in row["group"].split(" / "))
    borrowers = breakdown(focus, lambda r: r["borrower"])
    start_date = datetime.fromtimestamp(BASELINE, tz=timezone.utc).date()
    by_day = defaultdict(list)
    for row in rows:
        by_day[(row["time"] - BASELINE) // 86400].append(row)
    days = [
        {"date": (start_date + timedelta(days=day)).isoformat(), **totals(by_day[day])}
        for day in range(29)
    ]
    focus_totals = totals(focus)
    assert sum(h["events"] for h in by_hour) == len(focus)
    assert focus_totals["debt_usd"] == sum(h["debt_usd"] for h in by_hour)
    assert focus_totals["debt_usd"] == sum(h["debt_usd"] for h in pairs)
    assert sum(day["debt_usd"] for day in days[:-1]) == usd_sum(before, "debt_usd")
    assert days[-1]["debt_usd"] == focus_totals["debt_usd"]
    return {
        "focus": focus_totals,
        "before": totals(before),
        "before_daily_median_debt_usd": median(day["debt_usd"] for day in days[:-1]),
        "through_19_utc": totals([r for r in focus if r["time"] < FOCUS + 19 * 3600]),
        "first_four_hours": totals([r for r in focus if r["time"] < FOCUS + 4 * 3600]),
        "weth_collateral": totals([r for r in focus if r["collateral"] == WETH]),
        "days": days, "hours": by_hour, "pairs": pairs, "borrowers": borrowers[:12],
    }


def verify_sql(rows, report):
    def cents(value):
        return None if value is None else int(value * 100)

    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("""CREATE TABLE events (
            time_utc INTEGER, tx_hash TEXT, log_index INTEGER,
            debt_cents INTEGER, collateral_cents INTEGER, PRIMARY KEY (tx_hash, log_index)
        )""")
        db.executemany("INSERT INTO events VALUES (?, ?, ?, ?, ?)", (
            (r["time"], r["tx"], r["log"], cents(r["debt_usd"]), cents(r["collateral_usd"]))
            for r in rows
        ))
        sql_result = db.execute((ROOT / "analysis.sql").read_text(encoding="utf-8")).fetchall()
    expected = [
        (h["hour"], h["events"], h["debt_priced"], h["collateral_priced"],
         cents(h["debt_usd"]), cents(h["collateral_usd"])) for h in report["hours"]
    ]
    if sql_result != expected:
        raise ValueError("The hourly SQLite reconciliation does not match the Python report.")
    return sql_result


def write_report(result):
    text = json.dumps(result, default=float, ensure_ascii=False, indent=2)
    (ROOT / "data" / "summary.json").write_text(text + "\n", encoding="utf-8")
    template = (ROOT / "chart.template.html").read_text(encoding="utf-8")
    (ROOT / "chart.html").write_text(template.replace("/*DATA*/null", text.replace("<", "\\u003c")),
                                    encoding="utf-8")


if __name__ == "__main__":
    metadata, prices, order = price_index(load("price-pages.json"))
    events = decode(load("events.json"), metadata, prices, order)
    report = report_for(events, metadata)
    verify_sql(events, report)
    write_report(report)
    print(report["focus"])
    print("Baseline daily median, debt USD:", report["before_daily_median_debt_usd"])
    print("Peak hours:", [(h["hour"], h["debt_usd"]) for h in
                          sorted(report["hours"], key=lambda h: h["debt_usd"], reverse=True)[:3]])
