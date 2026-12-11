import { readFileSync } from "node:fs";
import path from "node:path";
import { collectForbiddenKeys, sha256Hex, textFindings } from "./anonymize.mjs";

export const CLAWHUB_CATEGORY_SLUGS = Object.freeze([
  "integrations",
  "automation",
  "research",
  "development",
  "productivity",
  "communication",
  "creative",
  "knowledge",
  "agents",
  "operations",
  "security",
  "finance",
  "lifestyle",
  "other",
]);

const SLUG_SET = new Set(CLAWHUB_CATEGORY_SLUGS);
const NAME_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const DESCRIPTION_MAX = 1024;

function coerce(raw) {
  const text = raw.trim();
  if (
    (text.startsWith('"') && text.endsWith('"') && text.length >= 2) ||
    (text.startsWith("'") && text.endsWith("'") && text.length >= 2)
  ) {
    return text.slice(1, -1);
  }
  if (text.startsWith("[") && text.endsWith("]")) {
    const inner = text.slice(1, -1).trim();
    if (!inner) return [];
    return inner.split(",").map((part) => coerce(part));
  }
  return text;
}

function parseFrontmatter(text) {
  const normalized = text.replace(/^\uFEFF/, "").replace(/\r\n/g, "\n").replace(/\r/g, "\n");
  if (!normalized.startsWith("---\n")) return null;
  const end = normalized.indexOf("\n---\n", 3);
  if (end < 0) return null;
  const lines = [];
  for (const raw of normalized.slice(4, end).split("\n")) {
    if (!raw.trim() || raw.trimStart().startsWith("#")) continue;
    if (raw.startsWith("\t")) return null;
    const indent = raw.match(/^ */)[0].length;
    lines.push({ indent, text: raw.slice(indent) });
  }

  function parseObject(index, indent) {
    const obj = {};
    while (index < lines.length) {
      const line = lines[index];
      if (line.indent < indent) break;
      if (line.indent > indent) return null;
      const match = /^([A-Za-z0-9_-]+):\s*(.*)$/.exec(line.text);
      if (!match) return null;
      const key = match[1];
      const rest = match[2].trim();
      index += 1;
      if (rest === "") {
        if (index < lines.length && lines[index].indent > line.indent) {
          if (lines[index].text.startsWith("- ")) {
            const parsed = parseArray(index, lines[index].indent);
            if (!parsed) return null;
            obj[key] = parsed.value;
            index = parsed.index;
          } else {
            const parsed = parseObject(index, lines[index].indent);
            if (!parsed) return null;
            obj[key] = parsed.value;
            index = parsed.index;
          }
        } else {
          obj[key] = "";
        }
      } else {
        obj[key] = coerce(rest);
      }
    }
    return { value: obj, index };
  }

  function parseArray(index, indent) {
    const arr = [];
    while (index < lines.length) {
      const line = lines[index];
      if (line.indent < indent) break;
      if (line.indent !== indent || !line.text.startsWith("- ")) break;
      arr.push(coerce(line.text.slice(2).trim()));
      index += 1;
    }
    return { value: arr, index };
  }

  if (!lines.length) return {};
  const parsed = parseObject(0, lines[0].indent);
  if (!parsed || parsed.index !== lines.length) return null;
  return parsed.value;
}

function pushCategories(found, value) {
  if (typeof value === "string" && value.trim()) found.push(value.trim());
  else if (Array.isArray(value)) {
    for (const item of value) {
      if (typeof item === "string" && item.trim()) found.push(item.trim());
    }
  }
}

export function extractCategories(data) {
  const found = [];
  if (!data || typeof data !== "object") return found;
  pushCategories(found, data.category);
  pushCategories(found, data.categories);
  const metadata = data.metadata;
  if (metadata && typeof metadata === "object" && !Array.isArray(metadata)) {
    pushCategories(found, metadata.category);
    pushCategories(found, metadata.categories);
    for (const nest of ["openclaw", "clawhub", "clawdbot"]) {
      const block = metadata[nest];
      if (block && typeof block === "object" && !Array.isArray(block)) {
        pushCategories(found, block.category);
        pushCategories(found, block.categories);
      }
    }
  }
  return found;
}

export function auditSkillText(text, { dirName = "", bytes = null } = {}) {
  const source = String(text);
  const findings = new Set(textFindings(source));
  const sha256 = sha256Hex(bytes ?? Buffer.from(source, "utf8"));
  const data = parseFrontmatter(source);
  if (!data) {
    findings.add("frontmatter_invalid");
    return {
      name: "",
      sha256,
      installability: "blocked",
      categories: [],
      findings: [...findings].sort(),
    };
  }

  const name = typeof data.name === "string" ? data.name.trim() : "";
  if (!name) findings.add("name_missing");
  else if (!NAME_RE.test(name)) findings.add("name_invalid");
  else if (dirName && name !== dirName) findings.add("name_dir_mismatch");

  const description = typeof data.description === "string" ? data.description.trim() : "";
  if (!description) findings.add("description_missing");
  else if (description.length > DESCRIPTION_MAX) findings.add("description_long");

  const extracted = extractCategories(data);
  const categories = [];
  if (!extracted.length) findings.add("category_missing");
  for (const slug of extracted) {
    if (!SLUG_SET.has(slug)) findings.add("category_invalid");
    else if (!categories.includes(slug)) categories.push(slug);
  }

  if (collectForbiddenKeys(data).length) findings.add("forbidden_pii");

  const sortedFindings = [...findings].sort();
  return {
    name: NAME_RE.test(name) ? name : "",
    sha256,
    installability: sortedFindings.length ? "blocked" : "installable",
    categories,
    findings: sortedFindings,
  };
}

export function auditSkillFile(file, rootDir) {
  const bytes = readFileSync(file);
  const audited = auditSkillText(bytes.toString("utf8"), {
    dirName: path.basename(path.dirname(file)),
    bytes,
  });
  const rel = rootDir ? path.relative(rootDir, file) : file;
  return {
    path: rel.split(path.sep).join("/"),
    ...audited,
  };
}
