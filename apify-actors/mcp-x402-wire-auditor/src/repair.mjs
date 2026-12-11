export const WIRE_CHECK_URL = 'https://neomorphic.io/lab/wire-check';

export const BADGE_URL_PREFIX = 'https://samedaydesk.com/api/wire-repair/badge.svg?url=';

const FRONT_DOOR = {
  usd: 249,
  offerId: 'agent_front_door',
  name: "One line for your customers' AI",
  checkoutUrl: 'https://samedaydesk.com/care/buy?offer=agent_front_door',
};

const CHATGPT = {
  usd: 349,
  offerId: 'agent_mcp_server',
  name: 'Put your app inside ChatGPT and Claude',
  checkoutUrl: 'https://samedaydesk.com/checkout?offer=agent_mcp_server',
};

const PAID_RAIL = {
  usd: 499,
  offerId: 'machine_payment_route',
  name: 'Get paid by AI agents',
  checkoutUrl: 'https://samedaydesk.com/care/buy?offer=machine_payment_route',
};

export const REPAIR_TIERS = {
  a2a_invalid_or_missing_card: {
    usd: 149,
    offerId: 'agent_workflow',
    name: 'Hand one job to AI',
    checkoutUrl: 'https://samedaydesk.com/checkout?offer=agent_workflow',
  },
  sep2127_missing_ai_catalog: FRONT_DOOR,
  sep2127_missing_canonical_server_card: FRONT_DOOR,
  mcp_missing_readonly_hint: CHATGPT,
  chatgpt_bidi_or_control_char: CHATGPT,
  chatgpt_command_mcp_detected: CHATGPT,
  chatgpt_localhost_url: CHATGPT,
  cors_missing_payment_required: PAID_RAIL,
  x402_header_over_6500: PAID_RAIL,
  x402_header_overflow_8192: PAID_RAIL,
  llms_txt_oversized: FRONT_DOOR,
  x402_missing_bazaar_extension: {
    usd: 999,
    offerId: 'agent_storefront',
    name: 'A shop AI agents can buy from',
    checkoutUrl: 'https://samedaydesk.com/care/buy?offer=agent_storefront',
  },
};

export const KEEP_IT_WORKING = {
  usd: 100,
  interval: 'month',
  offerId: 'keep_it_working',
  name: 'Keep it working',
  checkoutUrl: 'https://samedaydesk.com/care/buy?offer=keep_it_working',
};

const HINT_BLOCKERS = new Set([
  'chatgpt_missing_readonly_hint',
  'chatgpt_contradictory_safety_hints',
]);

export function badgeUrlFor(target) {
  return `${BADGE_URL_PREFIX}${encodeURIComponent(String(target))}`;
}

function pushCode(codes, code) {
  if (code && !codes.includes(code)) codes.push(code);
}

export function repairFor(checks) {
  const codes = [];
  const catalog = checks?.aiCatalog;
  const card = checks?.mcpServerCard;
  const payment = checks?.x402;
  if (catalog && (catalog.ok === false || catalog.hostDisplayName === false)) {
    pushCode(codes, 'sep2127_missing_ai_catalog');
  }
  if (card && card.ok === false) pushCode(codes, 'sep2127_missing_canonical_server_card');
  if (card?.tools && card.tools.ok === false) pushCode(codes, 'mcp_missing_readonly_hint');
  if (checks?.a2aAgentCard && checks.a2aAgentCard.ok === false) {
    pushCode(codes, 'a2a_invalid_or_missing_card');
  }
  if (checks?.llmsTxtOversized && checks.llmsTxtOversized.pass === false) {
    pushCode(codes, 'llms_txt_oversized');
  }
  if (payment?.over6500) pushCode(codes, 'x402_header_over_6500');
  if (payment?.over8190) pushCode(codes, 'x402_header_overflow_8192');
  if (payment?.corsApplies && payment.corsExposesPaymentHeaders === false) {
    pushCode(codes, 'cors_missing_payment_required');
  }
  if (payment?.httpStatus === 402 && payment.jsonObject === true && payment.bazaarPresent === false) {
    pushCode(codes, 'x402_missing_bazaar_extension');
  }
  for (const blocker of checks?.chatGptPreflight?.blockers || []) {
    if (HINT_BLOCKERS.has(blocker?.code)) {
      pushCode(codes, 'mcp_missing_readonly_hint');
      continue;
    }
    if (REPAIR_TIERS[blocker?.code]) pushCode(codes, blocker.code);
  }
  const failures = codes.map((code) => ({ code, ...REPAIR_TIERS[code] }));
  const recommended = failures.length === 0
    ? { ...KEEP_IT_WORKING }
    : failures.reduce((best, item) => (item.usd > best.usd ? item : best));
  return { failures, recommended };
}

export function repairFields(repair) {
  const recommended = repair?.recommended || null;
  const failing = Array.isArray(repair?.failures) && repair.failures.length > 0;
  return {
    repairUsd: failing ? recommended.usd : null,
    repairName: recommended?.name ?? null,
    repairOffer: recommended?.offerId ?? null,
    repairCheckoutUrl: recommended?.checkoutUrl ?? null,
    repair: repair && Array.isArray(repair.failures)
      ? repair
      : { failures: [], recommended: null },
  };
}
