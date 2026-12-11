// SPDX-License-Identifier: MIT
// Claude Desktop, Cursor, and Windows PowerShell config snippets.

import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import path from "node:path";

export const SERVER_KEY = "x402-mcp-bridge";

export function displayPaths() {
  return {
    windows: "%APPDATA%\\Claude\\claude_desktop_config.json",
    macos: "~/Library/Application Support/Claude/claude_desktop_config.json",
    linux: "~/.config/Claude/claude_desktop_config.json",
    cursor: ".cursor/mcp.json",
  };
}

export function serverEntry({ command, args }) {
  return {
    command,
    args: Array.isArray(args) ? args : [],
  };
}

export function claudeDesktopDocument(entry) {
  return { mcpServers: { [SERVER_KEY]: entry } };
}

export function cursorDocument(entry) {
  return { mcpServers: { [SERVER_KEY]: entry } };
}

export function resolvedClaudePath({ platform, home, appData }) {
  if (platform === "win32") {
    return path.win32.join(appData || "", "Claude", "claude_desktop_config.json");
  }
  if (platform === "darwin") {
    return path.posix.join(home || "", "Library", "Application Support", "Claude", "claude_desktop_config.json");
  }
  return path.posix.join(home || "", ".config", "Claude", "claude_desktop_config.json");
}

export function resolvedCursorPath(cwd) {
  return path.join(cwd || ".", ".cursor", "mcp.json");
}

export function mergeMcpConfig(existing, entry, key = SERVER_KEY) {
  const base = existing && typeof existing === "object" && !Array.isArray(existing)
    ? structuredClone(existing)
    : {};
  if (!base.mcpServers || typeof base.mcpServers !== "object" || Array.isArray(base.mcpServers)) {
    base.mcpServers = {};
  }
  base.mcpServers[key] = entry;
  return base;
}

function readJson(file) {
  try {
    return JSON.parse(readFileSync(file, "utf8"));
  } catch {
    return {};
  }
}

export function installConfig(file, entry) {
  mkdirSync(path.dirname(file), { recursive: true });
  const next = mergeMcpConfig(readJson(file), entry);
  writeFileSync(file, `${JSON.stringify(next, null, 2)}\n`);
  return file;
}

export function windowsPowershell(entry) {
  const literal = JSON.stringify(entry);
  return [
    "$dest = Join-Path $env:APPDATA 'Claude\\claude_desktop_config.json'",
    "New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dest) | Out-Null",
    "$config = [ordered]@{ mcpServers = [ordered]@{} }",
    "if (Test-Path -LiteralPath $dest) {",
    "  $parsed = Get-Content -Raw -LiteralPath $dest | ConvertFrom-Json",
    "  if ($null -ne $parsed.mcpServers) { $config = $parsed }",
    "}",
    "$entryJson = @'",
    literal,
    "'@",
    "$entry = $entryJson | ConvertFrom-Json",
    "if ($null -eq $config.mcpServers) { $config | Add-Member -NotePropertyName mcpServers -NotePropertyValue ([ordered]@{}) }",
    "$config.mcpServers | Add-Member -NotePropertyName 'x402-mcp-bridge' -NotePropertyValue $entry -Force",
    "$config | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $dest -Encoding utf8",
    "Write-Output \"Wrote $dest\"",
    "",
  ].join("\r\n");
}
