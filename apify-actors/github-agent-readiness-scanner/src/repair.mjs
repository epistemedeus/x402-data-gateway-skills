export const WIRE_CHECK_URL = 'https://neomorphic.io/lab/wire-check';

export const MCP_WIRE_CHECK_URL = 'https://github.com/epistemedeus/mcp-wire-check';

export const REPAIR_CATALOG_URL = 'https://samedaydesk.com/discovery/wire-repair-catalog.json';

const FRONT_DOOR = {
  usd: 249,
  offerId: 'agent_front_door',
  name: "One line for your customers' AI",
  checkoutUrl: 'https://samedaydesk.com/care/buy?offer=agent_front_door',
};

const WORKFLOW = {
  usd: 149,
  offerId: 'agent_workflow',
  name: 'Hand one job to AI',
  checkoutUrl: 'https://samedaydesk.com/checkout?offer=agent_workflow',
};

const MCP_SERVER = {
  usd: 349,
  offerId: 'agent_mcp_server',
  name: 'Put your app inside ChatGPT and Claude',
  checkoutUrl: 'https://samedaydesk.com/checkout?offer=agent_mcp_server',
};

export const REPAIR_TIERS = {
  llms_txt_oversized: FRONT_DOOR,
  sep2127_missing_canonical_server_card: FRONT_DOOR,
  sep2127_missing_ai_catalog: FRONT_DOOR,
  a2a_invalid_or_missing_card: WORKFLOW,
  gpt_action_manifest: MCP_SERVER,
};

export const KEEP_IT_WORKING = {
  usd: 100,
  interval: 'month',
  offerId: 'keep_it_working',
  name: 'Keep it working',
  checkoutUrl: 'https://samedaydesk.com/care/buy?offer=keep_it_working',
};

function pushCode(codes, code) {
  if (code && !codes.includes(code)) codes.push(code);
}

export function repairFor(signals) {
  const codes = [];
  if (signals?.llmsTxtOversized) pushCode(codes, 'llms_txt_oversized');
  if (signals && signals.mcpManifest === false) pushCode(codes, 'sep2127_missing_canonical_server_card');
  if (signals && signals.aiCatalogJson === false) pushCode(codes, 'sep2127_missing_ai_catalog');
  if (signals && signals.agentCardJson === false && signals.agentJson === false) {
    pushCode(codes, 'a2a_invalid_or_missing_card');
  }
  if (signals?.aiPluginJson) pushCode(codes, 'gpt_action_manifest');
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
