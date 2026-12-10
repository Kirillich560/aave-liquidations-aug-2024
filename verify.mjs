import { readFile, writeFile } from "node:fs/promises";

const root = new URL("./data/", import.meta.url);
const read = async file => JSON.parse(await readFile(new URL(file, root), "utf8"));
const logs = await read("events.json");
const summary = await read("summary.json");
const samples = [1, 2, 6, 12].map(h => summary.hours[h].top[0]).filter(Boolean);
const checks = [];
for (const sample of samples) {
  const expected = logs.find(row => row.transactionHash === sample.tx && Number(row.logIndex) === sample.log);
  const url = "https://eth.drpc.org";
  const response = await fetch(url, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "eth_getTransactionReceipt", params: [sample.tx] }),
    signal: AbortSignal.timeout(15000),
  });
  const payload = await response.json();
  const found = payload.result?.logs.find(row => Number(row.logIndex) === sample.log);
  if (!found || found.data !== expected.data || found.address !== expected.address ||
      found.blockNumber !== expected.blockNumber || found.topics.join() !== expected.topics.join()) {
    throw new Error("Receipt does not match the saved log: " + sample.tx);
  }
  const explorer = "https://etherscan.io/tx/" + sample.tx + "#eventlog";
  let htmlStatus;
  try {
    const page = await fetch(explorer, { signal: AbortSignal.timeout(8500) });
    const content = page.ok ? await page.text() : "";
    htmlStatus = page.ok && content.includes("LiquidationCall") && content.toLowerCase().includes(expected.topics[0])
      ? "event signature and topic on page" : "not confirmed (" + page.status + ")";
  } catch {
    htmlStatus = "network error";
  }
  checks.push({ tx: sample.tx, log_index: sample.log, explorer, rpc_receipt: "matched", etherscan: htmlStatus });
  console.log(sample.tx, sample.log, "RPC matched;", "Etherscan:", htmlStatus);
}
await writeFile(new URL("spot-checks.json", root), JSON.stringify(checks, null, 2) + "\n");
