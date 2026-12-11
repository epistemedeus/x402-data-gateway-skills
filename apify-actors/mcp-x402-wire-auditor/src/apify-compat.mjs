import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');

export async function loadPriceTable() {
  const raw = await readFile(join(ROOT, '.actor', 'pay_per_event.json'), 'utf8');
  return priceTableFrom(JSON.parse(raw));
}

export function priceTableFrom(parsed) {
  const events = parsed?.actorChargeEvents && typeof parsed.actorChargeEvents === 'object'
    ? parsed.actorChargeEvents
    : parsed;
  const table = {};
  for (const [name, event] of Object.entries(events || {})) {
    if (!event || typeof event !== 'object' || typeof event.eventPriceUsd !== 'number') continue;
    table[name] = {
      usd: event.eventPriceUsd,
      micro: Math.round(event.eventPriceUsd * 1_000_000),
      oneTime: event.isOneTimeEvent === true,
      primary: event.isPrimaryEvent === true,
    };
  }
  return table;
}

function microLimit(maxChargeUsd, ignoreEnvLimit) {
  if (typeof maxChargeUsd === 'number' && Number.isFinite(maxChargeUsd)) {
    return Math.round(maxChargeUsd * 1_000_000);
  }
  if (ignoreEnvLimit) return Number.POSITIVE_INFINITY;
  const raw = process.env.ACTOR_MAX_TOTAL_CHARGE_USD;
  if (raw == null || raw === '') return Number.POSITIVE_INFINITY;
  const value = Number(raw);
  if (!Number.isFinite(value) || value < 0) return Number.POSITIVE_INFINITY;
  return Math.round(value * 1_000_000);
}

function remainingMap(table, leftMicro) {
  const out = {};
  for (const [name, event] of Object.entries(table)) {
    out[name] = event.micro <= 0 ? Number.MAX_SAFE_INTEGER : Math.floor(leftMicro / event.micro);
  }
  return out;
}

function roundUsd(micro) {
  return Math.round(micro) / 1_000_000;
}

export function redact(value) {
  return String(value)
    .replace(/\bgithub_pat_[A-Za-z0-9_]{8,}\b/g, '[redacted-token]')
    .replace(/\bgh[pousr]_[A-Za-z0-9_]{8,}\b/g, '[redacted-token]')
    .replace(/\bAKIA[0-9A-Z]{16}\b/g, '[redacted-aws-key]')
    .replace(/\bsk_live_[A-Za-z0-9]{8,}\b/g, '[redacted-secret]');
}

function logger() {
  return {
    info(message) {
      console.log(redact(message));
    },
    warning(message) {
      console.warn(redact(message));
    },
    error(message) {
      console.error(redact(message));
    },
  };
}

