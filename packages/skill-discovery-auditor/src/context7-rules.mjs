import { readFileSync } from "node:fs";
import { collectForbiddenKeys, sha256Hex, textFindings } from "./anonymize.mjs";

const REQUIRED = ["projectTitle", "description", "folders", "excludeFolders", "rules"];

function isStringList(value, { allowEmpty = true } = {}) {
  if (!Array.isArray(value)) return false;
  if (!allowEmpty && value.length === 0) return false;
  return value.every((item) => typeof item === "string" && item.trim().length > 0);
}

export function scoreSnippetDensity(doc) {
  const rules = Array.isArray(doc?.rules) ? doc.rules.filter((item) => typeof item === "string") : [];
  const folders = Array.isArray(doc?.folders) ? doc.folders.filter((item) => typeof item === "string") : [];
  const exclude = Array.isArray(doc?.excludeFolders)
    ? doc.excludeFolders.filter((item) => typeof item === "string")
    : [];
  const description = typeof doc?.description === "string" ? doc.description : "";
  const ruleChars = rules.reduce((sum, rule) => sum + rule.length, 0);
  const base = description.length + ruleChars;
  const rulesShare = base === 0 ? 0 : Math.round((ruleChars / base) * 10000) / 10000;
  let band = "sparse";
  if (rulesShare >= 0.5) band = "dense";
  else if (rulesShare >= 0.2) band = "moderate";
  return {
    ruleCount: rules.length,
    folderCount: folders.length,
    excludeFolderCount: exclude.length,
    ruleChars,
    descriptionChars: description.length,
    rulesShare,
    band,
  };
}

export function scoreLibrarySnippets(row) {
  const snippets = Number(row?.totalSnippets);
  const tokens = Number(row?.totalTokens);
  if (!Number.isFinite(snippets) || !Number.isFinite(tokens) || tokens <= 0 || snippets < 0) {
    return { snippetsPerThousandTokens: 0 };
  }
  const raw = (snippets / tokens) * 1000;
  return { snippetsPerThousandTokens: Math.round(raw * 1000) / 1000 };
}

export function scoreSnippetRanks(ranks) {
  const nums = (Array.isArray(ranks) ? ranks : []).filter((value) => Number.isInteger(value));
  if (!nums.length) return { count: 0, min: null, max: null };
  return { count: nums.length, min: Math.min(...nums), max: Math.max(...nums) };
}

export function auditContext7Text(text, bytes = null) {
  const source = String(text);
  const sha256 = sha256Hex(bytes ?? Buffer.from(source, "utf8"));
  const findings = new Set(textFindings(source));
  let doc = null;
  try {
    doc = JSON.parse(source);
  } catch {
    findings.add("invalid_json");
    return {
      ok: false,
      sha256,
      findings: [...findings].sort(),
      snippetDensity: null,
    };
  }
  if (!doc || typeof doc !== "object" || Array.isArray(doc)) findings.add("schema_invalid");
  else {
    for (const key of REQUIRED) {
      if (!(key in doc)) findings.add("schema_invalid");
    }
    if (typeof doc.projectTitle !== "string" || !doc.projectTitle.trim() || doc.projectTitle.length > 200) {
      findings.add("schema_invalid");
    }
    if (typeof doc.description !== "string" || !doc.description.trim() || doc.description.length > 4000) {
      findings.add("schema_invalid");
    }
    if (!isStringList(doc.folders, { allowEmpty: false })) findings.add("schema_invalid");
    if (!isStringList(doc.excludeFolders, { allowEmpty: true })) findings.add("schema_invalid");
    if (!isStringList(doc.rules, { allowEmpty: true })) findings.add("schema_invalid");
    if (collectForbiddenKeys(doc).length) findings.add("forbidden_pii");
  }
  const sorted = [...findings].sort();
  return {
    ok: sorted.length === 0,
    sha256,
    findings: sorted,
    snippetDensity: doc && typeof doc === "object" && !Array.isArray(doc) ? scoreSnippetDensity(doc) : null,
  };
}

export function auditContext7File(file) {
  const bytes = readFileSync(file);
  return auditContext7Text(bytes.toString("utf8"), bytes);
}
