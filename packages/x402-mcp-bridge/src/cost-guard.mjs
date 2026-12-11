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
  maxSessionUsd = null,
  allowHosts = null,
  allowRecipients = null,
  now = () => new Date(),
  directory = null,
} = {}) {
  const perCall = maxPerCallUsd == null ? null : asMicros(maxPerCallUsd);
  const daily = maxDailyUsd == null ? null : asMicros(maxDailyUsd);
  const sessionCap = maxSessionUsd == null ? null : asMicros(maxSessionUsd);
  const hosts = allowHosts == null
    ? null
    : new Set([...allowHosts].map((host) => String(host).toLowerCase()));
  const recipients = allowRecipients == null
    ? null
    : new Set([...allowRecipients].map((recipient) => String(recipient).toLowerCase()));
  let sessionUsed = 0n;
  const file = directory ? join(directory, "budget.json") : null;
  let state = { day: dayKey(now()), settled: 0n, reserved: 0n };
  const inflight = new Map();

  if (file) {
    try {
      const saved = JSON.parse(readFileSync(file, "utf8"));
      if (saved && saved.day === state.day) {
        state.settled = BigInt(saved.settledMicros || "0");
        state.reserved = BigInt(saved.reservedMicros || "0");
        sessionUsed = state.reserved;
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
    sessionUsed -= state.reserved;
    if (sessionUsed < 0n) sessionUsed = 0n;
    state = { day, settled: 0n, reserved: 0n };
    inflight.clear();
    write();
  }

  function hostAllowed(host) {
    if (!hosts) return true;
    return hosts.has(String(host || "").toLowerCase());
  }

  function recipientAllowed(recipient) {
    if (!recipients) return true;
    if (recipient == null || recipient === "") return false;
    return recipients.has(String(recipient).toLowerCase());
  }

  function decide(amount, host, recipient) {
    roll();
    if (!hostAllowed(host)) return { ok: false, reason: "host_denied" };
    if (!recipientAllowed(recipient)) return { ok: false, reason: "recipient_denied" };
    if (amount == null || amount < 0n) return { ok: false, reason: "unpriced" };
    if (perCall != null && amount > perCall) return { ok: false, reason: "per_call_cap" };
    if (sessionCap != null && sessionUsed + amount > sessionCap) return { ok: false, reason: "session_cap" };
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
      maxSessionUsd: sessionCap == null ? null : microsToUsdString(sessionCap),
      sessionUsd: microsToUsdString(sessionUsed),
      settledUsd: microsToUsdString(state.settled),
      reservedUsd: microsToUsdString(state.reserved),
    };
  }

  function reserve({ amountUsdMicros, host, recipient = null }) {
    const amount = amountUsdMicros == null ? null : BigInt(amountUsdMicros);
    const decision = decide(amount, host, recipient);
    if (!decision.ok) return details(amount, decision.reason);
    const id = randomUUID();
    state.reserved += amount;
    sessionUsed += amount;
    inflight.set(id, amount);
    write();
    return { ok: true, id, amountUsd: microsToUsdString(amount) };
  }

  function evaluate({ amountUsdMicros, host, recipient = null }) {
    const amount = amountUsdMicros == null ? null : BigInt(amountUsdMicros);
    const decision = decide(amount, host, recipient);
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
    sessionUsed -= amount;
    if (sessionUsed < 0n) sessionUsed = 0n;
    write();
    return { ok: true };
  }

  function snapshot() {
    roll();
    return {
      day: state.day,
      settledUsd: microsToUsdString(state.settled),
      reservedUsd: microsToUsdString(state.reserved),
      sessionUsd: microsToUsdString(sessionUsed),
    };
  }

  return { reserve, evaluate, commit, release, snapshot, hostAllowed, recipientAllowed };
}
