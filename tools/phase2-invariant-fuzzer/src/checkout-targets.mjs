// Read-only checkouts of our own feature branches under /tmp/fuzz-targets.
// Nothing here is committed. A failed ls-remote reuses a checkout that is
// already on disk (private remotes need credentials this process may not have).

import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync } from "node:fs";
import { join } from "node:path";

export const TARGET_ROOT = process.env.FUZZ_TARGET_ROOT || "/tmp/fuzz-targets";

export const SUPERSEDED = [
  {
    repo: "x402-data-gateway-skills",
    name: "feat/phase2-w1-gpt-action-to-mcp",
    sha: "9576c8c83a2004d992d1d43edec43a09de01471e",
    replacedBy: "feat/phase2-m37-gpt-action-v2-proxy",
    reason: "The v1 converter catalog used specVersion 1.0. The v2 proxy is the scored release catalog.",
  },
];

export const REPOS = [
  {
    id: "x402-data-gateway-skills",
    url: "https://github.com/epistemedeus/x402-data-gateway-skills.git",
    base: "main",
    branches: [
      "feat/phase2-m37-gpt-action-v2-proxy",
      "feat/phase2-w1-agentic-attribution-kit",
      "feat/phase2-w1-clawhub-9of9-context7",
      "feat/phase2-m37-live-wire-census-engine",
      "feat/phase2-w2-wire-conformance-dataset-sofa",
    ],
    optional: [],
  },
  {
    id: "samedaydesk",
    url: "https://github.com/epistemedeus/samedaydesk.git",
    base: "main",
    branches: ["feat/phase2-w2-samedaydesk-agentic-surfaces"],
    optional: [],
  },
  {
    id: "neomorphic-io",
    url: "https://github.com/epistemedeus/neomorphic-io.git",
    base: "main",
    branches: ["feat/phase2-w3-neomorphic-unified"],
    optional: [],
  },
  {
    id: "x402-url-extractor",
    url: "https://github.com/epistemedeus/x402-url-extractor.git",
    base: "master",
    branches: ["feat/phase2-w2-gateway-sep2127-attribution"],
    optional: [],
  },
];

function runGit(args, cwd) {
  return execFileSync("git", args, {
    cwd,
    encoding: "utf8",
    maxBuffer: 64 * 1024 * 1024,
    stdio: ["ignore", "pipe", "pipe"],
  }).trim();
}

function tryGit(args, cwd) {
  try {
    return { ok: true, out: runGit(args, cwd) };
  } catch (error) {
    const stderr = String(error.stderr || error.message || "git failed");
    return {
      ok: false,
      error: stderr.replace(/x-access-token:\S+/g, "x-access-token:redacted").slice(0, 400),
    };
  }
}

function parseHeads(text) {
  const heads = {};
  for (const line of text.split("\n")) {
    if (!line.trim()) continue;
    const [sha, ref] = line.split(/\s+/);
    if (!ref || !ref.startsWith("refs/heads/")) continue;
    heads[ref.slice("refs/heads/".length)] = sha;
  }
  return heads;
}

function localHeads(dest) {
  const listed = tryGit(["for-each-ref", "--format=%(objectname) %(refname:short)", "refs/heads"], dest);
  if (!listed.ok) return {};
  const heads = {};
  for (const line of listed.out.split("\n")) {
    if (!line.trim()) continue;
    const space = line.indexOf(" ");
    if (space < 0) continue;
    heads[line.slice(space + 1)] = line.slice(0, space);
  }
  return heads;
}

function disablePush(dest) {
  tryGit(["remote", "set-url", "--push", "origin", "DISABLED"], dest);
}

function ensureClone(repo, remoteHeads) {
  const dest = join(TARGET_ROOT, repo.id);
  mkdirSync(TARGET_ROOT, { recursive: true });
  if (existsSync(join(dest, ".git"))) {
    const names = Object.keys(remoteHeads);
    if (names.length) {
      tryGit(["fetch", "--depth=40", "origin", ...names], dest);
      for (const name of names) {
        tryGit(["update-ref", `refs/heads/${name}`, remoteHeads[name]], dest);
      }
    }
    disablePush(dest);
    return { ok: true, dest, source: "fetch" };
  }
  const seed = [...repo.branches, repo.base].find((name) => remoteHeads[name]) || repo.base;
  const cloned = tryGit(["clone", "--depth=40", "--branch", seed, repo.url, dest]);
  if (!cloned.ok) return { ok: false, dest, error: cloned.error };
  const names = Object.keys(remoteHeads).filter((name) => name !== seed);
  if (names.length) {
    tryGit(["fetch", "--depth=40", "origin", ...names], dest);
    for (const name of names) {
      tryGit(["update-ref", `refs/heads/${name}`, remoteHeads[name]], dest);
    }
  }
  disablePush(dest);
  return { ok: true, dest, source: "clone" };
}

