-- Input: events(time_utc, tx_hash, log_index, debt_cents, collateral_cents).
-- NULL means the event has no reliable USD price for that side.
WITH RECURSIVE hours(hour_utc) AS (
    VALUES (0)
    UNION ALL SELECT hour_utc + 1 FROM hours WHERE hour_utc < 23
), focus_events AS (
    SELECT CAST(strftime('%H', time_utc, 'unixepoch') AS integer) AS hour_utc,
           debt_cents, collateral_cents
    FROM events
    WHERE time_utc >= unixepoch('2024-08-05')
      AND time_utc < unixepoch('2024-08-06')
), hourly AS (
    SELECT hour_utc, count(*) AS events,
           count(debt_cents) AS debt_priced, count(collateral_cents) AS collateral_priced,
           sum(debt_cents) AS debt_cents, sum(collateral_cents) AS collateral_cents
    FROM focus_events GROUP BY hour_utc
)
SELECT h.hour_utc,
       coalesce(x.events, 0) AS events,
       coalesce(x.debt_priced, 0) AS debt_priced,
       coalesce(x.collateral_priced, 0) AS collateral_priced,
       coalesce(x.debt_cents, 0) AS debt_cents,
       coalesce(x.collateral_cents, 0) AS collateral_cents
FROM hours h LEFT JOIN hourly x USING (hour_utc)
ORDER BY h.hour_utc;
