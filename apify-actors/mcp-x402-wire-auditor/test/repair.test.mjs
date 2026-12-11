import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { badgeUrlFor, KEEP_IT_WORKING, repairFields, repairFor, REPAIR_TIERS, WIRE_CHECK_URL } from '../src/repair.mjs';

function baseChecks(overrides = {}) {
  return {
    aiCatalog: { ok: true, hostDisplayName: true },
    mcpServerCard: { ok: true, tools: { ok: true } },
    a2aAgentCard: { ok: true },
    erc8004Registration: { ok: true },
    x402: {
      httpStatus: 200,
      jsonObject: false,
      bazaarPresent: false,
      over6500: false,
      over8190: false,
      corsApplies: false,
      corsExposesPaymentHeaders: false,
    },
    chatGptPreflight: { blockers: [] },
    ...overrides,
  };
}

describe('wire repair tiers', () => {
  it('maps each published wire check to one SameDayDesk price', () => {
    const cases = [
      ['a2a_invalid_or_missing_card', 149, 'agent_workflow', 'https://samedaydesk.com/checkout?offer=agent_workflow'],
      ['sep2127_missing_ai_catalog', 249, 'agent_front_door', 'https://samedaydesk.com/care/buy?offer=agent_front_door'],
      ['sep2127_missing_canonical_server_card', 249, 'agent_front_door', 'https://samedaydesk.com/care/buy?offer=agent_front_door'],
      ['mcp_missing_readonly_hint', 349, 'agent_mcp_server', 'https://samedaydesk.com/checkout?offer=agent_mcp_server'],
      ['cors_missing_payment_required', 499, 'machine_payment_route', 'https://samedaydesk.com/care/buy?offer=machine_payment_route'],
      ['x402_header_over_6500', 499, 'machine_payment_route', 'https://samedaydesk.com/care/buy?offer=machine_payment_route'],
      ['x402_header_overflow_8192', 499, 'machine_payment_route', 'https://samedaydesk.com/care/buy?offer=machine_payment_route'],
      ['llms_txt_oversized', 249, 'agent_front_door', 'https://samedaydesk.com/care/buy?offer=agent_front_door'],
      ['x402_missing_bazaar_extension', 999, 'agent_storefront', 'https://samedaydesk.com/care/buy?offer=agent_storefront'],
    ];
    for (const [code, usd, offerId, checkoutUrl] of cases) {
      assert.equal(REPAIR_TIERS[code].usd, usd, code);
      assert.equal(REPAIR_TIERS[code].offerId, offerId, code);
      assert.equal(REPAIR_TIERS[code].checkoutUrl, checkoutUrl, code);
    }
    assert.equal(KEEP_IT_WORKING.usd, 100);
    assert.equal(KEEP_IT_WORKING.interval, 'month');
    assert.equal(WIRE_CHECK_URL, 'https://neomorphic.io/lab/wire-check');
  });

  it('picks the highest failing tier and leaves a clean host on the monthly watch', () => {
    const clean = repairFor(baseChecks());
    assert.deepEqual(clean.failures, []);
    assert.equal(clean.recommended.offerId, 'keep_it_working');
    assert.equal(repairFields(clean).repairUsd, null);

    const card = repairFor(baseChecks({
      a2aAgentCard: { ok: false },
      aiCatalog: { ok: false, hostDisplayName: false },
    }));
    assert.equal(card.recommended.usd, 249);
    assert.deepEqual(card.failures.map((failure) => failure.code), [
      'sep2127_missing_ai_catalog',
      'a2a_invalid_or_missing_card',
    ]);

    const paid = repairFor(baseChecks({
      x402: {
        httpStatus: 402,
        jsonObject: true,
        bazaarPresent: true,
        over6500: true,
        over8190: false,
        corsApplies: true,
        corsExposesPaymentHeaders: false,
      },
    }));
    assert.equal(paid.recommended.usd, 499);
    assert.equal(paid.recommended.offerId, 'machine_payment_route');
    assert.ok(paid.failures.some((failure) => failure.code === 'x402_header_over_6500'));
    assert.ok(paid.failures.some((failure) => failure.code === 'cors_missing_payment_required'));
    assert.equal(paid.failures.some((failure) => failure.usd === 999), false);

    const shop = repairFor(baseChecks({
      mcpServerCard: { ok: true, tools: { ok: false } },
      x402: {
        httpStatus: 402,
        jsonObject: true,
        bazaarPresent: false,
        over6500: false,
        over8190: true,
        corsApplies: true,
        corsExposesPaymentHeaders: true,
      },
      chatGptPreflight: {
        blockers: [
          { code: 'chatgpt_missing_readonly_hint' },
          { code: 'chatgpt_contradictory_safety_hints' },
          { code: 'chatgpt_localhost_url' },
        ],
      },
    }));
    assert.equal(shop.recommended.usd, 999);
    assert.equal(shop.failures.filter((failure) => failure.code === 'mcp_missing_readonly_hint').length, 1);
    assert.ok(shop.failures.some((failure) => failure.code === 'chatgpt_localhost_url' && failure.usd === 349));
    assert.equal(repairFields(shop).repairUsd, 999);
    assert.equal(repairFields(shop).repairCheckoutUrl, 'https://samedaydesk.com/care/buy?offer=agent_storefront');
  });

  it('does not price an ERC-8004 miss or a 402 that is not JSON', () => {
    const registration = repairFor(baseChecks({ erc8004Registration: { ok: false } }));
    assert.deepEqual(registration.failures, []);

    const opaque = repairFor(baseChecks({
      x402: {
        httpStatus: 402,
        jsonObject: false,
        bazaarPresent: false,
        over6500: false,
        over8190: false,
        corsApplies: true,
        corsExposesPaymentHeaders: true,
      },
    }));
    assert.deepEqual(opaque.failures, []);

    const oversized = repairFor(baseChecks({
      llmsTxtOversized: { pass: false, byteLength: 135734 },
    }));
    assert.equal(oversized.recommended.usd, 249);
    assert.equal(oversized.recommended.offerId, 'agent_front_door');
    assert.equal(oversized.recommended.name, "One line for your customers' AI");
    assert.equal(oversized.failures[0].code, 'llms_txt_oversized');
    assert.equal(oversized.failures[0].checkoutUrl, 'https://samedaydesk.com/care/buy?offer=agent_front_door');

    const missing = repairFor(baseChecks({
      llmsTxt: { pass: false, status: 404 },
      llmsTxtOversized: { pass: true },
    }));
    assert.deepEqual(missing.failures, []);
    assert.equal(missing.recommended.offerId, 'keep_it_working');

    const host = 'https://example.com/v1/search';
    assert.equal(
      badgeUrlFor(host),
      'https://samedaydesk.com/api/wire-repair/badge.svg?url=https%3A%2F%2Fexample.com%2Fv1%2Fsearch',
    );
  });
});
