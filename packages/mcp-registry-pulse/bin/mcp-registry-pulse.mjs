#!/usr/bin/env node
// SPDX-License-Identifier: MIT

import { hashCard, hashHost } from "../src/anonymize.mjs";
import { probeHost } from "../src/host-probe.mjs";
import { walkA2aRegistry, walkMcpRegistry } from "../src/registry-walk.mjs";
import { runPulse } from "../scripts/run-pulse.mjs";
import { verifyPackage } from "../scripts/verify.mjs";

function print(value) {
  process.stdout.write(`${JSON.stringify(value)}\n`);
}

function mcpSummary(result) {
  return {
    mcp_registry_versions_dec11: result.versions,
    mcp_registry_pages: result.pages,
    updated_on_dec11: result.updated,
    https_remotes: result.httpsRemotes,
    template_placeholder_skipped: result.templatePlaceholderSkipped,
    query_strings_dropped: result.queryStringsDropped,
    remotes_collapsed: result.remotesCollapsed,
    distinct_https_hosts: result.hosts.length,
    truncated: result.truncated === true,
    hosts: result.hosts.map((host) => ({
      host_hash: hashHost(host.origin),
      collapsed: host.collapsed,
    })).sort((left, right) => left.host_hash.localeCompare(right.host_hash)),
  };
}

function a2aSummary(result) {
  return {
    registry_total: result.registryTotal,
    agents_walked: result.agentsWalked,
    pages: result.pages,
    created_on_dec11: result.createdOnDec11,
    https_cards: result.manifests.length,
    cards: result.manifests.map((item) => ({
      card_hash: hashCard(item.manifest),
      created_on_dec11: item.createdOnDec11,
    })).sort((left, right) => left.card_hash.localeCompare(right.card_hash)),
  };
}

const [command, arg] = process.argv.slice(2);

try {
  if (command === "walk-mcp") {
    print(mcpSummary(await walkMcpRegistry()));
  } else if (command === "walk-a2a") {
    print(a2aSummary(await walkA2aRegistry()));
  } else if (command === "probe-host") {
    if (!arg) throw new Error("probe_host_url_required");
    const probed = await probeHost(arg);
    print({
      outcome: probed.outcome,
      catalog: probed.catalog,
      canonical_200: probed.canonical_200,
      legacy_200: probed.legacy_200,
      server_card_spec_version: probed.server_card_spec_version,
      initialize_ok: probed.initialize_ok,
      tools_list_ok: probed.tools_list_ok,
      all_readonly_hint: probed.all_readonly_hint,
      agent_card_200: probed.agent_card_200,
      registration_200: probed.registration_200,
    });
  } else if (command === "pulse") {
    print(await runPulse());
  } else if (command === "verify") {
    print(await verifyPackage());
  } else {
    process.stderr.write("commands: walk-mcp, walk-a2a, probe-host <url>, pulse, verify\n");
    process.exit(2);
  }
  process.exit(0);
} catch (error) {
  process.stderr.write(`${error instanceof Error ? error.message : "command_failed"}\n`);
  process.exit(1);
}
