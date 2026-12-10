import { mkdir, readFile, writeFile } from "node:fs/promises";

const pool = "0x87870bca3f3fd6335c3f4ce8392d69350b4fa4e2";
const topic = "0xe413a321e8681d831f4dbccbca790d2952b56f977908e45be37335533e005286";
const explorer = "https://api.routescan.io/v2/network/mainnet/evm/1/etherscan/api";
const fromBlock = 20258074;
const toBlock = 20465806;
const data = new URL("./data/", import.meta.url);
const hour = 3600;
const wait = ms => new Promise(resolve => setTimeout(resolve, ms));

async function get(url) {
  for (let attempt = 0; ; attempt++) {
    try {
      const response = await fetch(url, { signal: AbortSignal.timeout(25000) });
      if (!response.ok) throw new Error("HTTP " + response.status);
      return await response.json();
    } catch (error) {
      if (attempt === 3) throw error;
      await wait(1000 * (attempt + 1));
    }
  }
}

async function logsFor(from, to) {
  const params = new URLSearchParams({
    module: "logs", action: "getLogs", fromBlock: from, toBlock: to,
    address: pool, topic0: topic, page: 1, offset: 1000,
  });
  const payload = await get(explorer + "?" + params);
  if (!Array.isArray(payload.result)) throw new Error(JSON.stringify(payload).slice(0, 300));
  if (payload.status !== "1" && payload.result.length !== 0) throw new Error(payload.message);
  if (payload.result.length < 1000) return payload.result;
  if (from === to) throw new Error("One block filled the API limit: " + from);
  const middle = Math.floor((from + to) / 2);
  return [...await logsFor(from, middle), ...await logsFor(middle + 1, to)];
}

await mkdir(data, { recursive: true });
const eventsFile = new URL("events.json", data);
let rows = [];
if (process.argv.includes("--prices-only")) {
  rows = JSON.parse(await readFile(eventsFile, "utf8"));
} else {
  for (let start = fromBlock; start <= toBlock; start += 14000) {
    rows.push(...await logsFor(start, Math.min(start + 13999, toBlock)));
    if (rows.length) console.log(start, "logs so far:", rows.length);
  }
  await writeFile(eventsFile, JSON.stringify(rows));
}
const contracts = [...new Set(rows.flatMap(row => row.topics.slice(1, 3).map(t => "ethereum:0x" + t.slice(-40))))].sort();
const firstHour = Math.floor(Math.min(...rows.map(row => Number(row.timeStamp))) / hour) * hour;
const lastHour = Math.floor(Math.max(...rows.map(row => Number(row.timeStamp))) / hour) * hour;
const pricePages = [];
for (let start = firstHour; start <= lastHour; start += hour * 120) {
  const span = Math.min(120, (lastHour - start) / hour + 1);
  for (let i = 0; i < contracts.length; i += 4) {
    const selection = contracts.slice(i, i + 4).join(",");
    const url = "https://coins.llama.fi/chart/" + selection + "?start=" + start
      + "&span=" + span + "&period=1h&searchWidth=1h";
    pricePages.push({ start, span, url, ...await get(url) });
  }
}
await writeFile(new URL("price-pages.json", data), JSON.stringify(pricePages));
console.log(rows.length, "logs;", contracts.length, "assets;", pricePages.length, "price responses");
