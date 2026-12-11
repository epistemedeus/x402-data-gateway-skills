#!/usr/bin/env node
// SPDX-License-Identifier: MIT

import { runBridge } from "../src/cli.mjs";

runBridge(process.argv.slice(2), { defaultMode: "3tool", entryUrl: import.meta.url }).catch((error) => {
  console.error(error.message || "bridge_failed");
  process.exit(1);
});