function worktreeFor(dest, repoId, name, sha) {
  const path = join(TARGET_ROOT, "wt", repoId, name.replaceAll("/", "-"));
  if (existsSync(join(path, ".git"))) {
    const current = tryGit(["rev-parse", "HEAD"], path);
    if (current.ok && current.out === sha) return path;
    tryGit(["worktree", "remove", "--force", path], dest);
  }
  mkdirSync(join(TARGET_ROOT, "wt", repoId), { recursive: true });
  const added = tryGit(["worktree", "add", "--detach", path, sha], dest);
  if (!added.ok) {
    throw new Error(`worktree ${repoId} ${name}: ${added.error}`);
  }
  return path;
}

function readFuzzHeads(dest) {
  const path = join(dest, ".git", "info", "fuzz-heads");
  if (!existsSync(path)) return null;
  return parseHeads(readFileSync(path, "utf8"));
}

function branchRecord(dest, repoId, name, sha, baseName, upstreamSha) {
  const worktree = worktreeFor(dest, repoId, name, sha);
  let mergeBase = null;
  const baseSha = tryGit(["rev-parse", baseName], dest);
  const merged = tryGit(["merge-base", baseName, sha], dest);
  if (!merged.ok) {
    tryGit(["fetch", "--deepen=200", "origin", baseName, name], dest);
  }
  const mergedAgain = tryGit(["merge-base", baseName, "HEAD"], worktree);
  if (mergedAgain.ok) mergeBase = mergedAgain.out;
  return {
    name,
    sha: upstreamSha || sha,
    localSha: sha,
    worktree,
    base: baseName,
    baseSha: baseSha.ok ? baseSha.out : null,
    mergeBase,
  };
}

export function checkoutTargets() {
  mkdirSync(TARGET_ROOT, { recursive: true });
  const repos = [];
  for (const repo of REPOS) {
    const remote = tryGit(["ls-remote", "--heads", repo.url]);
    const dest = join(TARGET_ROOT, repo.id);
    let heads = {};
    let source = "missing";
    let error = null;
    if (remote.ok) {
      heads = parseHeads(remote.out);
      const cloned = ensureClone(repo, heads);
      if (!cloned.ok) {
        error = cloned.error;
        if (existsSync(join(dest, ".git"))) {
          heads = localHeads(dest);
          source = "existing-checkout";
          error = cloned.error;
        }
      } else {
        source = cloned.source;
      }
    } else if (existsSync(join(dest, ".git"))) {
      heads = localHeads(dest);
      source = "existing-checkout";
      error = remote.error;
      disablePush(dest);
    } else {
      error = remote.error;
    }

    const wanted = [...repo.branches, ...repo.optional];
    const present = [];
    const missing = [];
    const upstream = source === "existing-checkout" ? readFuzzHeads(dest) : null;
    if (source !== "missing") {
      const baseSha = heads[repo.base] || null;
      if (baseSha) {
        present.push(branchRecord(dest, repo.id, repo.base, heads[repo.base], repo.base, upstream && upstream[repo.base]));
      }
      for (const name of wanted) {
        if (!heads[name]) {
          missing.push(name);
          continue;
        }
        if (name === repo.base) continue;
        present.push(branchRecord(dest, repo.id, name, heads[name], repo.base, upstream && upstream[name]));
      }
      if (upstream && upstream[repo.base]) {
        for (const branch of present) {
          if (branch.localSha && branch.sha && branch.localSha !== branch.sha) {
            branch.mergeBase = upstream[repo.base];
          }
        }
      }
    } else {
      missing.push(...wanted);
    }

    repos.push({
      id: repo.id,
      url: repo.url,
      base: repo.base,
      source,
      error: error ? error.split("\n")[0] : null,
      branches: present,
      missing,
    });
  }
  return { root: TARGET_ROOT, repos };
}

export function branchWorktree(checkouts, repoId, branchName) {
  const repo = checkouts.repos.find((item) => item.id === repoId);
  if (!repo) return null;
  return repo.branches.find((item) => item.name === branchName) || null;
}
