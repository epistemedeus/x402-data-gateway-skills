// SPDX-License-Identifier: MIT
// Reserve spend before any payment header is attached. The check and the add are synchronous.

import { randomUUID } from "node:crypto";
import { mkdirSync, readFileSync, renameSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { microsToUsdString } from "./quote-parser.mjs";

export function parseUsdMicros(text) {
  const raw = String(text).trim();
  if (!/^\d+(\.\d{1,6})?$/.test(raw)) {
    throw new Error("usd_amount_invalid");
  }
  const [whole, frac = ""] = raw.split(".");
  return BigInt(whole) * 1_000_000n + BigInt(frac.padEnd(6, "0"));
}

function asMicros(value) {
  if (typeof value === "bigint") return value;
  if (typeof value === "number") return parseUsdMicros(String(value));
  return parseUsdMicros(value);
}

function dayKey(date) {
  return date.toISOString().slice(0, 10);
}

export function createCostGuard({
  maxPerCallUsd = null,
  maxDailyUsd = null,
  allowHosts = null,
  now = () => new Date(),
  directory = null,
} = {}) {
  const perCall = maxPerCallUsd == null ? null : asMicros(maxPerCallUsd);
  const daily = maxDailyUsd == null ? null : asMicros(maxDailyUsd);
  const hosts = allowHosts == null
    ? null
    : new Set([...allowHosts].map((host) => String(host).toLowerCase()));
  const file = directory ? join(directory, "budget.json") : null;
  let state = { day: dayKey(now()), settled: 0n, reserved: 0n };
  const inflight = new Map();

  if (file) {
    try {
      const saved = JSON.parse(readFileSync(file, "utf8"));
      if (saved && saved.day === state.day) {
        state.settled = BigInt(saved.settledMicros || "0");
        state.reserved = BigInt(saved.reservedMicros || "0");
      }
    } catch {
      // A missing budget file starts at zero for the current UTC day.
    }
  }

  function write() {
    if (!file) return;
    mkdirSync(directory, { recursive: true });
    const tmp = `${file}.${process.pid}.tmp`;
    writeFileSync(tmp, JSON.stringify({
      day: state.day,
      settledMicros: state.settled.toString(),
      reservedMicros: state.reserved.toString(),
    }));
    renameSync(tmp, file);
  }

  function roll() {
    const day = dayKey(now());
    if (day === state.day) return;
    state = { day, settled: 0n, reserved: 0n };
    inflight.clear();
    write();
  }

  function hostAllowed(host) {
    if (!hosts) return true;
    return hosts.has(String(host || "").toLowerCase());
  }

  function decide(amount, host) {
    roll();
    if (!hostAllowed(host)) return { ok: false, reason: "host_denied" };
    if (amount == null || amount < 0n) return { ok: false, reason: "unpriced" };
    if (perCall != null && amount > perCall) return { ok: false, reason: "per_call_cap" };
    if (daily != null && state.settled + state.reserved + amount > daily) return { ok: false, reason: "daily_cap" };
    return { ok: true };
  }

  function details(amount, reason) {
    return {
      ok: false,
      reason,
      amountUsd: amount == null ? null : microsToUsdString(amount),
      maxPerCallUsd: perCall == null ? null : microsToUsdString(perCall),
      maxDailyUsd: daily == null ? null : microsToUsdString(daily),
      settledUsd: microsToUsdString(state.settled),
      reservedUsd: microsToUsdString(state.reserved),
    };
  }

  function reserve({ amountUsdMicros, host }) {
    const amount = amountUsdMicros == null ? null : BigInt(amountUsdMicros);
    const decision = decide(amount, host);
    if (!decision.ok) return details(amount, decision.reason);
    const id = randomUUID();
    state.reserved += amount;
    inflight.set(id, amount);
    write();
    return { ok: true, id, amountUsd: microsToUsdString(amount) };
  }

  function evaluate({ amountUsdMicros, host }) {
    const amount = amountUsdMicros == null ? null : BigInt(amountUsdMicros);
    const decision = decide(amount, host);
    if (!decision.ok) return details(amount, decision.reason);
    return { ok: true, amountUsd: microsToUsdString(amount) };
  }

  function commit(id) {
    const amount = inflight.get(id);
    if (amount == null) return { ok: false, reason: "unknown_reservation" };
    inflight.delete(id);
    state.reserved -= amount;
    state.settled += amount;
    write();
    return { ok: true };
  }

  function release(id) {
    const amount = inflight.get(id);
    if (amount == null) return { ok: false, reason: "unknown_reservation" };
    inflight.delete(id);
    state.reserved -= amount;
    write();
    return { ok: true };
  }

  function snapshot() {
    roll();
    return {
      day: state.day,
      settledUsd: microsToUsdString(state.settled),
      reservedUsd: microsToUsdString(state.reserved),
    };
  }

  return { reserve, evaluate, commit, release, snapshot, hostAllowed };
}
