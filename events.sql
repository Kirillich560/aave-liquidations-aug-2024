-- Reproduce the event source in Dune. The published USD valuation uses
-- the saved DefiLlama price snapshot in Python, so it has one price definition.
SELECT concat('0x', lower(to_hex(tx_hash))) AS transactionHash,
       "index" AS log_index,
       block_number,
       block_time AS timestamp_utc,
       concat('0x', lower(to_hex(varbinary_substring(topic1, 13, 20)))) AS collateral_token,
       concat('0x', lower(to_hex(varbinary_substring(topic2, 13, 20)))) AS debt_token,
       concat('0x', lower(to_hex(varbinary_substring(topic3, 13, 20)))) AS borrower,
       CAST(varbinary_to_uint256(varbinary_substring(data, 1, 32)) AS varchar) AS debt_raw,
       CAST(varbinary_to_uint256(varbinary_substring(data, 33, 32)) AS varchar) AS collateral_raw,
       concat('0x', lower(to_hex(varbinary_substring(data, 77, 20)))) AS liquidator,
       varbinary_to_uint256(varbinary_substring(data, 97, 32)) = 1 AS receive_a_token
FROM ethereum.logs
WHERE contract_address = 0x87870bca3f3fd6335c3f4ce8392d69350b4fa4e2
  AND topic0 = 0xe413a321e8681d831f4dbccbca790d2952b56f977908e45be37335533e005286
  AND block_date >= DATE '2024-07-08' AND block_date < DATE '2024-08-06'
ORDER BY block_number, log_index
