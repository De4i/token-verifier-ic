#!/usr/bin/env node
// Token Verifier demo runner for GenLayer Studio (studionet, chain 61999).
// Usage:
//   node scripts/demo.mjs balance
//   node scripts/demo.mjs deploy
//   node scripts/demo.mjs cases <contractAddress>
//   node scripts/demo.mjs read <contractAddress> <verificationId>
// Signing key: GENLAYER_KEY_FILE (default ~/.genlayer-portal/agent-wallet.json).
// Never printed. genlayer-js resolved from ~/workspace/genlayer-agent/node_modules.
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";

const require = createRequire(
  path.join(os.homedir(), "workspace/genlayer-agent/package.json")
);
const { createAccount, createClient, chains } = require("genlayer-js");

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(HERE, "..");
const CONTRACT_PATH = path.join(ROOT, "contracts", "token_verifier.py");
const TRANSCRIPT_DIR = path.join(ROOT, "transcripts");
fs.mkdirSync(TRANSCRIPT_DIR, { recursive: true });
const TRANSCRIPT_PATH = path.join(TRANSCRIPT_DIR, "run-log.jsonl");

function loadAccount() {
  const keyFile =
    process.env.GENLAYER_KEY_FILE ||
    path.join(os.homedir(), ".genlayer-portal", "agent-wallet.json");
  const data = JSON.parse(fs.readFileSync(keyFile, "utf8"));
  return createAccount(data.private_key);
}

const account = loadAccount();
const client = createClient({ chain: chains.studionet, account });

function log(record) {
  const line = JSON.stringify({ at: new Date().toISOString(), ...record });
  fs.appendFileSync(TRANSCRIPT_PATH, line + "\n");
  console.log(line);
}

async function writeWithFees(address, functionName, args) {
  const estimate = await client.estimateTransactionFeesForWrite({
    address,
    functionName,
    args,
    value: 0n,
  });
  const hash = await client.writeContract({
    address,
    functionName,
    args,
    value: 0n,
    fees: {
      distribution: estimate.distribution,
      feeValue: estimate.feeValue,
      messageAllocations: estimate.messageAllocations,
    },
  });
  const tx = await client.waitForTransactionReceipt({
    hash,
    waitUntil: "finalized",
    interval: 5000,
    retries: 120,
    fullTransaction: true,
  });
  return { hash, tx, feeValue: BigInt(estimate.feeValue).toString() };
}

function extractContractAddress(tx) {
  const candidates = [
    tx?.contractAddress,
    tx?.txDataDecoded?.contractAddress,
    tx?.data?.contractAddress,
    tx?.recipient,
    tx?.to,
  ];
  for (const c of candidates) {
    if (typeof c === "string" && /^0x[0-9a-fA-F]{40}$/.test(c)) return c;
  }
  const m = JSON.stringify(tx).match(
    /"contract_?[Aa]ddress"\s*:\s*"(0x[0-9a-fA-F]{40})"/
  );
  return m ? m[1] : null;
}

async function deploy() {
  const code = fs.readFileSync(CONTRACT_PATH, "utf8");
  const balanceBefore = await client.getBalance({ address: account.address });
  log({ step: "deploy_start", sender: account.address, balance_wei: balanceBefore.toString(), code_bytes: code.length });
  const schema = await client.getContractSchemaForCode(code);
  log({ step: "schema_ok", methods: Object.keys(schema?.methods || schema || {}) });
  let hash;
  try {
    const estimate = await client.estimateTransactionFees();
    hash = await client.deployContract({
      code,
      args: [],
      fees: {
        distribution: estimate.distribution,
        feeValue: estimate.feeValue,
        messageAllocations: estimate.messageAllocations,
      },
    });
    log({ step: "deploy_sent", tx_hash: hash, feeValue: BigInt(estimate.feeValue).toString() });
  } catch (e) {
    log({ step: "deploy_fee_path_failed", error: String(e?.message || e).slice(0, 300) });
    hash = await client.deployContract({ code, args: [] });
    log({ step: "deploy_sent_no_fees", tx_hash: hash });
  }
  const tx = await client.waitForTransactionReceipt({
    hash,
    waitUntil: "finalized",
    interval: 5000,
    retries: 120,
    fullTransaction: true,
  });
  const address = extractContractAddress(tx);
  const balanceAfter = await client.getBalance({ address: account.address });
  log({
    step: "deploy_finalized",
    tx_hash: hash,
    contract_address: address,
    balance_wei: balanceAfter.toString(),
    spent_wei: (balanceBefore - balanceAfter).toString(),
  });
  if (!address) {
    fs.writeFileSync(path.join(TRANSCRIPT_DIR, "deploy-receipt.json"), JSON.stringify(tx, null, 2));
    throw new Error("contract address not found in receipt; see transcripts/deploy-receipt.json");
  }
  const count = await client.readContract({ address, functionName: "verification_count", args: [] });
  log({ step: "deploy_verified", contract_address: address, verification_count: String(count) });
  return address;
}