export function createLocalRuntime({ table, maxChargeUsd, ignoreEnvLimit = false } = {}) {
  const prices = table || {};
  const limit = microLimit(maxChargeUsd, ignoreEnvLimit);
  const dataset = [];
  const charges = [];
  const seenKeys = new Set();
  const oneTime = new Set();
  let spent = 0;
  let closed = false;

  async function flush() {
    if (!process.env.ACTOR_LOCAL_STORAGE_DIR) return;
    const dir = join(process.env.ACTOR_LOCAL_STORAGE_DIR, 'datasets', 'default');
    await mkdir(dir, { recursive: true });
    await writeFile(join(dir, 'items.json'), JSON.stringify(dataset, null, 2));
    await writeFile(join(dir, 'charges.json'), JSON.stringify(charges, null, 2));
  }

  return {
    kind: 'local',
    dataset,
    charges,
    log: logger(),
    async init() {},
    async getInput() {
      if (process.env.ACTOR_INPUT_JSON) return JSON.parse(process.env.ACTOR_INPUT_JSON);
      try {
        const raw = await readFile(join(ROOT, 'storage', 'key_value_stores', 'default', 'INPUT.json'), 'utf8');
        return JSON.parse(raw);
      } catch (error) {
        if (error && error.code === 'ENOENT') return {};
        throw error;
      }
    },
    async pushData(item) {
      dataset.push(item);
    },
    async charge({ eventName, idempotencyKey, count = 1 }) {
      const event = prices[eventName];
      if (!event) throw new Error(`Unknown charge event: ${eventName}`);
      const units = Number.isInteger(count) && count > 0 ? count : 1;
      const key = idempotencyKey || `${eventName}:${charges.length}`;
      const left = limit - spent;
      if (seenKeys.has(key) || (event.oneTime && oneTime.has(eventName))) {
        return {
          eventChargeLimitReached: left < event.micro,
          chargedCount: 0,
          duplicate: true,
          totalChargedUsd: roundUsd(spent),
          chargeableWithinLimit: remainingMap(prices, Math.max(0, left)),
        };
      }
      const cost = event.micro * units;
      if (cost > left) {
        return {
          eventChargeLimitReached: true,
          chargedCount: 0,
          totalChargedUsd: roundUsd(spent),
          chargeableWithinLimit: remainingMap(prices, Math.max(0, left)),
        };
      }
      spent += cost;
      seenKeys.add(key);
      if (event.oneTime) oneTime.add(eventName);
      charges.push({ eventName, count: units, usd: roundUsd(cost), idempotencyKey: key });
      const after = limit - spent;
      return {
        eventChargeLimitReached: after < event.micro,
        chargedCount: units,
        totalChargedUsd: roundUsd(spent),
        chargeableWithinLimit: remainingMap(prices, Math.max(0, after)),
      };
    },
    totalChargedUsd() {
      return roundUsd(spent);
    },
    canAfford(eventNames) {
      let cost = 0;
      for (const name of eventNames) {
        const event = prices[name];
        if (!event) return false;
        cost += event.micro;
      }
      return cost <= limit - spent;
    },
    async exit() {
      if (closed) return;
      closed = true;
      await flush();
    },
    async fail() {
      if (closed) return;
      closed = true;
      await flush();
      process.exitCode = 1;
    },
  };
}

export async function createRuntime(options = {}) {
  const table = options.table || await loadPriceTable();
  const onPlatform = process.env.APIFY_IS_AT_HOME === '1' || process.env.APIFY_IS_AT_HOME === 'true';
  if (!options.forceLocal && onPlatform) {
    const sdk = await import('apify');
    const Actor = sdk.Actor;
    let closed = false;
    let spent = 0;
    function limitMicro() {
      const raw = process.env.ACTOR_MAX_TOTAL_CHARGE_USD;
      if (raw == null || raw === '') return Number.POSITIVE_INFINITY;
      const value = Number(raw);
      if (!Number.isFinite(value) || value < 0) return Number.POSITIVE_INFINITY;
      return Math.round(value * 1_000_000);
    }
    return {
      kind: 'sdk',
      log: Actor.log || logger(),
      async init() {
        await Actor.init();
      },
      getInput() {
        return Actor.getInput();
      },
      pushData(item) {
        return Actor.pushData(item);
      },
      canAfford(eventNames) {
        let cost = 0;
        for (const name of eventNames) {
          const event = table[name];
          if (!event) return false;
          cost += event.micro;
        }
        return cost <= limitMicro() - spent;
      },
      async charge(args) {
        const result = await Actor.charge(args);
        const units = Number.isInteger(result?.chargedCount) ? result.chargedCount : 0;
        if (units > 0 && table[args.eventName]) spent += table[args.eventName].micro * units;
        return result;
      },
      async exit() {
        if (closed) return;
        closed = true;
        await Actor.exit();
      },
      async fail(error) {
        if (closed) return;
        closed = true;
        await Actor.fail(error instanceof Error ? error.message : 'Actor failed');
      },
    };
  }
  return createLocalRuntime({
    table,
    maxChargeUsd: options.maxChargeUsd,
    ignoreEnvLimit: options.ignoreEnvLimit === true,
  });
}
