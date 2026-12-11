import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import {
  KEEP_IT_WORKING,
  MCP_WIRE_CHECK_URL,
  REPAIR_CATALOG_URL,
  REPAIR_TIERS,
  repairFields,
  repairFor,
  WIRE_CHECK_URL,
} from '../src/repair.mjs';

const PUBLISHED = {
  agent_workflow: {
    usd: 149,
    name: 'Hand one job to AI',
    checkoutUrl: 'https://samedaydesk.com/checkout?offer=agent_workflow',
  },
  agent_front_door: {
    usd: 249,
    name: "One line for your customers' AI",
    checkoutUrl: 'https://samedaydesk.com/care/buy?offer=agent_front_door',
  },
  agent_mcp_server: {
    usd: 349,
    name: 'Put your app inside ChatGPT and Claude',
    checkoutUrl: 'https://samedaydesk.com/checkout?offer=agent_mcp_server',
  },
  machine_payment_route: {
    usd: 499,
    name: 'Get paid by AI agents',
    checkoutUrl: 'https://samedaydesk.com/care/buy?offer=machine_payment_route',
  },
  agent_storefront: {
    usd: 999,
    name: 'A shop AI agents can buy from',
    checkoutUrl: 'https://samedaydesk.com/care/buy?offer=agent_storefront',
  },
  keep_it_working: {
    usd: 100,
    name: 'Keep it working',
    checkoutUrl: 'https://samedaydesk.com/care/buy?offer=keep_it_working',
  },
};

describe('published repair links', () => {
  it('uses only catalog prices and checkout URLs', () => {
    assert.equal(WIRE_CHECK_URL, 'https://neomorphic.io/lab/wire-check');
    assert.equal(MCP_WIRE_CHECK_URL, 'https://github.com/epistemedeus/mcp-wire-check');
    assert.equal(REPAIR_CATALOG_URL, 'https://samedaydesk.com/discovery/wire-repair-catalog.json');
    for (const tier of Object.values(REPAIR_TIERS)) {
      const published = PUBLISHED[tier.offerId];
      assert.ok(published, tier.offerId);
      assert.equal(tier.usd, published.usd);
      assert.equal(tier.name, published.name);
      assert.equal(tier.checkoutUrl, published.checkoutUrl);
    }
    assert.equal(KEEP_IT_WORKING.usd, PUBLISHED.keep_it_working.usd);
    assert.equal(KEEP_IT_WORKING.checkoutUrl, PUBLISHED.keep_it_working.checkoutUrl);
    assert.equal(KEEP_IT_WORKING.interval, 'month');
    assert.deepEqual(
      Object.keys(REPAIR_TIERS).sort(),
      [
        'a2a_invalid_or_missing_card',
        'gpt_action_manifest',
        'llms_txt_oversized',
        'sep2127_missing_ai_catalog',
        'sep2127_missing_canonical_server_card',
      ],
    );
  });

  it('maps an oversized llms.txt to the $249 discovery offer', () => {
    const repair = repairFor({
      llmsTxtOversized: true,
      mcpManifest: true,
      aiCatalogJson: true,
      agentCardJson: true,
      agentJson: false,
      aiPluginJson: false,
    });
    assert.equal(repair.failures.length, 1);
    assert.equal(repair.failures[0].code, 'llms_txt_oversized');
    assert.equal(repair.failures[0].usd, 249);
    assert.equal(repair.failures[0].offerId, 'agent_front_door');
    assert.equal(repair.failures[0].checkoutUrl, 'https://samedaydesk.com/care/buy?offer=agent_front_door');
    const fields = repairFields(repair);
    assert.equal(fields.repairUsd, 249);
    assert.equal(fields.repairOffer, 'agent_front_door');
    assert.equal(fields.repairCheckoutUrl, PUBLISHED.agent_front_door.checkoutUrl);
  });

  it('keeps the highest published price and does not price a clean repo', () => {
    const mixed = repairFor({
      llmsTxtOversized: true,
      mcpManifest: false,
      aiCatalogJson: false,
      agentCardJson: false,
      agentJson: false,
      aiPluginJson: true,
    });
    assert.equal(mixed.recommended.usd, 349);
    assert.equal(mixed.recommended.offerId, 'agent_mcp_server');
    assert.equal(mixed.recommended.checkoutUrl, PUBLISHED.agent_mcp_server.checkoutUrl);
    assert.ok(mixed.failures.some((failure) => failure.code === 'a2a_invalid_or_missing_card' && failure.usd === 149));
    const clean = repairFor({
      llmsTxtOversized: false,
      mcpManifest: true,
      aiCatalogJson: true,
      agentCardJson: false,
      agentJson: true,
      aiPluginJson: false,
    });
    assert.deepEqual(clean.failures, []);
    assert.equal(clean.recommended.offerId, 'keep_it_working');
    assert.equal(clean.recommended.usd, 100);
    const fields = repairFields(clean);
    assert.equal(fields.repairUsd, null);
    assert.equal(fields.repairName, 'Keep it working');
    assert.equal(fields.repairCheckoutUrl, PUBLISHED.keep_it_working.checkoutUrl);
  });
});