const AGENT_WALLET = "0x0f11C1038Bbab0b8161c67133b72AeB14021E409";
const CASES = [
  {
    name: "verified_matching_page",
    token_symbol: "DEMO",
    launching_wallet: AGENT_WALLET,
    evidence_url: "https://de4i.github.io/token-verifier-ic/evidence/verified.html",
    expected: "verified",
  },
  {
    name: "mismatch_other_wallet_published",
    token_symbol: "DEMO",
    launching_wallet: AGENT_WALLET,
    evidence_url: "https://de4i.github.io/token-verifier-ic/evidence/mismatch.html",
    expected: "mismatch",
  },
  {
    name: "undetermined_unreachable_page",
    token_symbol: "DEMO",
    launching_wallet: AGENT_WALLET,
    evidence_url: "https://evidence.example.invalid/official-page",
    expected: "undetermined",
  },
];

// The verification ID must come from our own finalized request transaction,
// never from the global verification_count: another caller can open a request
// between our request finalizing and a count read, and count-1 would then
// resolve and report that caller's record instead of ours.
function extractReturnedId(tx) {
  const receipts = tx?.consensus_data?.leader_receipt;
  if (Array.isArray(receipts)) {
    for (const r of receipts) {
      const payload = r?.result?.payload;
      if (r?.result?.status === "return" && payload && payload.readable != null) {
        const id = Number(payload.readable);
        if (Number.isInteger(id) && id >= 0) return id;
      }
    }
  }
  return null;
}

async function runCases(address) {
  const results = [];
  for (const c of CASES) {
    const created = await writeWithFees(address, "request_verification", [
      c.token_symbol,
      c.launching_wallet,
      c.evidence_url,
    ]);
    const id = extractReturnedId(created.tx);
    if (id === null) {
      throw new Error(
        `request_verification return ID not found in finalized receipt ${created.hash}; refusing to guess from verification_count`
      );
    }
    // Bind check: the record at our returned ID must be the one we just opened.
    const opened = await client.readContract({ address, functionName: "get_verification", args: [id] });
    const rec = JSON.parse(JSON.stringify(opened));
    if (
      rec.token_symbol !== c.token_symbol ||
      String(rec.launching_wallet).toLowerCase() !== c.launching_wallet.toLowerCase() ||
      rec.evidence_url !== c.evidence_url ||
      String(rec.requester).toLowerCase() !== account.address.toLowerCase()
    ) {
      throw new Error(`record ${id} does not match our request inputs: ${JSON.stringify(rec)}`);
    }
    log({ step: "verification_requested", name: c.name, verification_id: id, id_source: "request_tx_return", tx_hash: created.hash });
    const resolved = await writeWithFees(address, "resolve_verification", [id]);
    const verdict = await client.readContract({ address, functionName: "get_verdict", args: [id] });
    const full = await client.readContract({ address, functionName: "get_verification", args: [id] });
    const entry = {
      name: c.name,
      verification_id: id,
      expected: c.expected,
      request_tx: created.hash,
      resolve_tx: resolved.hash,
      verdict: JSON.parse(JSON.stringify(verdict)),
      verification: JSON.parse(JSON.stringify(full)),
    };
    if (entry.verdict?.verdict !== c.expected || entry.verification?.status !== "resolved") {
      throw new Error(`case ${c.name} id ${id}: expected ${c.expected}, got ${JSON.stringify(entry.verdict)}`);
    }
    results.push(entry);
    log({ step: "verification_resolved", ...entry });
  }
  fs.writeFileSync(path.join(TRANSCRIPT_DIR, "cases.json"), JSON.stringify(results, null, 2));
  return results;
}

async function main() {
  const [cmd, a, b] = process.argv.slice(2);
  if (cmd === "deploy") {
    await deploy();
  } else if (cmd === "cases") {
    await runCases(a);
  } else if (cmd === "read") {
    const v = await client.readContract({ address: a, functionName: "get_verification", args: [Number(b)] });
    console.log(JSON.stringify(v, null, 2));
  } else if (cmd === "balance") {
    const bal = await client.getBalance({ address: account.address });
    console.log(JSON.stringify({ address: account.address, balance_wei: bal.toString(), balance_gen: Number(bal) / 1e18 }));
  } else {
    console.log("usage: balance | deploy | cases <address> | read <address> <id>");
    process.exit(2);
  }
}

main().catch((e) => {
  log({ step: "fatal", error: String(e?.message || e).slice(0, 800) });
  process.exit(1);
});
